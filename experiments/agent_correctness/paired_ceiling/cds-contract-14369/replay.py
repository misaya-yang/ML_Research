"""Single-task CPU check for astropy-14369. See PROTOCOL.md."""

import argparse
import contextlib
import hashlib
import importlib.abc
import importlib.util
import io
from itertools import combinations
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE = "fa4e8d1cd279acf9b24560813c8652494ccd5922"
ARCHIVE = "592fab009250df780b068ea6523e3c5110c6e76a"
TASK = "astropy__astropy-14369"
ASTROPY = "https://raw.githubusercontent.com/astropy/astropy/" + BASE + "/"
TRAJ = f"https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/{ARCHIVE}/evaluation/verified/20250126_codemonkeys/trajs/{TASK}/"
OPENHANDS = "https://swe-bench-submissions.s3.amazonaws.com/verified/20241029_OpenHands-CodeAct-2.1-sonnet-20241022/logs/" + TASK + "/"
STANDARD = "https://vizier.cfa.harvard.edu/vizier/doc/catstd-3.2.htx"
COHORT = Path(__file__).resolve().parents[4] / "results/local_runs/agent-prospective-cohort-20261202" / TASK
GRAMMAR = "astropy/units/format/cds.py"
TABLE = "astropy/units/format/cds_parsetab.py"
TEST_FILE = "astropy/units/tests/test_format.py"
FILES = [
    GRAMMAR, TABLE, "astropy/units/format/cds_lextab.py", "astropy/units/format/base.py",
    "astropy/io/ascii/cds.py", "astropy/utils/parsing.py", "astropy/extern/ply/lex.py",
    "astropy/extern/ply/yacc.py",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def acquire(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(Request(url, headers={"User-Agent": "fixed-astropy-cds-replay"}), timeout=30) as response:
            path.write_bytes(response.read())
    return path.read_bytes()


class Overlay(importlib.abc.MetaPathFinder):
    def __init__(self, root):
        self.modules = {name[:-3].replace("/", "."): root / name for name in FILES}

    def find_spec(self, fullname, path, target=None):
        if fullname in self.modules:
            return importlib.util.spec_from_file_location(fullname, self.modules[fullname])
        return None


def query(parse, text, target):
    try:
        actual = parse(text)
    except (TypeError, ValueError, AttributeError, IndexError, KeyError) as exc:
        return {"exception": type(exc).__name__, "message": str(exc), "matches_expected": False}
    result = {"unit": str(actual), "unit_type": type(actual).__qualname__,
              "matches_expected": bool(actual == target)}
    if actual is not None:
        try:
            for name, value in (("returned_basis", actual), ("decomposed_basis", actual.decompose())):
                terms = [f"{base}^{power}" for base, power in zip(value.bases, value.powers)]
                result[name] = " ".join([float(value.scale).hex(), *terms])
        except (TypeError, ValueError, AttributeError) as exc:
            result["basis_exception"] = type(exc).__name__ + ": " + str(exc)
    return result


def table_reader(example):
    from astropy.table import Table
    namespace = {"__name__": "archived_cds_fixture"}
    exec(compile(example, "<archived_cds_fixture>", "exec"), namespace)
    namespace["create_test_file"]()
    fixture = Path("test_mrt.txt")
    template = fixture.read_text()
    old1, old2 = "10+3J/m/s/kpc2", "10-7J/s/kpc2"
    assert template.count(old1) == template.count(old2) == 1

    def parse(text):
        assert len(text) <= len(old1)
        # Set the second column first to allow the original second unit as a
        # query in the first column. Both data fields keep their original widths.
        fixture.write_text(template.replace(old2, "m".ljust(len(old2))).replace(old1, text.ljust(len(old1))))
        table = Table.read(str(fixture), format="ascii.cds")
        return table["SBCONT"].unit
    return parse


def archived_test(source):
    stream = io.StringIO()
    namespace = {"__name__": "archived_cds_test"}
    with contextlib.redirect_stdout(stream):
        try:
            exec(compile(source, "<archived_cds_test>", "exec"), namespace)
            code = namespace["main"]()
        except Exception as exc:
            return {"exception": type(exc).__name__, "message": str(exc)}
    decision_lines = [l.strip() for l in stream.getvalue().splitlines() if "units match:" in l or "properly structured:" in l]
    return {"exit": code, "decisions": decision_lines}


def reference_patch(assets):
    target = assets/"reference-tests.diff"
    if not target.is_file():
        params = {"dataset": "princeton-nlp/SWE-bench_Verified", "config": "default", "split": "test",
                  "where": f"\"instance_id\" = '{TASK}'", "length": 1}
        url = "https://datasets-server.huggingface.co/filter?" + urlencode(params)
        with urlopen(Request(url, headers={"User-Agent": "single-case-test-archive"}), timeout=30) as f:
            row = json.load(f)["rows"][0]["row"]
        assert row["instance_id"] == TASK and row["base_commit"] == BASE
        target.write_bytes(row["test_patch"].encode())
    assert sha(target.read_bytes()) == "dc05f26fb59ff1f69b7f7ffe07cf73f279abea6393fde4d6bc2f3d22fd524047"
    return target.read_bytes()


def score_three_tests(names):
    import pytest

    outcomes = {}

    class Capture:
        def pytest_runtest_logreport(self, report):
            if report.when == "call":
                outcomes[report.nodeid.split("::", 1)[1]] = report.outcome

    nodes = ["test_14369_published.py::" + name for name in names]
    args = ["--noconftest", "--import-mode=importlib", "-p", "no:cacheprovider", "--disable-warnings", "--tb=no", "-q"]
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        code = pytest.main(args + nodes, plugins=[Capture()])
    if int(code) not in (0, 1) or set(outcomes) != set(names):
        raise RuntimeError(f"Published test selection failed: {code}, {log.getvalue()}")
    return outcomes


def worker(root, example):
    finder = Overlay(root)
    sys.meta_path.insert(0, finder)
    from astropy import units as u
    from importlib.metadata import version

    values = {
        "s-1": u.s**-1, "m/s/kg": u.m / (u.s*u.kg), "m/kg/s": u.m / (u.s*u.kg),
        "m/s-1/kg": u.m*u.s/u.kg, "m/kg/s-1": u.m*u.s/u.kg,
        "10-26W/m2/Hz": u.Jy, "10-26W/m2/s-1": u.Jy,
        "J/m/s": u.J/(u.m*u.s), "J/(m/s)": u.J*u.s/u.m,
        "10+3J/m/s/kpc2": u.Unit(1000*u.J/(u.m*u.s*u.kpc**2)),
        "10-7J/s/kpc2": u.Unit(1e-7*u.J/(u.s*u.kpc**2)),
    }
    output = {text: query(lambda s: u.Unit(s, format="cds", parse_strict="raise"), text, target)
              for text, target in values.items()}
    read_mrt = table_reader(example)
    table_output = {text: query(read_mrt, text, target) for text, target in values.items()}
    assert u.Hz == u.s**-1 and u.Jy == u.Unit(1e-26*u.W/(u.m**2*u.Hz))
    repaired = example
    for column in ("sbcont", "sbline"):
        old = f"{column}_unit.to(expected_{column}.unit, 1) - 1"
        assert repaired.count(old) == 1
        repaired = repaired.replace(old, f"{column}_unit.to(expected_{column}.unit, 1) / expected_{column}.value - 1")
    tests = {"archived": archived_test(example), "scale_corrected": archived_test(repaired)}
    active = {}
    for module, file in finder.modules.items():
        if module in sys.modules:
            assert Path(sys.modules[module].__file__).resolve() == file.resolve()
            active[module] = sha(file.read_bytes())
    assert {"astropy.units.format.cds", "astropy.io.ascii.cds"} <= active.keys(), list(active)
    return {"queries": output, "mrt_queries": table_output, "archived_example": tests, "active_module_hashes": active,
            "runtime": {name: version(name) for name in ("astropy", "numpy", "pyerfa", "PyYAML", "packaging")},
            "python": platform.python_version()}


def apply_sources(folder, patch):
    includes = [f"--include={name}" for name in FILES]
    subprocess.run(["git", "apply", "--no-index", "--whitespace=nowarn", *includes, "-"],
                   cwd=folder, input=patch.encode(), check=True, capture_output=True)


def minimum_refutations(rows, method):
    observed = [rows[name][method] for name in ("A", "B", "C", "D", "E", "open_hands")]
    menu = sorted(observed[0])
    if any(all(q["matches_expected"] for q in row.values()) for row in observed):
        return {"all_six_refuted": False}
    for size in range(1, len(menu) + 1):
        covers = [qs for qs in combinations(menu, size)
                  if all(any(not row[q]["matches_expected"] for q in qs) for row in observed)]
        if covers:
            return {"all_six_refuted": True, "minimum_size_in_menu": size, "sets": covers}
    raise AssertionError("No cover for individually refuted candidates")


def replay(assets, python):
    for name in FILES + [TEST_FILE]:
        acquire(assets/"base"/name, ASTROPY+name)
    test_delta = reference_patch(assets)
    src = acquire(assets/"pool.json", TRAJ+"09_solution_ensemble.json")
    assert sha(src) == "d9bbd04dcbeba5dddc1fcaf2b0680d48c21ae2cfee07c0961bf2969056cfc575"
    pool = json.loads(src)
    supplied = {sha(p.encode()): p for p in pool["patch_to_results"]}
    manifest = json.loads((COHORT/"public-manifest.json").read_bytes())
    assert set(supplied) == set(manifest["candidate_sha256"].values()) and not any(pool["patch_to_results"].values())
    extra = acquire(assets/"open_hands.diff", OPENHANDS+"patch.diff")
    assert sha(extra) == "fba70bd53ce36b73d046cdb5461ed9ae963d982a9a79cebdfe2fd9e3ff1bc0bb"
    official = acquire(assets/"official.json", OPENHANDS+"report.json")
    assert json.loads(official)[TASK]["resolved"] is True
    standard = acquire(assets/"standard.html", STANDARD)
    standard_lines = standard.decode("latin1").splitlines()
    assert all(any(label in l and rhs in l for l in standard_lines) for label, rhs in
               [(">Hertz", "&#8211;1"), (">Jansky", "/Hz")])
    variants = {"base": ""}
    variants.update({name: supplied[digest] for name, digest in manifest["candidate_sha256"].items()})
    variants.update({"open_hands": extra.decode(), "open_hands_signed_power": extra.decode()})
    rows = {}
    for name, patch in variants.items():
        with tempfile.TemporaryDirectory(prefix="cds-one-case-") as scratch:
            folder = Path(scratch)
            shutil.copytree(assets/"base"/"astropy", folder/"astropy")
            if patch:
                apply_sources(folder, patch)
            if name == "open_hands_signed_power":
                source = (folder/GRAMMAR).read_text()
                assert source.count("powers.append(abs(power))") == 1
                (folder/GRAMMAR).write_text(source.replace("powers.append(abs(power))", "powers.append(power)"))
            before = sha((folder/TABLE).read_bytes())
            # The example writes its fixture in cwd. All modules and fixtures in
            # that directory are private to this one variant.
            command = [str(python), "-I", "-B", str(Path(__file__).resolve()), "--worker", str(folder),
                       "--assets", str(assets)]
            if name in ("base", "open_hands", "open_hands_signed_power"):
                subprocess.run(["git", "apply", "--no-index", "--include="+TEST_FILE, "-"],
                               cwd=folder, input=test_delta, capture_output=True, check=True)
                shutil.copyfile(folder/TEST_FILE, folder/"test_14369_published.py")
                command.append("--score-three")
            env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
            proc = subprocess.run(command, cwd=folder, text=True, capture_output=True, env=env, timeout=50)
            if proc.returncode:
                raise RuntimeError(f"{name}: {proc.stderr}")
            rows[name] = json.loads(proc.stdout)
            if name in ("base", "open_hands", "open_hands_signed_power"):
                assert rows[name]["active_module_hashes"]["astropy.units.format.cds_parsetab"] == before
            assert before == sha((folder/TABLE).read_bytes())
    example_hash = sha(pool["example_test"].encode())
    return {
        "task": TASK, "base": BASE, "archive": ARCHIVE, "pool_sha256": sha(src),
        "published_test_patch_sha256": sha(test_delta),
        "official_open_hands_sha256": sha(official), "open_hands_patch_sha256": sha(extra),
        "original_candidate_sha256": manifest["candidate_sha256"], "standard_url": STANDARD,
        "standard_sha256": sha(standard), "example_test_sha256": example_hash,
        "example_byte_identical_to_archived_final_round_source": {
            f.name: example_hash == sha(f.read_bytes()) for f in sorted((COHORT/"reader/probes").glob("round-*.py"))
        },
        "minimum_refuting_sets_on_six": {method: minimum_refutations(rows, method)
                                          for method in ("queries", "mrt_queries")},
        "variants": rows,
    }


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--assets", required=True, type=Path, help="temporary download cache")
    args.add_argument("--python", type=Path, default=Path(sys.executable), help="Astropy 5.2.1 interpreter")
    args.add_argument("--worker", type=Path)
    args.add_argument("--score-three", action="store_true", help=argparse.SUPPRESS)
    options = args.parse_args()
    if options.worker:
        packet = json.loads((options.assets/"pool.json").read_bytes())
        result = worker(options.worker, packet["example_test"])
        if options.score_three:
            f2p = json.loads((options.assets/"official.json").read_bytes())[TASK]["tests_status"]["FAIL_TO_PASS"]
            assert not f2p["failure"] and len(f2p["success"]) == 3
            result["three_published_fail_to_pass"] = score_three_tests([n.split("::", 1)[1] for n in f2p["success"]])
    else:
        result = replay(options.assets.resolve(), options.python.absolute())
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
