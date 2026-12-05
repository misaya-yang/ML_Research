# P3 RESULTS (gate frozen in PREREG_P3.md, sha in PREREG_P3.sha256). Computed 2026-12-05 ~10:40 EST on box CPU.

| model (n=10) | OURS R2 RMSE | best baseline (CS/jack) | RMSE gain | OURS AUROC | best Shannon AUROC | AUROC gap |
|---|---|---|---|---|---|---|
| Gemma-2B | 0.815 | 0.794 (R2_chaoshen) | -2.7% | 0.809 | 0.827 (SH_plugin) | -0.018 |
| Gemma-7B | 0.819 | 0.822 (R2_chaoshen) | +0.3% | 0.847 | 0.855 (SH_plugin) | -0.008 |
| Llama-3-70B-Instruct | 0.561 | 0.564 (R2_jack) | +0.4% | 0.886 | 0.882 (SH_plugin) | +0.003 |
| Llama-3-8B-Instruct | 0.625 | 0.630 (R2_jack) | +0.9% | 0.837 | 0.834 (SH_plugin) | +0.003 |
| Llama-3-8B | 0.800 | 0.801 (R2_chaoshen) | +0.2% | 0.840 | 0.846 (SH_plugin) | -0.006 |

VERDICT: **KILL** (max gain 0.9%; gate needs >=20% in 3/5, KILL if <5% in all).

Side observations (not gated): all estimators give nearly the same error-prediction AUROC within a model (spread ~0.02 at n=10, ours lowest at n=5); oracle Shannon SE of 10k-sample MATH laws is dominated by a long tail of singleton wrong answers, so every Shannon estimator has RMSE 0.8-3 nats at n=10. Secondary Qwen pools (oracle = 64-sample plugin): jackknife R2 is best; ours worse.
