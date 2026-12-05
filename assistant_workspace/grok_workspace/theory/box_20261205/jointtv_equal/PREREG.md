# PREREG — equal joint-TV curve + Wald+plugin fill-in baseline
Written 2026-12-05 ~10:00 EST, before any outcome data were generated (only a throughput benchmark on one prefix was run).

## Question
Is "exact sampling gives lower joint TV than plugin-family approximate samplers at equal raw-draw budget" (Gemini joint-TV receipt) a real selling point, and in which regime? Measured as the raw draws n needed to reach a target panel-mean joint TV ε, normalised by E[T_M] (panel-mean Wald draws for M outputs).

## Fixed setup (reused read-only from Gemini's code; copies in code/)
- Spectra: the same 3 families x 64 unfiltered prefixes (qwen25_7b, granite33_8b, mistral7b_v03; full-vocab float64, gemini_plan_review/rerun/spectra). alpha = 2.75 (k=2, beta=3/4); Wald gate r=2; CFTP+Mendo r=1. Exactly Gemini's C++ samplers (wald_zipf_tv.cpp sha 29132de7…, unmodified, #included).
- M in {1, 32, 128}. (M=1 included as a side panel; the joint claim is M=32/128.)
- TV metric: panel mean over 64 prefixes of per-prefix joint TV vs q^{⊗M}.
  - Wald, CFTP+Mendo (abstain when budget exhausted): TV(n) = P(T_M > n) exactly; estimated from uncapped T samples, R_w = 16000 per prefix per M.
  - plugin / factorial / jackknife: Gemini's split-sample top-1-count projection witness (a lower bound on the true joint TV). R1 = 2000 (sign set), R2 = 18000 (unbiased witness) per (prefix, n). Same q̂ draws reused across M.
  - Hybrid "Wald + fill-in": run Wald with cap n; if all M outputs done, emit them; else keep the m exact outputs and fill the remaining M−m iid from q̂ built from ALL n observed draws (plugin variant = primary; jackknife variant = secondary). TV upper bound = P(T_M>n) (exact coupling); TV lower bound = same top-1-count projection witness (R1=2000, R2=10000).
- Budget grid for approximate/hybrid arms: n = round(128·2^{j/2}), j = 0..18 (128 … 65536). Hybrid only simulated where panel P(T_M>n) ≥ 0.1% (above that the UB already certifies TV ≤ 0.1%).
- Wald/CFTP: exact empirical survival evaluated on a log grid of 100 n values (64 … 2^17) for certification; point estimate at every integer n.
- ε grid: 0.5%, 1%, 2%, 5%.

## Statistics (family-wise 99%)
- Hoeffding, range-1 variables (Bernoulli miss indicators; witness X_r ∈ [−q_S, 1−q_S]), N = 64·R per panel cell, one-sided, Bonferroni over all certified cells (≈2,000 cells → δ_cell ≈ 5e-6). Target radius ≤ 0.25% (half of the smallest ε); R chosen accordingly.
- Clopper–Pearson 99% (Bonferroni) also reported for Bernoulli arms as a tighter, still exact, check.
- Equal-TV point estimate n_ε: Wald/CFTP = smallest integer n with empirical P(T>n) ≤ ε; approximate/hybrid = log-log interpolation of the witness mean on the grid (no extrapolation: if not reached by 65536, report "> 65536").
- Certified bounds: Wald/CFTP n_up = smallest grid n with Hoeffding UCB ≤ ε. Approximate n_low = largest grid n such that the witness Hoeffding LCB > ε at every grid n' ≤ n (approx TV certified > ε up to n_low). Certified ratio = n_low(approx) / n_up(Wald). A cell "passes Hoeffding" if certified ratio > 1 (Wald certified to need fewer draws). Because the approximate arms only have a lower bound, "approximate certified better" is not certifiable; such cells are reported as unresolved.
- Hybrid: n_ε bracket [interpolated n where witness-LB mean ≤ ε, Wald n_ε]. Hybrid vs plugin compared at equal n on the same projection (apples to apples), and certified where hybrid UB (=P(T>n), Hoeffding UCB) < plugin witness LCB.

## Success / failure criteria (decided now)
Primary statistic: for each (family, M∈{32,128}, ε), point ratio ρ = n_ε(best of plugin/factorial/jk) / n_ε(Wald), and certified ratio ρ_cert.
- PASS (joint TV is a real selling point): ρ ≥ 1.5 AND ρ_cert > 1 in all 6 (family, M) cells at ε = 1% and ε = 0.5%; AND at budget n = E[T_M]·c for the crossover c the hybrid's witness LB is ≤ the plugin-family witness at every grid n ≥ 0.5·E[T_M] (i.e. exact component never hurts once fill-in is allowed).
- KILL: ρ < 1.2 in ≥ 4 of 6 cells at ε = 1%, or ρ_cert ≤ 1 in ≥ 4 of 6 cells at both ε = 1% and 0.5%.
- FRAGILE: anything in between (e.g. holds only for some families / only at ε ≤ 0.5% / only certified in some cells), or holds for pure Wald only because of the abstention bookkeeping.
- INCONCLUSIVE: if Hoeffding radius at the run R exceeds 0.25% so that ε=0.5% cannot be resolved, or if > 2 cells hit the 65536 grid ceiling for every approximate method.
Secondary (reported, not part of verdict): ratio vs CFTP+Mendo; per-prefix median ratio; M=1 panel; jackknife fill-in hybrid; crossover budget n* where pure Wald TV = plugin TV (in units of E[T_M]).

## Known caveats fixed in advance
- Approximate-arm TV is a projection lower bound ⇒ their n_ε is a lower bound ⇒ ρ is conservative against Wald.
- Hybrid LB is a projection LB too; its true n_ε lies in the reported bracket.
- Panel means are dominated by the heaviest prefixes; per-prefix ratios are reported to show this.
- Only α=2.75; no claim for other α.

## Amendment 1 (10:04 EST, after stage A T-samples only; no approximate/hybrid outcome seen)
- Stage A E[T] reproduces the earlier budget_eps numbers (e.g. Qwen M32 392.5, Mistral M128 1911.5).
- Grid extended downward to j = −8 (n = 8, 11, 16, …) so the M=1 side panel is bracketed (Gemini's M=1 table already had TV≈1% at n=64). Primary (M=32/128) criteria unchanged.
