"""Locate the NumPy warning on unmodified archived test 0; check two archive anchors."""

import argparse
import contextlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import HTML, OLD, Overlay, PANEL_HASH, READER, SOURCES, sha


def worker(folder, test):
    sys.meta_path.insert(0, Overlay(folder))
    import numpy as np
    records = []

    def capture(message, category, filename, lineno, file=None, line=None):
        if not issubclass(category, FutureWarning):
            return
        frames = []
        frame = sys._getframe(1)
        while frame:
            module = frame.f_globals.get("__name__")
            if frame.f_code.co_filename == "<archived_test_0>":
                module = "archived_test_0"
            if module in ("archived_test_0", "astropy.table.pprint", "astropy.io.ascii.html"):
                masked = [key for key, value in frame.f_locals.items() if value is np.ma.masked]
                frames.append({"module": module, "function": frame.f_code.co_name,
                               "line": frame.f_lineno, "masked_locals": sorted(masked)})
            frame = frame.f_back
        records.append({"message": str(message), "frames": frames})

    scope = {"__name__": "__main__"}
    # Mark archive frames by the original filename; changing __name__ above
    # would suppress the script's actual main entry point.
    body = compile(test, "<archived_test_0>", "exec")
    with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
        warnings.showwarning = capture
        try:
            exec(body, scope)
            exit_code = 0
        except SystemExit as e:
            exit_code = e.code or 0
    return {"exit": exit_code, "warnings": records}


def trace(cache, python, runs_file):
    import gzip
    data = (cache/"05.json").read_bytes()
    assert sha(data) == PANEL_HASH
    original = json.loads(data)
    runs = json.loads(gzip.decompress(runs_file.read_bytes()))
    candidates = json.loads((OLD/"ensemble_selector.json").read_bytes())["candidates"]
    out = {}
    for name in ("base", "0", "3"):
        with tempfile.TemporaryDirectory(prefix="format-warning-origin-") as tmp:
            folder = Path(tmp)
            for rel in SOURCES:
                (folder/rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(READER/rel, folder/rel)
            if name != "base":
                patch = candidates[int(name)]["patch"]
                subprocess.run(["git", "apply", "--no-index", "--include="+HTML, "-"], input=patch.encode(),
                               cwd=folder, capture_output=True, check=True)
            cmd = [str(python), "-I", "-B", str(Path(__file__).resolve()), "--cache", str(cache), "--worker", str(folder)]
            proc = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, check=True)
            out[name] = json.loads(proc.stdout)
            assert out[name]["exit"] == runs["observations"][name]["callable"][0]["exit"]
    anchors = {"base": original["test_outputs_on_empty_diff"]}
    for name, indices in runs["native_patch_indices_matching_expanded"].items():
        if indices:
            anchors[name] = original["test_outputs_per_edit"][indices[0]]
    def count(text):
        return len(re.findall(r"(?:^|: )FutureWarning: ", text, re.M))
    archived = {name: [count(row["stdout"]) for row in rows] for name, rows in anchors.items()}
    for name, counts in archived.items():
        assert counts == [count(row["stderr"]) for row in runs["observations"][name]["callable"]]
    return {"archived_future_warning_vectors_matching_replay": archived, "unmodified_test_0": out}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--cache", type=Path, required=True)
    args.add_argument("--python", type=Path)
    args.add_argument("--runs", type=Path)
    args.add_argument("--worker", type=Path)
    opts = args.parse_args()
    if opts.worker:
        panel = json.loads((opts.cache/"05.json").read_bytes())
        record = worker(opts.worker, panel["test_data"][0]["test"])
    else:
        record = trace(opts.cache.resolve(), opts.python.absolute(), opts.runs)
    print(json.dumps(record, indent=2, sort_keys=True))
