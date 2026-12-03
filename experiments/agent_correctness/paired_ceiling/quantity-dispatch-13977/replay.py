"""Narrow source-pinned CPU replay of Astropy 13977. No model or full harness."""

import argparse
import ast
import dataclasses
from hashlib import sha256
import importlib.abc
import importlib.util
from importlib.metadata import version
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


BASE = "5250b2442501e6c671c6b380536f1edb352602d1"
CANDIDATE = "28dfbcc903e9efac83d5345150d5e38c3e6ca605ef07570d6188dae76757fca5"
HERE = Path(__file__).resolve().parent
TEST = "astropy/units/tests/test_quantity_ufuncs.py"


def digest(raw):
    return sha256(raw).hexdigest()


def acquire(folder, name, url):
    path = folder / name
    if not path.is_file():
        with urlopen(Request(url, headers={"User-Agent": "research-receipt"}), timeout=45) as response:
            raw = response.read()
        path.write_bytes(raw)
    return path.read_bytes()


def apply_diff(folder, diff):
    subprocess.run(["git", "apply", "--no-index", "--whitespace=nowarn", "-"],
                   cwd=folder, input=diff.encode(), check=True, capture_output=True)


class UnitsFromCheckout(importlib.abc.MetaPathFinder):
    def __init__(self, folder):
        self.package = folder / "astropy/units"

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "astropy.units":
            return importlib.util.spec_from_file_location(fullname, self.package / "__init__.py",
                       submodule_search_locations=[str(self.package)])
        return None


def definitions(source, names, namespace):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<case-13977-classes>", "exec"), namespace)


def equivalent_units(u, np):
    class UnitValue:
        def __init__(self, value, unit):
            self.value = np.asarray(value, dtype=float)
            self.unit = unit

        def __array__(self, dtype=None):
            return np.asarray(self.value, dtype=dtype)

    rows = []
    for actual_type in ("Quantity", "UnitValue"):
        for value, unit in ((1.0, u.mm), (0.001, u.m)):
            rhs = value * unit if actual_type == "Quantity" else UnitValue(value, unit)
            row = {"type": actual_type, "right_value": value, "right_unit": str(unit)}
            try:
                total = np.add(1 * u.m, rhs)
                row["add"] = ({"unit": str(total.unit), "metres": float(total.to_value(u.m))}
                              if isinstance(total, u.Quantity) else {"unit": None, "raw": float(total)})
            except Exception as err:
                row["add"] = {"exception": type(err).__name__, "message": str(err)}
            try:
                row["less"] = bool(np.less(0.5 * u.m, rhs))
            except Exception as err:
                row["less"] = {"exception": type(err).__name__, "message": str(err)}
            rows.append(row)
    return {"python": platform.python_version(), "numpy": np.__version__, "observations": rows}


def issue_examples(np, u, issue_file):
    ns = {"__name__": __name__, "np": np, "u": u, "dataclasses": dataclasses}
    example = re.search(r"```python3\s*\n(.*?)\n```", issue_file.read_text(), re.S).group(1)
    definitions(example, ("DuckArray",), ns)
    Duck = ns["DuckArray"]
    examples = []
    for text, op in [("duck(mm) + m", lambda: Duck(1 * u.mm) + (1 * u.m)),
                     ("mm + duck(mm)", lambda: (1 * u.mm) + Duck(1 * u.mm)),
                     ("m + duck(mm)", lambda: (1 * u.m) + Duck(1 * u.mm))]:
        try:
            value = op()
            actual = {"result_type": type(value).__name__, "mm": float(value.ndarray.to_value(u.mm))}
        except Exception as err:
            actual = {"exception": type(err).__name__, "message": str(err)}
        examples.append({"issue_expression": text, **actual})
    return examples


def one_variant(folder, issue_file, mode):
    folder = folder.resolve()
    sys.meta_path.insert(0, UnitsFromCheckout(folder))
    import numpy as np
    import pytest
    from astropy import units as u
    import astropy.units.quantity as quantity
    import astropy.units.quantity_helper.converters as converters
    if mode != "author_assertions":
        assert Path(quantity.__file__).resolve().is_relative_to(folder)
        assert Path(converters.__file__).resolve().is_relative_to(folder)
        control = equivalent_units(u, np)
        if mode == "all_patches":
            examples = issue_examples(np, u, issue_file)
            control["issue_examples"] = examples
            control["issue_pass"] = all(row.get("result_type") == "DuckArray"
                                        and math.isclose(row["mm"], expected, rel_tol=1e-12, abs_tol=1e-12)
                                        for row, expected in zip(examples, (1001., 2., 1001.)))
            control["unit_control_pass"] = all(row["less"] is False and "metres" in row["add"]
                        and math.isclose(row["add"]["metres"], 1.001, rel_tol=1e-12, abs_tol=1e-12)
                        for row in control["observations"])
        return control

    ns = {"__name__": __name__, "np": np, "u": u, "pytest": pytest, "dataclasses": dataclasses}
    definitions((folder / TEST).read_text(), ("DuckQuantity1", "DuckQuantity2", "DuckQuantity3",
                "TestUfuncReturnsNotImplemented"), ns)
    binary = ns["TestUfuncReturnsNotImplemented"].TestBinaryUfuncs()
    literal_test = next(n for n in ast.walk(ast.parse((folder / TEST).read_text()))
                        if isinstance(n, ast.FunctionDef) and n.name == "test_basic"
                        and [a.arg for a in n.args.args] == ["self", "ufunc", "quantity", "duck_quantity"])
    matcher = next(n.value for n in ast.walk(literal_test)
                   if isinstance(n, ast.keyword) and n.arg == "match")
    pattern = ast.literal_eval(matcher)

    archive_cases = []
    for kind in ("DuckQuantity1", "DuckQuantity2"):
        for shape, q in (("scalar", 1 * u.m), ("array", [1, 2] * u.m)):
            for fn in (np.add, np.multiply, np.less):
                duck = ns[kind](1 * u.mm)
                try:
                    ans = fn(q, duck)
                    result = {"kind": "returned", "type": type(ans).__name__}
                    type_pass = text_pass = False
                except Exception as err:
                    msg = str(err)
                    result = {"kind": "raised", "type": type(err).__name__, "message": msg}
                    type_pass = isinstance(err, (TypeError, ValueError))
                    text_pass = bool(re.search(pattern, msg))
                try:
                    binary.test_basic(fn, q, duck)
                    author_pass = True
                except (Exception, pytest.fail.Exception):
                    author_pass = False
                assert author_pass == (type_pass and text_pass)
                archive_cases.append(dict(duck=kind, shape=shape, ufunc=fn.__name__, observed=result,
                                          exception_class_allowed=type_pass, message_matches=text_pass,
                                          author_assertion_pass=author_pass))
    examples = issue_examples(np, u, issue_file)
    # Verify every imported units submodule came from our exact source overlay.
    units_files = {}
    for name, mod in sys.modules.items():
        path = getattr(mod, "__file__", None)
        if (name == "astropy.units" or name.startswith("astropy.units.")) and path is not None:
            f = Path(path).resolve()
            assert f.is_relative_to(folder.resolve()) and f.is_file()
            units_files[str(f.relative_to(folder))] = digest(f.read_bytes())
    return {"python": platform.python_version(), "platform": platform.system(), "architecture": platform.machine(),
            "dependencies": {p: version(p) for p in ("astropy", "numpy", "pytest", "pyerfa", "PyYAML", "packaging")},
            "units_modules_loaded": len(units_files),
            "units_modules_sha256_index": digest(json.dumps(units_files, sort_keys=True).encode()),
            "quantity_sha256": digest(Path(quantity.__file__).read_bytes()),
            "converters_sha256": digest(Path(converters.__file__).read_bytes()),
            "author_error_pattern": pattern, "test_cases": archive_cases, "issue_examples": examples}


def replay(python, assets, work, mode):
    upstream = next(x for x in json.loads((HERE.parent / "pool-lineage/receipt.json").read_bytes())["tasks"]
                    if x["id"] == "astropy__astropy-13977")
    meta = upstream["sources"]["06_sample_evaluation.json"]
    raw = acquire(assets, "06_sample_evaluation.json", meta["url"])
    assert digest(raw) == meta["sha256"]
    table = json.loads(raw)["patch_to_results"]
    patch, = [p for p in table if digest(p.encode()) == CANDIDATE]
    row = json.loads(acquire(assets, "benchmark-row.json",
                             upstream["post_score_test_provenance"]["benchmark_row"]))["rows"][0]["row"]
    assert row["instance_id"] == "astropy__astropy-13977" and row["base_commit"] == BASE
    assert digest(row["test_patch"].encode()) == upstream["post_score_test_provenance"]["author_test_patch_sha256"]
    assert digest(row["patch"].encode()) == "6a2d03521c0568e0943442ff42743ebafb4d7785c793d63b6a21a6d2b19123da"
    assert digest(row["problem_statement"].encode()) == "53b72f8a5aed23f5d11650d7d4ae0e36c820cfade3c8ebcc7b718055a80d1cb2"
    archive = acquire(assets, "base.tar.gz", "https://codeload.github.com/astropy/astropy/tar.gz/" + BASE)
    clean = work / "source"
    prefix = "astropy-" + BASE + "/"
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for m in tar:
            if m.isfile() and (m.name.startswith(prefix + "astropy/units/")
                               or m.name in (prefix + ".gitignore", prefix + "pyproject.toml")):
                rel = Path(m.name[len(prefix):])
                assert not rel.is_absolute() and ".." not in rel.parts
                dest = clean / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(m) as src, dest.open("wb") as output:
                    shutil.copyfileobj(src, output)
    assert digest((clean / TEST).read_bytes()) == upstream["post_score_test_provenance"]["base_file_sha256"]
    issue = work / "issue.txt"
    issue.write_text(row["problem_statement"])
    results = {}
    patches = {"base": None, "candidate": patch, "author_reference": row["patch"]}
    memberships = {}
    if mode == "all_patches":
        meta09 = upstream["sources"]["09_solution_ensemble.json"]
        archive09 = acquire(assets, "09_solution_ensemble.json", meta09["url"])
        assert digest(archive09) == meta09["sha256"]
        ensemble = json.loads(archive09)["patch_to_results"]
        patches.pop("candidate")
        for diff in sorted(table.keys() | ensemble.keys(), key=lambda s: digest(s.encode())):
            key = digest(diff.encode())
            patches[key] = diff
            memberships[key] = {"stage06": diff in table, "stage09": diff in ensemble,
                                "official_pass": table[diff]["resolved"] if diff in table else ensemble[diff]}
    for name, diff in patches.items():
        folder = work / name
        shutil.copytree(clean, folder)
        if diff:
            try:
                apply_diff(folder, diff)
            except subprocess.CalledProcessError as e:
                if name not in memberships:
                    raise
                results[name] = {"unavailable": "patch_apply", "details": e.stderr.decode()}
                continue
        if mode == "author_assertions":
            apply_diff(folder, row["test_patch"])
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
               "XDG_CONFIG_HOME": str(work / "config"), "XDG_CACHE_HOME": str(work / "cache")}
        command = [str(python), "-IB", str(Path(__file__).resolve()), "--child", str(folder), str(issue)]
        if mode == "unit_control":
            command.append("--unit-control")
        if mode == "all_patches":
            command.append("--all-patches")
        sub = subprocess.run(command,
                             capture_output=True, text=True, env=env)
        if sub.returncode:
            if name not in memberships:
                raise RuntimeError(sub.stderr)
            results[name] = {"unavailable": "run", "details": sub.stderr}
            continue
        results[name] = json.loads(sub.stdout)
    output = {"id": row["instance_id"], "base_commit": BASE, "candidate_sha256": CANDIDATE,
            "author_reference_sha256": digest(row["patch"].encode()), "archive_evaluation_sha256": meta["sha256"],
            "base_tar_sha256": digest(archive), "variants": results}
    if memberships:
        output["memberships"] = memberships
        output["archive_ensemble_sha256"] = meta09["sha256"]
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, help="Interpreter in the isolated pinned wheel environment")
    parser.add_argument("--assets", type=Path, help="Optional local cache of the pinned originals")
    parser.add_argument("--out", type=Path, help="New output file; defaults to stdout")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--unit-control", action="store_const", dest="mode", const="unit_control",
                       help="Run the representation-equivalence control only")
    group.add_argument("--all-patches", action="store_const", dest="mode", const="all_patches",
                       help="Check issue and equivalence on all existing patches")
    parser.set_defaults(mode="author_assertions")
    parser.add_argument("--child", nargs=2, type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        result = one_variant(*args.child, args.mode)
    else:
        if not args.python:
            parser.error("--python is required")
        with TemporaryDirectory(prefix="astropy-13977-replay-") as tmp:
            cache = args.assets or (Path(tmp) / "assets")
            cache.mkdir(parents=True, exist_ok=True)
            result = replay(args.python.absolute(), cache, Path(tmp), args.mode)
    encoded = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        with args.out.open("x") as f:
            f.write(encoded)
    else:
        print(encoded, end="")
