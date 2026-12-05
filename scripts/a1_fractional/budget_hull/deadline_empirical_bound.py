#!/usr/bin/env python3
"""Fixed-panel upper bound on output-law bias from a coupling failure.

Use independent paths, possibly nonidentical labels/context laws. Keep an
unresolved continuation as a potential failure, not as a dropped observation.
For a horizon family, specify all planned endpoints before looking at data.
"""
import argparse
import json
import math
from pathlib import Path


def kl(x, y):
    return ((0.0 if x == 0 else x * math.log(x / y)) +
            (0.0 if x == 1 else (1 - x) * math.log((1 - x) / (1 - y))))


def upper(events, total, risk=.05, planned_endpoints=1):
    if not (0 <= events <= total and total > 0 and
            0 < risk < 1 and planned_endpoints >= 1):
        raise ValueError("invalid event counts or risk allocation")
    if events == total:
        return 1.
    cutoff = math.log(planned_endpoints/risk) / total
    if events == 0:
        return -math.expm1(-cutoff)
    lo, hi = events / total, 1.
    for _ in range(55):
        m = (lo + hi) / 2
        if m >= 1:
            break
        if kl(events / total, m) > cutoff:
            hi = m
        else:
            lo = m
    return hi


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qwen-score", type=Path)
    p.add_argument("--events", type=int)
    p.add_argument("--unresolved", type=int, default=0)
    p.add_argument("--total", type=int)
    p.add_argument("--risk", type=float, default=.05)
    p.add_argument("--planned-endpoints", type=int, default=1)
    a = p.parse_args()
    if a.qwen_score is not None:
        if a.events is not None or a.total is not None:
            p.error("use one input format")
        raw = json.loads(a.qwen_score.read_text())
        a.total = raw["n"] * raw["reps"]
        count = raw["methods"]["wald_fallback"]["fallback"][0] * a.total
        a.events = round(count)
        if abs(count - a.events) > 1e-8:
            p.error("reported average must reconstruct an integer count")
    if a.events is None or a.total is None or a.unresolved < 0:
        p.error("provide valid counts or --qwen-score")
    worse = a.events + a.unresolved
    print(json.dumps(dict(
        events=a.events, unresolved=a.unresolved, total=a.total,
        observed_failure_or_unresolved=worse/a.total,
        fixed_panel_TV_upper=upper(worse, a.total, a.risk, a.planned_endpoints),
        confidence=1-a.risk, simultaneous_endpoints=a.planned_endpoints,
    ), indent=2))


if __name__ == "__main__":
    main()
