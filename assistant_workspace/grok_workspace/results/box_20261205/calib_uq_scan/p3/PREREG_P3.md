# P3 — small-n semantic-entropy / Renyi-2 estimation (CPU, box). Frozen 2026-12-05 10:35 EST BEFORE any P3 number is computed.
Data (primary): Monkey Business MATH answer laws, /workspace/icml_audit/a1_b0/data/laws_*.json (5 models x 128 problems; 10k-sample empirical law = oracle; all correct answers merged into one label; label = canonical answer string).
Data (secondary, reported only): Qwen2.5-1.5B / 7B MATH500 pools (64 samples/problem; oracle = plugin on all 64; subsample without replacement).
Sample sizes n in {5,10,20}; R=400 i.i.d. resamples per problem (primary).
Targets: Shannon H(p) and Renyi-2 H2(p) = -log sum p^2 of the oracle law.
Estimators:
  Shannon: plugin, Miller-Madow, jackknife, Chao-Shen (coverage-adjusted Horvitz-Thompson, coverage C = 1 - f1/n, f1=n-1 guard), Dirichlet posterior mean (Wolpert-Wolf, a=0.5).
  Renyi-2: plugin -log sum (c/n)^2; jackknife of plugin; Chao-Shen-style coverage-adjusted (-log sum (C c/n)^2 / (1-(1-C c/n)^n)... HT weights); OURS = -log max(U, 1/C(n,2)) with U = sum c(c-1) / (n(n-1)) (unbiased collision U-statistic, clipped).
Metrics per (model, n, estimator): RMSE to oracle target (pooled over problems x resamples); AUROC of the estimate for predicting that the majority vote of the same n samples (ties uniform) is wrong.
Gate (n=10, primary data): PASS iff OURS lowers Renyi-2 RMSE by >=20% vs the better of {Chao-Shen-adjusted Renyi-2, jackknife Renyi-2} in >=3/5 models AND OURS' AUROC is not worse by >0.01 than the best Shannon estimator's AUROC (per model, same >=3/5 models).
KILL iff OURS gains <5% RMSE vs that better baseline in every model. Otherwise INCONCLUSIVE.
