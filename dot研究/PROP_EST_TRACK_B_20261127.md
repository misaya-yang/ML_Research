# Track B — Decoupled proportion / Z_B estimation (MBAR ladder, BAR, prefix decomposition)
Written 2026-11-27, about 02:10 EST. All scripts and outputs are in `/workspace/icml_audit/prop_est_B/`. M4 was used read-only. I copied a ~1 MB snapshot of `kl-mis-doob-20261127/{results/test2_hard,p9_hard,p8_hard, data/pool_feats.npz, configs, *.py}` to the box through a temp tar in `~`, then deleted the tar. No GPU jobs, no git commands, nothing in `local_runs` or `cv_reasearch` was touched.

## 0. Bottom line
1. **The failure is in weighing B, not finding it, and one number explains it.** In TEST2 `gh_late_B8`, B samples' log-weights spread with a within-run sd of **σ_B ≈ 2.50 nats**. If the weights are lognormal with σ = 2.5 and there are about 5 B hits, the *median* Ẑ_B/Z_B comes out at **0.214**. The observed median over the 28 B-hit units is **0.226**. That shortfall is what produces the "13/28 units hit B but π̂_B < π_B/2" result. The total normalizer is roughly fine (mean log error −0.73). The B numerator is off by −2.28 ± 2.88 nats.
2. **Guidance does not reduce the information cost of weighing B.** In a synthetic benchmark calibrated to TEST2 (path KL 5.4, σ_B 2.54, median Ẑ_B/Z_B 0.13–0.17, under-half rate 0.42–0.58), every proposal has forward **KL(p_B‖q) ≈ log(1/p_B)**: 5.5–8.1 nats against 5.78 for plain IID. By Chatterjee–Diaconis, N ≳ e^{KL} ≈ 250–3,000 trajectories, against our 96. Guidance raises q(B) by 3–25×, but the within-B dispersion factor (1+CV²_B = 17–700×) cancels it. Per sample, Var(Ẑ_B) is no better than IID (relvar 417–3,266 vs 323).
3. **B1 (MBAR ladder):** not a new estimator. Because all proposal path measures are normalized (Z_m = 1), MBAR reduces exactly to the balance-heuristic MIS that `ghmix2` already computes (`lw_mis`). It has already been tried on real data: p4 `gh_mis2/3`, p5 `gh_mis_warm`, p8 `def_mis`, p9 `mt_doob_mis` (TV 0.217 vs 0.198 for `gh_late_B8`). Synthetic: K=4 is worse than single-scale in **16/16** configs (mean ΔTV +0.036); K=6 is worse in 15/16. The claimed K²·e^{KL/K²} variance needs exact samples from intermediate tilted targets, which costs extra NFE (MCMC/SMC moves). It does not hold for a set of guided proposals.
4. **B2 (BAR):** not applicable. There are no samples from π_B ∝ p·1_B, and BAR between p and q_B only estimates Z_q/Z_p = 1. The usable version reduces to defensive MIS, which was worse in synthetic (16/16 configs) and the same as before on real data (p8 `def_mis`). The overlap threshold is in §5.
5. **B3 (prefix decomposition):** valid and unbiased. `gh_late_B8` already *is* this estimator with M=1 suffix per prefix. NFE-matched M=2 or M=4 helps a little: ΔTV −0.009 / −0.013, winning 12/16 and 14/16 configs. A prefix-anchored control variate (WMCV) is unbiased, but its correction term has the same lognormal median shortfall, so the median error just flips from under to over (Ẑ_B/Z_B ≈ 3.7). The deployable twist is unreliable (ΔTV ranges from −0.22 to +0.18).
6. **Only zero-NFE drop-in that helps on real data: PSIS** (Pareto-smoothed IS; known method, not ours). Real gains are small: TEST2 `gh_late_B8` ΔTV −0.023 [−0.056, +0.004]; `gh_k1` −0.041 [−0.089, −0.006]; p9 −0.008; p8 `gh_cal` −0.054 [−0.228, +0.060]. Synthetic gains are large (−0.11 mean, 16/16), but PSIS does not fix Ẑ_B: the median ratio stays at 0.2–0.3. It mainly shrinks the giant A-class weights. A lognormal tail correction makes things **worse** on real data (+0.086 [+0.013, +0.162]).
7. **What would actually solve it:** get σ_B down to ≤ 1–1.5 nats, which means making the B-conditional path law of the proposal match the Doob transform p(·|B). Planning rule (lognormal, median Ẑ_B/Z_B ≥ ~0.8): σ_B = 1 needs about 5 B hits; 1.5 needs about 20; 2 needs about 100; 2.5 needs about 1,000. No estimator at fixed N=96 and zero NFE reaches this. It has to come from the proposal (drift), and that likely costs NFE. See §8 for the decisive cheap diagnostic.

## 1. Code verification (`kl-mis-doob-20261127/ghmix2.py`, config `test2_hard_frozen.json`)
- `gh_late_B8` = `{'t':'gh','kappa':1.0,'jmin':10,'B':8,'beta_const':1.4}`, N=96. The window runs j=10..23, with exact prior steps before j=10.
- Drift: `d = gamma·s²·beta_const·st/(sp·h)·u`, clipped per particle to `‖d‖ ≤ cc·s` with `cc = sqrt(2B/(24−jmin))`. The per-step KL cap is 8/14 = 0.571 nats. The observed mean per-step KL is 0.231 and the median path KL is 5.24, so **the clip is active for some particles and steps**.
- **Scale family:** before clipping, the drift is exactly linear in `beta_const` (or `gamma`). After clipping, d_m = clip(c_m·raw) is nonlinear but deterministic in x_t. So log dq_m/dp along the realized path is computable for every m. `ghmix2` already does this online: `Lam[:,m]` is accumulated for every component on every particle. It costs **0 extra UNet calls**, and 0 extra reward calls when the components share `kappa`, because the GH node cache is keyed by kappa. Two caveats: (i) it cannot be done offline from saved JSONs, which store only own-component Lam and per-step *mean* KL, not raw drift norms; (ii) where the clip binds, larger ladder scales collapse onto the same clipped drift and add nothing.
- Weights: `lw = log G − Lam_own`. The target is the tilted π ∝ p·G with G = sigmoid(max(v_A, v_B)). Truth comes from 14,592 IID pool samples.

## 2. Real-data diagnosis (TEST2 `gh_late_B8`, 32 units; `diag_test2.py` → `diag_test2_hard.json`)
| quantity | value |
|---|---|
| mean truth π | A 0.726, B 0.193, both 0.005, bg 0.076 (prior masses 0.98% / 0.28% / 0.01% / 98.7%) |
| log(Ẑ_B/Z_B), units with a B hit (n=28) | mean **−2.28**, sd 2.88 |
| log(Ẑ_tot/Z_tot) | mean −0.73, sd 1.39 (corr with B error 0.26) |
| class of the top weight | A 23, B 7, bg 2 |
| B hit but π̂_B < π_B/2 | 13/28 |
| within-unit sd of log w on B samples | **2.50 nats** |
| mean(−log w_B) − log(1/p_B) | +1.0 nats (median +1.24): B samples pay *more* nats than the rare-event cost |
| lognormal law: median of mean/true at σ=2.5, n=5 | 0.214, against observed median Ẑ_B/Z_B = 0.226 |

So the "giant weights" are not mainly in the normalizer. The B numerator is a 5-sample mean of a lognormal with σ ≈ 2.5, and its expectation sits in a right tail we never sample.

## 3. Theory: why decoupling fails at the estimator level
For the unbiased Ẑ_B = (1/N)Σ w_i 1_B(x_i) from proposal q:

  N·relVar = E_q[w²1_B]/Z_B² − 1 = (1/q(B))·(1 + CV²(w | B)) − 1.

By Cauchy–Schwarz, the first factor is the floor (reached only if w is constant on B, i.e. q(·|B) = p(·|B)). The second factor is the dispersion penalty. Under a Gaussian-shift (Girsanov) proposal, log w restricted to B is approximately Gaussian (a CLT over the 14 window steps), so 1+CV² ≈ e^{σ_B²}. Measured in the synthetic benchmark (`theory.py` → `theory.json`, 200k paths per row, p_B = 0.31%, log 1/p_B = 5.78):

| proposal | path KL | q(B) | hit factor 1/q_B | dispersion 1+CV²_B | N·relVar | fwd KL(p_B‖q) | N_CD = e^{KL} |
|---|---|---|---|---|---|---|---|
| IID (γ=0, analytic) | 0 | 0.0031 | 323 | 1 | 323 | 5.78 | 324 |
| γ=0.2 | 1.3 | 0.010 | 102 | 5.5 | 417 | 5.74 | 311 |
| γ=0.4 | 3.2 | 0.024 | 42 | 85 | 3,266 | 6.21 | 500 |
| γ=0.8 (≈ TEST2 regime) | 5.4 | 0.078 | 13 | 115 | 1,049 | 6.28 | 535 |
| γ=1.5 | 7.1 | 0.166 | 6 | 472 | 2,661 | 5.78 | 323 |
| γ=1.3, B=12 | 8.9 | 0.155 | 6.5 | 696 | 2,209 | 8.06 | 3,166 |
| γ=2.5, B=12 | 10.6 | 0.207 | 4.8 | 560 | 1,350 | 8.06 | 3,157 |
| ladder K4 → 0.8 | 2.4 | 0.032 | 31 | 18 | 476 | 5.56 | 259 |
| defensive 24/72 | 4.0 | 0.058 | 17 | 34 | 477 | 5.52 | 250 |
| ladder K4 → 1.3, B=12 | 4.9 | 0.070 | 14 | 53 | 735 | 6.12 | 453 |

How to read it: guidance raises q(B), but the within-B dispersion grows faster. The forward KL, which is the information needed to *weigh* B, never drops below log(1/p_B) by more than about 0.3 nats. A mixture of K proposals can lower KL(p_B‖mix) by at most ≈ log K relative to its best member, because mix ≤ max_m q_m. Reaching N=96 needs fwd KL ≲ 4.6 nats, and no zero-NFE proposal here gets there.

Prefix information (`prefix_info.py`): I_j = KL(p_B(x_j)‖p(x_j)) is ≈ 0 up to j=14, then 0.22 / 0.67 / 1.48 / 3.36 nats at j = 16 / 18 / 20 / 22. In the synthetic model, **B is decided in the last ~6 steps**, so the j0=10 exact-prefix design is not the bottleneck. The bottleneck is mismatch between the late drift and the Doob drift. The real CIFAR I_j profile is unknown; §8 E2 measures it.

## 4. Mechanism B1 — multi-scale guidance ladder + MBAR
(a) **Estimator / guarantee.** States are path measures q_{γ_m} with known Z_m = 1, plus the target p·G·1_c, which has no samples. MBAR's estimate for an unsampled state with fixed Z_m is Ẑ_c = Σ_i f_c(x_i)/Σ_m n_m q_m(x_i)/p(x_i), which is exactly balance-heuristic MIS (`ghmix2` `lw_mis`). It is unbiased; the SN proportions are consistent. Letting MBAR also re-estimate the proposal Z_m gives Tan's (2004) likelihood estimator, i.e. control variates H_m = q_m/mix − 1. That is implemented as `ladder_K*_tan`: ΔTV vs plain MIS ≤ 0.002 in every config, so no gain.
(b) **Variance at N=96, KL 3–10 (synthetic, 400 reps/config, 4 p_B values × 4 KL levels, `exp.py` → `synth_results.json`, `grid.log`):** TV for single / K2 / K4 / K6 is 0.18–0.31 / 0.20–0.37 / 0.22–0.34 / 0.21–0.32. K4 is worse than single in 16/16 configs (mean +0.036); K6 is worse in 15/16 (+0.028). The median Ẑ_B/Z_B for K4 is no better than single except at the largest p_B (2.2%). The theoretical relVar is in the table above (K4: 476/N, i.e. relative sd ≈ 2.2 at N=96). The promised K²e^{KL/K²}/N reduction **does not apply**. That bound holds for stepping-stone / annealed IS, where each intermediate *tilted target* p·G^{β_k} is sampled exactly (MCMC/SMC moves cost extra NFE). Samples from a guided proposal q_γ are not samples from any tilted target, so nothing telescopes.
(c) **NFE:** 0 extra UNet; 0 extra reward calls with shared kappa. The budget is exactly matched (24×4 or 16×6 trajectories).
(d) **Failure modes:** (i) the γ=0 component almost never hits B (24 × 0.28% ≈ 0.07 hits), so B hits fall roughly in proportion to the share of the budget moved to low γ (synthetic hits: 7.3 single → 4.8 K4 → 4.7 K6 at KL5). (ii) Bounded weights (w ≤ K·G) remove giant weights but leave the B-conditional dispersion (σ_B still 2.7–3.5). (iii) Under the clip, upper scales collapse. (iv) The real-data precedent is negative: p9 `mt_doob_mis` 0.217 vs 0.198; p4 `gh_mis3` 0.102 vs `gh_k1` 0.090; p8 `def_mis` 0.199 vs `gh_k1` 0.212 (CI includes 0).

## 5. Mechanism B2 — optimal bridge sampling (Meng–Wong / BAR)
(a) The identity r = Z_1/Z_2 = E_2[q̃_1 α]/E_1[q̃_2 α] needs samples from *both* unnormalized densities. With states {p, q_B}, the ratio is Z_q/Z_p = 1, which is known and uninformative. With states {q_B, π̃_B = p·1_B}, there are no samples from π_B. The written fixed-point formula therefore reduces, with the target unsampled, to the mixture estimator Ẑ = (1/N)Σ π̃(x)/(s_1 q + s_2 p) over the pooled p- and q-samples, i.e. defensive MIS. It is unbiased.
(b) In synthetic, defensive 24/72 has TV 0.197–0.346, worse than single in 16/16 configs (mean +0.032). Its relVar is 477/N and its fwd KL 5.52. **Overlap threshold:** reliability needs roughly KL(p_B‖mix) ≲ log N − 1 (CD), equivalently σ_B ≲ 1.5 nats with ≥ ~20 B hits. Lognormal median-shortfall table for n B hits (median of mean/true):
  σ=1.0: 0.87/0.96/0.99 at n=5/20/100; σ=1.5: 0.67/0.84/0.96; σ=2.0: 0.41/0.67/0.84; σ=2.5: 0.21/0.44/0.69 (0.88 at n=1,000); σ=3.0: 0.09/0.24/0.46 (0.74 at n=1,000).
  TEST2 sits at σ ≈ 2.5 with n ≈ 5, deep in the failure zone. Without intermediate *targets*, BAR fails in exactly the way MIS fails.
(c) 0 NFE if the p-samples come from inside the budget, which costs hits as in B1(d)(i).
(d) It cannot estimate Z_B at all without samples from π_B or a sampled bridge state.

## 6. Mechanism B3 — prefix-conditional decomposition
(a) Z_c = E_{x_{j0}∼p}[Z_c(x_{j0})] holds exactly because `gh_late_B8` uses the prior for j<10, so the unguided prefixes are exact draws. With P prefixes × M suffixes, Ẑ = (1/P)Σ_p (1/M)Σ_m w_pm f_c is unbiased. The current method is the case P=96, M=1.
(b) NFE-matched (P·10 + P·M·15 ≤ 2400) in synthetic: P60/M2 ΔTV −0.009 (12/16 wins); P34/M4 −0.013 (14/16 wins). The median Ẑ_B/Z_B moves 0.17 → 0.19 at KL5. The variance floor is Var_p(Z_B(x_{j0}))/P + E[Var_suffix]/(PM), and the suffix term still carries the σ_B dispersion.
   **Prefix-anchored control variate (new, zero NFE):** for any twist h_j and any j*, C = mean(W_J h_{j*}(x_{j*})) − mean(W_{j*} h_{j*}(x_{j*})) has mean zero, because E_q[W_J | F_{j*}] = W_{j*}. At j*=j0, W_{j0} = 1, so Ẑ = mean_prefix h(x_{j0}) + mean(W_J(f − h)) is unbiased for any h. Synthetic results: near-oracle h with β=1 gives ΔTV −0.075 (12/16 wins; strong at KL ≥ 8, worse at KL3), but the median Ẑ_B/Z_B is ≈ **3.7**. The correction term mean(W_J h) has the same lognormal median shortfall, so the error flips sign rather than shrinking, and proportions only look good because all classes inflate together. Regressing β (OLS) gives no gain. The deployable twist (GH-like smoothing of x̂0) gives ΔTV −0.22 to +0.18 (7/16 wins), which is not reliable.
   **Time ladder (twisted SMC, resampling only for j ≥ j_r; `tsmc_late.py`):** TV 0.18–0.24 vs 0.23–0.27 without resampling, but unique B founders collapse from 7–22 to **1.4–4.4**, and relRMSE(π_B) stays at ≈ 1.0 (0.55 at p_B = 1%). This matches the real p8 TSMC failure (`annealed_tsmc` 0.416, `gh_tsmc_k1` 0.308).
(c) 0 extra NFE (budget-matched P×M); the twist needs only reward/feature calls at GH nodes.
(d) Failure modes: if B is fixed early (I_{j0} large), late-window methods have an unbeatable floor KL(p_B‖q) ≥ I_{j0}. Splitting prefixes (P<96) loses between-prefix coverage. Any CV that multiplies by W_J inherits the shortfall. A miscalibrated twist makes the anchor dominate.

## 7. Zero-NFE post-hoc estimators on REAL stored runs (`real_posthoc.py` → `real_posthoc.json`; paired bootstrap 95%)
| run / arm | SNIS TV | PSIS ΔTV | truncated-IS ΔTV | lognormal-pooled ΔTV |
|---|---|---|---|---|
| TEST2 `gh_late_B8` (32) | 0.277 | −0.023 [−0.056, +0.004] | −0.001 | +0.086 [+0.013, +0.162] |
| TEST2 `gh_k1` (32) | 0.303 | −0.041 [−0.089, −0.006] | −0.010 | +0.056 |
| p9 `gh_late_B8` (24) | 0.198 | −0.008 [−0.023, +0.007] | 0.000 | +0.070 |
| p9 `mt_doob_mis` (24) | 0.217 | +0.002 | 0.000 | +0.059 |
| p8 `gh_cal` (12) | 0.337 | −0.054 [−0.228, +0.060] | +0.001 | +0.229 |
| p8 `gh_k1` / `def_mis` (12) | 0.212 / 0.199 | −0.010 / 0.000 | ~0 | +0.06 / +0.07 |
PSIS is a modest, known, safe default for single-proposal arms (it does nothing for bounded MIS weights). It does not restore Ẑ_B. "B<π/2 | hit" improves only from 13/28 to 11/28.

## 8. Recommended next steps (cheap and decisive; I did not run them because there were no GPU jobs)
- **E1 (zero UNet; add logging to the next run that already happens):** log per-particle per-step Lam increments, raw drift norms, σ_B, and the PSIS k̂. Gate: report π_B only when σ_B ≤ 1.5 and n_B ≥ 20 (or k̂ < 0.7). Otherwise label it "B found, proportion not identifiable at this N". This turns silent under-estimation into a calibrated abstention, which is defensible in a paper.
- **E2 (reverse Girsanov on IID paths, the decisive test):** regenerate the IID truth chains (≈14.6k × 25 NFE ≈ 23 min at the observed M4 rate) while evaluating the `gh_late_B8` drift and Lam_q *along prior paths*. GH reward calls only, and the path is unchanged. This measures the real **KL(p_B‖q) = log(1/p_B) − E_{p_B}[Lam_q]** and, with nested continuations on ~200 B-paths, the real I_j profile. Kill criterion: if fwd KL ≥ log(1/p_B) − 1 for every budget B ∈ {4, 8, 12}, no zero-NFE late-guidance estimator can weigh B at N=96. Stop tuning estimators and pivot (claim discovery + calibrated abstention, or pay NFE for Doob-drift lookahead in the steps where I_j rises).
- **E3 (only if E2 shows headroom):** use E1's per-step increments to move the KL budget away from steps that add Lam variance on B paths without adding hits. The target is σ_B ≤ 1.5.

## 9. Caveats
- The synthetic model is 2-D (DDPM 25-step trailing DDIM η=1 with the CIFAR β schedule, exact GMM Tweedie denoiser, gh-style late-window clipped drift). It is calibrated to TEST2's path KL (3–10), σ_B (1.8–4.0) and B hit counts, and it reproduces the real median shortfall and under-half rates. Real CIFAR could differ in I_j (when B is decided) and in drift quality. In 3,072-dim pixel space, marginal-particle-filter / N² Rao-Blackwellization would give nothing, because cross-kernel terms vanish.
- The real-data PSIS results are post hoc on 12–32 units per arm, with several arms examined. Treat them as exploratory.
- "both" has essentially zero mass in the synthetic model, so TV there covers 3 classes.

## Files
`synth.py` (simulator), `exp.py` + `grid.log` + `synth_results.json` (16-config grid), `theory.py`/`theory.json` (variance decomposition, forward KL), `prefix_info.py`/`.json` (I_j), `tsmc_late.py`/`.json`, `estim.py` (SNIS/PSIS/trunc/lognormal), `diag_test2.py`/`diag_test2_hard.json`, `real_posthoc.py`/`.json`, `snap/` (read-only copy of the M4 inputs).
