"""Replay Astropy 13579's locked one-line test intervention on one edit stream."""

import argparse
from hashlib import sha256
import importlib.abc
import importlib.util
import json
from pathlib import Path
import platform
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


WRAPPER = Path("astropy/wcs/wcsapi/wrappers/sliced_wcs.py")
MODULE = "astropy.wcs.wcsapi.wrappers.sliced_wcs"
TRACE = "04_editing_state_machines/4.json"
GRADES = "06_sample_evaluation_intermediate_edits.json"
BASE = "0df94ff7097961e92fd7812036a24b145bc13ca8"
TEST_INDEX = 1
OLD = "    world_coords = [[0.0, 0.0, 1.05]]  # coordinates at reference values"
NEW = "    world_coords = [fits_wcs.wcs.crval.tolist()]  # coordinates at reference values"
PINNED = {
    "task-metadata.json": "86b8c5f9e0bfa11b06725b6425387d2e4cdbc0126e21ccdbf00fa92984b450b8",
    TRACE: "596971e6ac9b2b48921e168c858140f0fa7cd6c1a30435aba88da9eb0026a3bc",
    f"base/{WRAPPER}": "89ed2a3746da4c2c99da0eb15c23e3fd48e87c93ea33d4ab590457a99c6d1a3c",
    GRADES: "f1f2042818f786229ba0aa549043e09697583631043007154bd35cb08a9aca28",
}


def digest(data):
    return sha256(data).hexdigest()


def pinned(cache, name):
    data = (cache / name).read_bytes()
    if digest(data) != PINNED[name]:
        raise ValueError(f"Frozen input differs: {name}")
    return data


class Overlay(importlib.abc.MetaPathFinder):
    def __init__(self, source):
        self.source = source

    def find_spec(self, fullname, path=None, target=None):
        if fullname == MODULE:
            return importlib.util.spec_from_file_location(fullname, self.source)
        return None


def child(source, test):
    sys.meta_path.insert(0, Overlay(source))
    from astropy.wcs import wcsapi
    from astropy.wcs.wcsapi.wrappers import sliced_wcs
    if Path(sliced_wcs.__file__).resolve() != source or wcsapi.SlicedLowLevelWCS is not sliced_wcs.SlicedLowLevelWCS:
        raise RuntimeError("The test did not import the frozen or patched wrapper")
    runpy.run_path(str(test), run_name="__main__")


def archive_history(trace):
    attempts = trace["attempt_history"]
    baseline = trace["original_codebase_outputs"]
    edited = trace["edited_codebase_outputs"]
    if len(baseline) != len(attempts) + 1 or len(edited) != len(attempts):
        raise ValueError("Trace outcomes do not align with its attempts")
    if trace["initial_test_file"] != trace["test_files"][0]:
        raise ValueError("Trace starts with a different initial test")
    test_index, patch_index = 0, -1
    rows = [{"attempt": 0, "test_index": test_index, "patch_index": None, "baseline_index": 0}]
    for index, action in enumerate(attempts):
        if action == "EMITTED_EDIT":
            patch_index += 1
        elif action == "EMITTED_TEST":
            test_index += 1
        else:
            raise ValueError(f"Unexpected attempt type: {action}")
        if patch_index < 0:
            raise ValueError("The editing trace has no current patch")
        rows.append({"attempt": index + 1, "test_index": test_index, "patch_index": patch_index,
                     "baseline_index": index + 1, "edited_index": index})
    if (patch_index + 1, test_index + 1) != (len(trace["patches"]), len(trace["test_files"])):
        raise ValueError("Trace history does not reach every archived patch and test")
    return rows


def replay_one(source, script, workspace):
    call = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--child", str(source), str(script)]
    result = subprocess.run(call, cwd=workspace, capture_output=True, text=True, encoding="utf-8", timeout=25)
    stdout = result.stdout
    stderr = result.stderr.replace(str(workspace), "<scratch>")
    observed = {"exit_code": result.returncode, "stdout": stdout, "stderr": stderr,
                "entered_slice_check": "=== Testing sliced 2D WCS transformation ===" in stdout}
    for key, prefix in (("reference_values", "Reference values (CRVAL):"),
                        ("full_pixels", "Output pixel coordinates:"),
                        ("sliced_pixels", "Sliced WCS world_to_pixel result:")):
        match = re.search(rf"^{re.escape(prefix)}\s+([^\n]+)", stdout, re.M)
        if match:
            observed[key] = match.group(1)
    failed_check = re.search(r"TEST FAILED: ([^\n]+)", stdout)
    if failed_check:
        observed["failed_check"] = failed_check.group(1)
    if stderr:
        observed["stderr_last_line"] = stderr.splitlines()[-1]
    return observed


def archive_match(local, recorded, input_kind, index):
    return {
        "source_array": input_kind,
        "index": index,
        "exit_code": recorded["exit_code"],
        "timed_out": recorded["timed_out"],
        "stdout_sha256": digest(recorded["stdout"].encode()),
        "same_stdout": local["stdout"] == recorded["stdout"],
        "same_exit_code": local["exit_code"] == recorded["exit_code"],
    }


def environment():
    import astropy
    import numpy
    from astropy.wcs import _wcs

    return {"python": platform.python_version(), "numpy": numpy.__version__, "astropy": astropy.__version__,
            "wcslib": _wcs.__version__, "platform": platform.system(), "architecture": platform.machine(),
            "overlay_module": MODULE}


def apply_wrapper(workspace, index, frozen_source, patch):
    root = workspace / ("base" if index is None else f"patch-{index}")
    target = root / WRAPPER
    target.parent.mkdir(parents=True)
    target.write_bytes(frozen_source)
    if patch is not None:
        subprocess.run(["git", "apply", "--no-index", "--whitespace=nowarn", "-"], cwd=root,
                       input=patch.encode(), capture_output=True, check=True)
    return target


def replay(cache):
    runtime = environment()
    meta = json.loads(pinned(cache, "task-metadata.json"))
    trace = json.loads(pinned(cache, TRACE))
    frozen_source = pinned(cache, f"base/{WRAPPER}")
    if meta["base_commit"] != BASE or meta["id"] != "astropy__astropy-13579" or trace["sample_index"] != 4:
        raise ValueError("Expected the locked 13579 base and sample index 4")
    patch_texts = trace["patches"]
    if len(patch_texts) != len(set(patch_texts)) or len(patch_texts) != 5:
        raise ValueError("Expected five distinct exact diffs")
    original = trace["test_files"][TEST_INDEX]
    if original.splitlines().count(OLD) != 1:
        raise ValueError("The exact locked substitution must target one line")
    corrected = original.replace(OLD, NEW, 1)
    original_lines, corrected_lines = original.splitlines(), corrected.splitlines()
    changed = [index + 1 for index, (x, y) in enumerate(zip(original_lines, corrected_lines)) if x != y]
    if len(original_lines) != len(corrected_lines) or changed != [original_lines.index(OLD) + 1]:
        raise ValueError("The probe must differ on only the frozen input line")
    history = archive_history(trace)

    cases = []
    with TemporaryDirectory(prefix="wcs-13579-replay-") as folder:
        workspace = Path(folder).resolve()
        scripts = {kind: workspace / f"{kind}.py" for kind in ("original", "corrected")}
        scripts["original"].write_bytes(original.encode())
        scripts["corrected"].write_bytes(corrected.encode())
        for index in (None, *range(len(patch_texts))):
            patch = patch_texts[index] if index is not None else None
            target = apply_wrapper(workspace, index, frozen_source, patch)
            trials = {kind: replay_one(target, script, workspace) for kind, script in scripts.items()}
            comparisons = []
            for event in history:
                if event["test_index"] != TEST_INDEX:
                    continue
                if index is None:
                    name, position = "original_codebase_outputs", event["baseline_index"]
                elif event["patch_index"] == index:
                    name, position = "edited_codebase_outputs", event["edited_index"]
                else:
                    continue
                comparisons.append(archive_match(trials["original"], trace[name][position], name, position))
            cases.append({"patch_index": index, "patch_sha256": digest(patch_texts[index].encode()) if index is not None else None,
                          "applied_wrapper_sha256": digest(target.read_bytes()),
                          "archived_original_matches": comparisons, **trials})

    # Author scoring is joined only after the ungraded CPU trials have finished.
    grades = json.loads(pinned(cache, GRADES))["patch_to_results"]
    for row in cases:
        index = row["patch_index"]
        grade = grades[patch_texts[index]]["resolved"] if index is not None else None
        if index is not None and type(grade) is not bool:
            raise ValueError("Expected an author's boolean grade for every exact patch")
        row["author_resolved"] = grade
    corrected_passes = [row["patch_index"] for row in cases if row["corrected"]["exit_code"] == 0]
    author_passes = [row["patch_index"] for row in cases if row["author_resolved"] is True]
    for item in history:
        patch_index = item["patch_index"]
        item["baseline_exit_code"] = trace["original_codebase_outputs"][item["baseline_index"]]["exit_code"]
        if patch_index is not None:
            item["edited_exit_code"] = trace["edited_codebase_outputs"][item["edited_index"]]["exit_code"]
            item["patch_author_resolved"] = grades[patch_texts[patch_index]]["resolved"]
    return {
        "case_id": meta["id"], "base_commit": BASE, "sample_index": 4,
        "input_sha256": PINNED,
        "environment": runtime,
        "patch_command": "git apply --no-index --whitespace=nowarn -",
        "intervention": {"trace_test_index": TEST_INDEX, "line": changed[0], "original_line": OLD,
                         "corrected_line": NEW, "original_test_sha256": digest(original.encode()),
                         "corrected_test_sha256": digest(corrected.encode())},
        "archive_attempt_alignment": history,
        "versions": cases,
        "corrected_selftest_pass_patch_indices": corrected_passes,
        "author_resolved_patch_indices": author_passes,
        "corrected_pass_set_equals_author_pass_set": set(corrected_passes) == set(author_passes),
        "all_original_fail_before_slice": all(row["original"]["exit_code"] == 2 and not row["original"]["entered_slice_check"]
                                              for row in cases),
        "combined_archived_stdout_and_exit_exact": all(rec["same_stdout"] and rec["same_exit_code"] and not rec["timed_out"]
                                                       for row in cases for rec in row["archived_original_matches"]),
    }


def replay_initial(cache, primary):
    runtime = environment()
    original_receipt = primary.read_bytes()
    prior = json.loads(original_receipt)
    trace = json.loads(pinned(cache, TRACE))
    frozen_source = pinned(cache, f"base/{WRAPPER}")
    if prior["environment"] != runtime or prior["input_sha256"] != PINNED:
        raise ValueError("The initial test control must use the primary replay environment and frozen inputs")
    initial = trace["test_files"][0]
    if trace["initial_test_file"] != initial:
        raise ValueError("Expected the exact initial self-test")

    variants = prior["versions"]
    if [row["patch_index"] for row in variants] != [None, *range(len(trace["patches"]))]:
        raise ValueError("Different variant order in the primary receipt")
    cases = []
    with TemporaryDirectory(prefix="wcs-13579-initial-") as folder:
        workspace = Path(folder).resolve()
        script = workspace / "initial.py"
        script.write_bytes(initial.encode())
        for row in variants:
            index = row["patch_index"]
            patch = trace["patches"][index] if index is not None else None
            target = apply_wrapper(workspace, index, frozen_source, patch)
            source_sha256 = digest(target.read_bytes())
            if source_sha256 != row["applied_wrapper_sha256"]:
                raise ValueError(f"Different wrapper source for patch index {index}")
            result = replay_one(target, script, workspace)
            cases.append({"patch_index": index, "applied_wrapper_sha256": source_sha256,
                          "initial": result, "initial_pass": result["exit_code"] == 0,
                          "corrected_pass": row["corrected"]["exit_code"] == 0,
                          "author_resolved": row["author_resolved"]})

    return {
        "case_id": prior["case_id"], "sample_index": prior["sample_index"],
        "primary_replay_sha256": digest(original_receipt),
        "initial_test_trace_index": 0, "initial_test_sha256": digest(initial.encode()),
        "corrected_test_sha256": prior["intervention"]["corrected_test_sha256"], "environment": runtime,
        "comparison_order": [case["patch_index"] for case in cases],
        "initial_pass_vector": [case["initial_pass"] for case in cases],
        "corrected_pass_vector": [case["corrected_pass"] for case in cases],
        "differing_patch_indices": [case["patch_index"] for case in cases
                                    if case["initial_pass"] != case["corrected_pass"]],
        "versions": cases,
    }


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--child":
        child(Path(sys.argv[2]), Path(sys.argv[3]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--initial-against", type=Path, metavar="PRIMARY_REPLAY")
    args = parser.parse_args()
    result = replay(args.archive) if args.initial_against is None else replay_initial(args.archive, args.initial_against)
    serialized = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
    with args.output.open("xb") as handle:
        handle.write(serialized)
    print(f"{digest(serialized)}  {args.output}")


if __name__ == "__main__":
    main()
