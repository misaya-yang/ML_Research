"""Re-execute one previously seen panel, with the original or equivalent API argument."""

import argparse
import ast
import contextlib
import gzip
import hashlib
import importlib.abc
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import traceback
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[4] / "results/local_runs"
READER = ROOT / "shared-assumption-agent-case-20261202/reader/base"
OLD = ROOT / "shared-assumption-failures-20261202/astropy_13453"
PANEL_URL = ("https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/"
             "592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/"
             "20250126_codemonkeys/trajs/astropy__astropy-13453/05_generated_test_execution.json")
PANEL_HASH = "533267d849c3723b862018462f1a55aa63a3ead856266e0425c1fb040f695567"
HTML = "astropy/io/ascii/html.py"
SOURCES = [HTML, "astropy/io/ascii/core.py", "astropy/io/ascii/ui.py",
           "astropy/table/column.py", "astropy/table/pprint.py"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Overlay(importlib.abc.MetaPathFinder):
    def __init__(self, folder):
        self.modules = {x[:-3].replace("/", "."): folder / x for x in SOURCES}

    def find_spec(self, fullname, path, target=None):
        if fullname in self.modules:
            return importlib.util.spec_from_file_location(fullname, self.modules[fullname])
        return None


def templates(tree):
    """Accept only a one-argument lambda that is a single PEP 498 replacement field."""
    result = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Lambda):
            continue
        args = node.args
        assert len(args.args) == 1 and not (args.posonlyargs or args.kwonlyargs or args.defaults or args.vararg or args.kwarg)
        assert isinstance(node.body, ast.JoinedStr) and len(node.body.values) == 1
        field = node.body.values[0]
        assert isinstance(field, ast.FormattedValue) and field.conversion == -1
        assert isinstance(field.value, ast.Name) and field.value.id == args.args[0].arg
        assert isinstance(field.format_spec, ast.JoinedStr)
        assert all(isinstance(n, ast.Constant) and isinstance(n.value, str) for n in field.format_spec.values)
        spec = "".join(n.value for n in field.format_spec.values)
        assert "{" not in spec and "}" not in spec
        value = "{:" + spec + "}"
        assert result.get(node.lineno, value) == value
        result[node.lineno] = value
    return result


class TraceWrites(ast.NodeTransformer):
    def __init__(self, option):
        self.option = option

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Attribute) and node.func.attr == "write" and any(k.arg == self.option for k in node.keywords):
            node.args.insert(0, node.func.value)
            node.func = ast.copy_location(ast.Name(id="_capture_table_write", ctx=ast.Load()), node.func)
        return node


def one_test(folder, source, representation, option):
    from importlib.metadata import version
    finder = Overlay(folder)
    sys.meta_path.insert(0, finder)
    from astropy.table import Table

    tree = ast.parse(source)
    fields = templates(tree)
    calls = []
    invalid = []

    def prepare(table, args, kwargs):
        assert isinstance(table, Table)
        initial = kwargs[option]
        converted = dict(initial)
        equivalents = []
        for column, func in initial.items():
            assert callable(func) and func.__code__.co_filename == "<frozen_test>"
            spec = fields[func.__code__.co_firstlineno]
            for value in table[column]:
                original = func(value)
                rewritten = spec.format(value)
                assert original == rewritten
                equivalents.append(original)
            if representation == "string":
                converted[column] = spec
        if representation == "string":
            kwargs[option] = converted
        stream = args[0] if args else kwargs["output"]
        assert isinstance(stream, io.StringIO)
        item = {"writer": kwargs["format"], "types": [type(v).__name__ for v in kwargs[option].values()],
                "equal_format_values": equivalents}
        return stream, item

    def capture(table, *args, **kwargs):
        try:
            stream, item = prepare(table, args, kwargs)
        except Exception as exc:
            invalid.append(repr(exc))
            raise
        calls.append(item)
        try:
            return table.write(*args, **kwargs)
        except Exception as exc:
            item["exception"] = type(exc).__name__
            raise
        finally:
            item["output"] = stream.getvalue()

    out, err = io.StringIO(), io.StringIO()
    tree = ast.fix_missing_locations(TraceWrites(option).visit(tree))
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = 0
        try:
            exec(compile(tree, "<frozen_test>", "exec"), {"__name__": "__main__", "_capture_table_write": capture})
        except SystemExit as exc:
            code = 0 if exc.code is None else exc.code
            assert isinstance(code, int)
        except Exception:
            traceback.print_exc()
            code = 1
    if invalid or not calls:
        raise RuntimeError(f"Unsupported test instrumentation: {invalid}, calls={len(calls)}")
    for module, file in finder.modules.items():
        assert module in sys.modules and Path(sys.modules[module].__file__).resolve() == file.resolve(), module
    return {"exit": code, "stdout": out.getvalue(), "stderr": err.getvalue(), "calls": calls,
            "templates": sorted(set(fields.values())), "python": platform.python_version(),
            "versions": {n: version(n) for n in ("astropy", "numpy", "pyerfa", "PyYAML", "packaging")}}


def replay(cache, python):
    from select_query import select
    cache.mkdir(parents=True, exist_ok=True)
    raw_path = cache/"05.json"
    if not raw_path.exists():
        with urlopen(Request(PANEL_URL, headers={"User-Agent": "known-panel-13453"}), timeout=30) as f:
            raw_path.write_bytes(f.read())
    raw = raw_path.read_bytes()
    assert sha(raw) == PANEL_HASH
    panel = json.loads(raw)
    tests = panel["test_data"]
    assert [t["sample_index"] for t in tests] == list(range(10))
    assert len({t["test"] for t in tests}) == 10
    suggestions = select([t["test"] for t in tests], (READER/"docs/io/ascii/write.rst").read_text())
    if len(suggestions) != 1:
        raise ValueError(f"Expected one explicitly documented missing representation, found {suggestions}")
    option = suggestions[0]["argument"]
    stage = json.loads((OLD/"ensemble_selector.json").read_bytes())
    choices = stage["candidates"]
    assert [c["sample_index"] for c in choices] == list(range(5))
    patches = {"base": ""}
    patches.update({str(c["sample_index"]): c["patch"] for c in choices})
    native_overlap = {name: [i for i, item in enumerate(panel["patch_data"]) if item["patch"] == patch]
                      for name, patch in patches.items() if patch}
    assert any(native_overlap.values())
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")
    observations = {}
    for name, patch in patches.items():
        with tempfile.TemporaryDirectory(prefix="format-one-patch-") as tmp:
            folder = Path(tmp)
            for rel in SOURCES:
                target = folder/rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(READER/rel, target)
            if patch:
                subprocess.run(["git", "apply", "--no-index", "--include="+HTML, "--whitespace=nowarn", "-"],
                               cwd=folder, input=patch.encode(), check=True, capture_output=True)
            observations[name] = {"patched_writer_sha256": sha((folder/HTML).read_bytes())}
            for arm in ("callable", "string"):
                observations[name][arm] = []
                for test in tests:
                    target = folder/"test_source.py"
                    target.write_text(test["test"])
                    with tempfile.TemporaryDirectory(prefix="format-one-script-") as work:
                        cmd = [str(python), "-I", "-B", str(Path(__file__).resolve()), "--worker",
                               str(folder), "--source", str(target), "--representation", arm, "--option", option]
                        run = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=60)
                        if run.returncode:
                            raise RuntimeError(f"{name}/{arm}/{test['sample_index']}: {run.stderr}")
                    observations[name][arm].append(json.loads(run.stdout))
    untouched = [r["exit_code"] for r in panel["test_outputs_on_empty_diff"]]
    native_exit = [[r["exit_code"] for r in row] for row in panel["test_outputs_per_edit"]]
    anchors = {"base": untouched}
    for name, indices in native_overlap.items():
        if indices:
            assert all(native_exit[i] == native_exit[indices[0]] for i in indices)
            anchors[name] = native_exit[indices[0]]
    checks = {k: [r["exit"] for r in observations[k]["callable"]] == exits for k, exits in anchors.items()}
    return {"source_url": PANEL_URL, "05_sha256": PANEL_HASH, "base_commit": "19cc80471739bcb67b7e8099246b391c355023ee",
            "selector_sha256": sha((OLD/"ensemble_selector.json").read_bytes()),
            "source_files": {rel: sha((READER/rel).read_bytes()) for rel in SOURCES},
            "test_sha256": [sha(t["test"].encode()) for t in tests],
            "candidate_sha256": {k: sha(v.encode()) for k, v in patches.items() if v},
            "candidate_chars": {k: len(v) for k, v in patches.items() if v},
            "native_patch_indices_matching_expanded": native_overlap, "archived_anchors": anchors,
            "matched_archived_exit_vectors": checks, "native_05_exit": native_exit, "observations": observations}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--python", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--option")
    parser.add_argument("--representation", choices=("callable", "string"))
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(one_test(args.worker, args.source.read_text(), args.representation, args.option)))
    else:
        result = replay(args.cache.resolve(), args.python.absolute())
        args.output.write_bytes(gzip.compress(json.dumps(result, ensure_ascii=False, sort_keys=True).encode(), mtime=0))
