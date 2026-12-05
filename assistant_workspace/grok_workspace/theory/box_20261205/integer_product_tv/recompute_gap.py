#!/usr/bin/env python3
"""Recompute the archive-only paired 95% certificate from compact receipts."""
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parent
projected = json.loads((root / 'projected-tv-word48.json').read_bytes())
fallback = json.loads((root / 'fallback-counts.json').read_bytes())
alpha = .025
err = math.sqrt(math.log(2 * len(projected['rows']) * len(projected['M']) * projected['grid'] / alpha) / (2 * projected['n']))
out = {}
for i, m in enumerate(projected['M']):
    part = fallback[str(m)]
    assert projected['sha'] == part['source_sha']
    lower = []
    keys = []
    for row in projected['rows']:
        assert len(row['halves']) == 2
        for h, half in zip(('counts_h1', 'counts_h2'), row['halves']):
            keys.append((row['id'], h))
            v = half[i]
            lower.append(max(0, v['estimate'] - v['analytic_interpolation_slack'] - err))
    assert keys == [(v['id'], v['half']) for v in part['cells']]
    n = sum(v['n'] for v in part['cells'])
    assert len({v['n'] for v in part['cells']}) == 1
    misses = sum(v['fail'] for v in part['cells'])
    empirical_failure = misses / n
    fallback_upper = min(1, empirical_failure + math.sqrt(math.log(1 / alpha) / (2 * n)))
    all_mix_lower = sum(lower) / len(lower)
    out[m] = dict(coverage=1 - 2 * alpha, cap=part['cap'], trials=n, misses=misses,
                  integer_hull_average_tv_lower=all_mix_lower, fallback_upper=fallback_upper,
                  gap_lower=all_mix_lower - fallback_upper)
print(json.dumps(out, indent=2))
