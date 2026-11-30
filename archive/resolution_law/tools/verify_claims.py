#!/usr/bin/env python3
"""Every number reported in FINAL_REPORT.md must be a claim here, traced to a JSON produced by an analysis script.

claims.json = [
  {"id": "L1_branch2_gamma_B4", "value": 0.987, "source": "results/local_runs/resolution_law_20261128/analysis/validation/validation.json",
   "key": "cells.L1.branch2.B4.gamma_real", "tol": 0.0005, "text": "L1 pair-branching at 4x budget: Gamma = 0.987"}
]
key: dot path; integers index lists. tol: absolute tolerance for rounding (default 1e-9).
Check: the source exists, the key resolves, |value - source| <= tol, and the claim's 'text' appears verbatim in FINAL_REPORT.md
(or in the file named by an optional 'report' field). Exit 1 on any failure.
"""
import json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
WS = REPO / "experiments" / "resolution_law"


def resolve(obj, key):
    for part in key.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def main():
    path = WS / "claims.json"
    if not path.exists():
        print("claims.json missing"); return 1
    claims = json.loads(path.read_text())
    bad = 0
    cache = {}
    for c in claims:
        cid = c.get("id", "?")
        try:
            src = REPO / c["source"]
            if src not in cache:
                cache[src] = json.loads(src.read_text())
            got = resolve(cache[src], c["key"])
            tol = float(c.get("tol", 1e-9))
            if isinstance(got, bool) or isinstance(c["value"], bool) or not isinstance(got, (int, float)):
                ok = got == c["value"]
            else:
                ok = abs(float(got) - float(c["value"])) <= tol
            report = REPO / c.get("report", "experiments/resolution_law/FINAL_REPORT.md")
            in_text = report.exists() and c.get("text", "") and c["text"] in report.read_text()
            if not ok:
                bad += 1; print(f"FAIL {cid}: claimed {c['value']} but {c['source']}:{c['key']} = {got}")
            elif not in_text:
                bad += 1; print(f"FAIL {cid}: claim text not found verbatim in {report.name}")
        except Exception as e:  # missing file/key is a failure, never a skip
            bad += 1; print(f"FAIL {cid}: {type(e).__name__}: {e}")
    print(f"{len(claims) - bad}/{len(claims)} claims verified")
    return 1 if bad or not claims else 0


if __name__ == "__main__":
    sys.exit(main())
