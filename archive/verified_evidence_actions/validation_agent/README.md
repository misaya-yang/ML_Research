# Independent validation

The Guardian replay and the Petersen knapsack comparison answer different questions. The first reuses actual archived language-model responses. The second tests the mathematical certificate projection with a classical solver.

## Petersen, OR-Library

All seven problems from the published `mknap1` file are included. The incumbent was already optimal once. Native HiGHS with an objective cutoff, classical reduced-cost fixing with the same full dual certificate, and exact substitution of forced variables each returned all seven published optima. The six problems requiring improvement were ties. The three methods made zero model calls.

| OR-Library instance | First feasible value | Native cutoff | Classical fixing | Projected certificate |
|---|---:|---:|---:|---:|
| 1 | 3800 | 3800 | 3800 | 3800 |
| 2 | 8336.9 | 8706.1 | 8706.1 | 8706.1 |
| 3 | 3825 | 4015 | 4015 | 4015 |
| 4 | 5455 | 6120 | 6120 | 6120 |
| 5 | 11970 | 12400 | 12400 | 12400 |
| 6 | 9888 | 10618 | 10618 | 10618 |
| 7 | 15540 | 16537 | 16537 | 16537 |

Each arm had one thread, 1.0 second elapsed, and at most 64 MIP nodes. The common greedy first pass, LP, integer certificate checking, projection, solving and final check were charged to each arm. Slowest reported elapsed time was 0.168 seconds for the native cutoff, 0.176 for classical fixing and 0.177 for projection. The original receipt retains all full vectors, dual multipliers, per-arm CPU and elapsed times. Independent exact arithmetic rechecked all 21 returned vectors and all seven identities; no late or numerically rejected vectors occurred. Several instances are nested, so these results describe this published suite.

The defect budget in this setting is a reduced-cost inequality. Integer checking is valuable but does not establish a new optimizer. Boussier, Vasquez, Vimont, Hanafi and Michelon (2010) already give the reduced-cost sum bound in Eq. (5). [Paper](https://doi.org/10.1016/j.dam.2009.08.007) · [Author's OR-Library description](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mknapinfo.html) · [Data](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/mknap1.txt)

From the parent directory of `validation_agent`, audit the saved receipt using only the Python standard library. Recompute in a separate output location to retain the original timings.

```bash
python validation_agent/audit.py
python validation_agent/validate.py --output /tmp/petersen_replay.json
python validation_agent/audit.py /tmp/petersen_replay.json
```

Validated with Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and its HiGHS 1.8.0 backend. The pre-run protocol, exact source values and complete receipt are beside this file.

## Guardian wordplay

The complete frozen-sample experiment, per-question accounting and one-command rebuild instructions are in `guardian/README.md`.
