# Exact mean-cost breakpoint before fitting a threshold
For fixed noninteger alpha=k+beta, k>=2, use the same sampler implementations as common.py. Let S=Z_(alpha-1), U=Z_k E[CFTP_k], a=(k/mu_k)^beta, D=(k-1) S, and L_k=2+sum_(j=2)^(k-1) Z_j. Then (multiply all expected calls by Z_alpha):

- Wald: k*S+a*U.
- CFTP+Mendo: S+U.
- Early rejection+Mendo: S+L_k.

Therefore Wald beats the better of the two exactly when

    F = min{ (1-a)*U/D, L_k/(D+a*U) } > 1.

Equivalently if mu_k>k, the window is D/(1-a) < U < (L_k-D)/a. No universal one-sided threshold in concentration or collision scale follows from this: saving must amortize the (k-1)*S term, but excess CFTP cost loses to rejection. If L_k<=D, no strict win is possible for that histogram under this comparison. Point-mass gives a=1 and impossible strict win. At k=1 all three implementations coincide in distribution and expected cost.

For alpha=2.75 specifically L_2=2 and D=Z_1.75<=1. Estimate U by a fresh CFTP-only pilot on the frozen histogram (never reuse observed outcomes to label training vs test). Report F as an eventual-mean mechanistic diagnostic; it is unavailable from a line of text, does not assert the structural gate and does not evaluate a fixed deadline or real GPU latency. A cheap F proxy replaces E[CFTP_k] by mu_k; do not claim its predictive accuracy without disjoint tests. The exact identities are in Claude_worksapce/a1_theory_exps/common.py (functionals, wald_identity).

Prospective synthetic cross-check: the standalone `verify_feature.py` estimates E[CFTP_k] with independent CFTP-only samples (8,192 per PMF) and compares the predicted direction to earlier independently generated Wald/control capped (2,048) outcomes. It agrees in 17/18 cells, with the remaining near-tie's RMST CI crossing 1. This is validation of the cost identity's use on chosen synthetic inputs, not an accuracy result for actual LLM answers.

```sh
cd "$HOME/a1_runs/dots-m4-night/loss"
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "$HOME/miniconda3/bin/python" -B verify_feature.py \
  --repo "$HOME/paper_project/ICML_2027" --in full --out full/feature_receipt.json
```

> 注（2026-12-05 整理）：`manifest.json` 记录的 `Claude_worksapce/a1_theory_exps/common.py` sha256 是 `ab27eac3…`，对应整理前的版本；整理时为适应新位置在其中加了一行 `sys.path`（`theory/pro_screen_20261130`），现在的 sha256 是 `085228e3…`。manifest 未改。`wald_loss.py` 遇到 out 目录里已有不同 manifest 会拒绝续跑，同目录重跑需用新 out 目录；旧版 common.py 可从整理前的提交取回。
