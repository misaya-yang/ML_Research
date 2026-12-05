# 2026-12-03 integration receipt

Base: `23f0cd799d729bb7df8fb43de9059873f4896a09`.
Branch: `integration/20261203`.

## Source order and resolutions

1. `0a6e055`: Claude A1 experiments, review lessons and plan. Git merge
   `f36232c`, no conflict.
2. `1955a52`: A100 handoff review. Git merge `e99906b`, no conflict.
3. `c74cdef`: APD archive only. Git merge `7a68485`, no conflict; its
   shared review ancestry already supplies the same review, not two copies.
4. `da628e3` and its parent `e66c2ce`: original Air commits imported
   from a verified Git bundle; Git merge `124264b`, no conflict.
5. C5 and the fixed-order constant note were already on base main:
   `A_STAR_Long/core/WALD_FIXED_ORDER.md` and `WALD_CONSTANTS.md`.
   Kept them as is, rather than copying a second version over them.
6. GPT Pro `gpt-theory-20261203` (tip inspected `2cc0f09`): imported
   its `theory_pro/` files without rewriting Claude's prose or C5, checking
   bytes against GitHub blob IDs. No overlapping paths. Literature and
   proof claims remain attributed and are not automatically treated as
   verified by the integration smoke tests.

The integration changes also preserve complete JSONL records across a torn
last line, forward smoke limits through the manifest runner, make GPQA
opt-in, validate complete Table 3 grids/index coverage, keep separate exp7
argmaxes, and add the [GPU runbook](../../archive/runbooks/a1_theory_exps_RUNBOOK_GPU.md).
No PDFs, model outputs, or new GPQA samples are tracked.

## Data and operation

| Key | dataset / config / split | count | verification |
|---|---|---:|---|
| math500 | HuggingFaceH4/MATH-500 / default / test | 500 | M4 `--list` |
| aime2024 | Maxwell-Jia/AIME_2024 / default / train | 30 | M4 `--list` |
| aime2025-I | opencompass/AIME2025 / AIME2025-I / test | 15 | M4 `--list` |
| aime2025-II | opencompass/AIME2025 / AIME2025-II / test | 15 | M4 `--list` |
| amc23 | math-ai/amc23 / default / test | 40 | M4 `--list` |
| gpqa_diamond | Idavidrein/gpqa / gpqa_diamond / train | 198 expected | [official benchmark](https://github.com/google-deepmind/gbench/blob/main/docs/evals/gpqa_diamond.md); not loaded without authentication |

A1 extreme CPU job on M4 started 14:43:18 UTC on `7a68485`, before
release-only GPU and reporting fixes. Its path is `~/a1_runs/extreme`.
Do not restart a live job due to a docs change. First-hour ETA is an
observation, not a pre-run promise. [Exp7 certificate and reproduction](EXP7_CERTIFICATE.md).

One imported Pro line had trailing whitespace; only that whitespace was
removed. Smoke, full quick pipeline (then resume/recheck), APD mock 6/6,
Air pruning/clustered inference 2/2 and 200 toy cases, integration regressions
3/3, and Pro gate/window checks completed with exit code zero. GPU smoke
itself is pending actual CUDA availability. No external model request was made.
