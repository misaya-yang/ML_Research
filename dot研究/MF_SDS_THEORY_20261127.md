# MF-SDS / Stratified-MLMC — Theory Track report (2026-11-27, CPU-only)

Files: `mf_sds_theory/phase_diagram.py` (analytic optimum + Monte Carlo of the real ratio estimator), `summarize.py`,
`summary_tables.md` (all tables, 3 variants), `phase_diagram.png`, `fine_strata_bound.py/.txt`, `analytic_*.json`, `mc_*.json`.

## 0. Bottom line
1. **Stratification by a cheap coupled preview beats MFMC/linear control variates by a lot for rare tilted modes, and MFMC is basically useless here.** At 2400 NFE, K=3 preview, latent ρ=0.9 (AUC 0.989): SP/HY give N_eff ≈ 313–336 (**3.3–3.5× IID**). MFMC gives 96–98 (1.0×). In Monte Carlo the MFMC *ratio* estimator is also unstable (signed control-variate denominators; N_eff as low as 0–35 at ρ≥0.95).
2. **"Stratified-MLMC" (within-stratum regression) beats SP on paper, but in practice it adds ≤2%.** Almost all the gain comes from Neyman concentration of full rollouts on the top preview strata. The control-variate part adds almost nothing. Naming the method "MLMC" overstates it: **it is two-phase (double) sampling for stratification with Neyman allocation.**
3. **The exact gain formula exposes what the preview has to deliver:**
   G = S² / (√(γ·V_m) + Σ_h W_h σ_h)² = 1 / (√(γ η²) + √(κ(1−η²)))².
   Here η² = correlation ratio (between-stratum share of variance) and κ = (Σ W_hσ_h)²/(Σ W_hσ_h²) ≤ 1 = Neyman heterogeneity.
   For ρ=0.9: η² = 0.30 but κ = 0.135. **The gain is driven by κ (the variance is concentrated in a few strata), not by explained variance.** That is why a Pearson correlation of 0.48 (MFMC: ~1.0×) still gives 3–4× with strata.
4. **Hard caps:** G ≤ 1/γ (preview-limited, 8.3× at K=3) and G ≤ 1/(κ(1−η²)). The fine-strata upper bound (any preview-based design) at K=3 is **2.1× (ρ=.7), 3.3× (.85), 4.0× (.9), 5.0× (.95), 5.9× (.99)**.
5. **Under-half failure stays non-trivial even at a 3× win.** IID: P(π̂ < π/2) = 0.39. HY at ρ=0.9, K=3: ≈0.10–0.13. **P(under-half) ≤ 10% needs AUC ≳ 0.99–0.996 at K=3, or K=1 with AUC ≳ 0.98.** The remaining failures come from ratio bias with only ~4–6 full-rollout B hits.
6. **Kill-Gate 1 thresholds** (K=3, separate preview cost), measured on real CIFAR-10 / Butterflies previews (AUC of preview score for B, or recall of B in the top-2% preview stratum):
   - break-even: AUC ≥ 0.85 (recall@2% ≥ 0.21)
   - **2×: AUC ≥ 0.97 (recall@2% ≥ 0.55)**
   - **3×: AUC ≥ 0.989 (recall@2% ≥ 0.75)**
   - With K=5 the 3× gate moves to AUC ≥ 0.996, and with K≥10 a 2× win is impossible.
   - Today's coarse preview "correlation 0.2–0.3", read as Pearson ρ_g, maps to latent ρ≈0.7 / AUC≈0.94, i.e. **1.6–2.1×**, which matches Track C's 1.4–2.4×. **Fine texture (no signal) gets ≈1× or below.**

## 1. Setup
- Target π(B) = Z_B/Z, with Z_B = E_p[f 1_B], Z = E_p[f], f = e^{βr}. All samples come from the **prior sampler p**, so the method needs no Girsanov or path weights.
- Coupled noise: preview score s(z) and full outcome Y(z) are computed from the same noise z.
- Budget in full-rollout units: n₀ = B/c₁ = 96, preview cost γ = c₀/c₁, and γM + c_f N = n₀.
  - Separate cheap model: c_f = 1.
  - Prefix preview (Tweedie x̂₀ at step K of the same trajectory): c_f = 1−γ.
- Delta method: π̂ − π ≈ (1/Z)·mean of g, where g = f(1_B − π)/Z. Every variance below applies to g with S² = Var(g). It covers both A and B modes through the denominator.
- Simulation model:
  - u ~ N(0,1) is the full latent.
  - B = {u > q.99} (p = 0.01), A = {u < q.10} (p = 0.10).
  - f = 100 on B, 5 on A, 1 elsewhere, times an unpredictable within-mode reward noise e^{0.5ξ − 0.125}.
  - This gives π(B) = 0.418 and π(A) = 0.209.
  - Preview s = ρu + √(1−ρ²)ε.
  - We report ρ as the latent correlation, plus the KG-measurable AUC, recall@2% and Pearson ρ_g.

## 2. Exact estimators and variances

### 2.1 Pure Stratified Preview (SP), i.e. two-phase sampling for stratification
1. Draw M previews.
2. Form strata by **fixed preview-quantile cut points**, so the counts M_h = W_h·M are deterministic.
3. Inside stratum h, pick N_h units uniformly **without replacement** and finish them with full rollouts on their own (coupled) noise.

Estimator: Ẑ_• = Σ_h W_h Ȳ_{•,h}, and π̂ = Ẑ_B/Ẑ.

**Theorem 1 (exact unbiasedness, finite M, N).** Suppose the cut points and the allocation (N_h) are functions of the preview pool only, and N_h ≥ 1 whenever M_h ≥ 1. Then E[Ẑ_• | pool] = (1/M) Σ_{i∈pool} E[Y_•(z_i) | s_i], so E Ẑ_• = Z_•, exactly.

*Proof.* Inside stratum h, each pool unit has inclusion probability N_h/M_h. This is a Horvitz–Thompson estimator conditional on the pool. Rank-based strata are exchangeable within a block once you condition on membership, so the pool-dependence of the cut points does not matter. ∎

The ratio π̂ is consistent with O(1/N) bias. **π̂ always lies in [0,1]**: it is a nonnegative combination, so it cannot blow up the way the MFMC ratio does.

**Variance (exact for the conditional HT design, W_h fixed by quantiles):**

Var(Ẑ) = [S² − Σ_h W_h σ_h²]/M + Σ_h W_h² σ_h²/N_h = V_between/M + Σ_h W_h² σ_h²/N_h.

**Neyman allocation:** N_h* = N·W_hσ_h / Σ_k W_kσ_k, subject to the cap N_h ≤ M_h (water-filling). This gives Var = V_b/M + (Σ W_hσ_h)²/N.

**Optimal preview fraction:** minimise V_b/M + V_w/N subject to γM + c_f N = n₀. Then
- M ∝ √(V_b/γ), N ∝ √(V_w/c_f)
- α* = Mγ/n₀ = √(γV_b) / (√(γV_b) + √(c_f V_w))
- Var* = (√(γV_b) + √(c_f V_w))²/n₀

As a gain over IID: G_SP = 1/(√(γη²) + √(c_f κ(1−η²)))², with η² = V_b/S² and κ = V_w/Σ W_hσ_h².

**Bounded weights:** each full rollout carries weight W_h/N_h. Relative to IID's 1/N, this is N·W_h/N_h ≤ 1/(N_h/(N W_h)). In the MC runs the realised maximum was **2.2–5.8× the IID weight**. It is bounded by design and never data-dependent. You can enforce a floor N_h ≥ ν_min·W_h·N to cap it at 1/ν_min.

### 2.2 MFMC (Peherstorfer–Willcox–Gunzburger 2016), two fidelities
Estimator: Ẑ = Ȳ_N − η(X̄_N − X̄_M), with N ⊂ M coupled samples and r = M/N.

- Var = σ_Y²/N·[1 − (1 − 1/r)ρ²] at the optimal η = ρσ_Y/σ_X.
- With costs w₁ (full) and w₂ = γ: Var* = σ²/n₀·(√(w₁(1−ρ²)) + √(w₂ρ²))², at r* = √(w₁ρ²/(w₂(1−ρ²))).
- **Exact break-even** (separate cheap model, w₁ = 1): √(1−ρ²) + ρ√γ < 1 ⇔ **ρ > ρ_min(γ) = 2√γ/(1+γ)**.
  - ρ_min = 0.38 (K=1), 0.62 (K=3), 0.75 (K=5), 0.86 (K=8).
- 3× win ⇔ √(1−ρ²) + ρ√γ ≤ 0.577. At K=3 that needs ρ ≥ 0.96. The gain can never exceed 1/γ.
- **The problem for rare tilted modes:** the relevant ρ is the Pearson correlation of g_cheap and g_full. For an event with p = 0.01, the phi coefficient is very small even when the preview ranks units almost perfectly:
  - ρ_g = 0.48 at AUC 0.989
  - ρ_g = 0.75 at AUC 0.999

  So MFMC stays below its break-even line almost everywhere (the table shows 96 = "fall back to IID").
- In the Monte Carlo the MFMC ratio estimator was also **unstable**: both numerator and denominator are signed, giving N_eff of 0–50 at ρ ≥ 0.95, P(under-half) 0.19–0.41, and one cell with bias +1.75.

### 2.3 Stratified-MLMC (HY): two-phase strata + within-stratum regression on s + Neyman on residuals
Estimator: Ẑ = Σ_h W_h [Ȳ_h − η_h(s̄_h^{sub} − s̄_h^{pool})]. Its conditional mean equals the pool mean of Y (Theorem 1 carries over when η_h is fixed in advance).

Var = [S² − Σ W_h σ²_{e,h}]/M + Σ W_h² σ²_{e,h}/N_h, where σ²_{e,h} = σ_h²(1−ρ_h²).

**Theorem 2 (dominance, known coefficients).** Consider the class C of estimators "two-phase, predictor m(s) from a class 𝓜, allocation N_h".
- MFMC is the member with m linear in X = g_c(s), H = 1 and proportional allocation.
- SP is the member with m = stratum means.
- HY is the member with m piecewise-linear in s plus Neyman allocation.

Write φ(R², κ) = √(γR²) + √(c_f κ(1−R²)). It is increasing in κ, and decreasing in R² whenever R²/(1−R²) > γ/(c_f κ). Therefore:
- **HY ≤ SP always** (ρ_h = 0 is a special case).
- **SP < MFMC strictly** whenever η² ≥ ρ_g², or whenever κ < 1 with η² close to ρ_g².

For rare events both conditions hold by a wide margin: η² ≥ ρ_g², because the correlation ratio of a monotone transformation dominates the Pearson ρ², and κ ≪ 1 because the variance sits in the top preview stratum. This is the formal version of **"linear ρ underestimates the gain from focusing full rollouts on the top stratum"**.

**In practice HY − SP ≈ 0–2%.** Within a stratum, Y is almost a Bernoulli of whether the unit falls in B, and the residual s-slope explains very little. *Don't sell the CV part as the contribution.*

The fine-strata upper bound (`fine_strata_bound.txt`) is only ~15–25% above the 4-stratum design, so the design is close to the preview's ceiling.

## 3. The adaptive-allocation trap
**Counterexample (exact).** Take Y ~ Bern(p). Draw one sample; if it is 0, draw a second one; report the mean of all draws.
E = p·1 + (1−p)·p/2 = p(3−p)/2, so the **bias is p(1−p)/2 ≠ 0**.

In general, sizing N_h from the Y values that are then averaged makes the sample size an optional-stopping time, which biases Ȳ_h. "Allocate more full rollouts to strata where B has appeared" is exactly this trap.

**Clean guarantees (pick one):**
- **(a) Preview-only allocation (zero pilot):** σ_h is estimated from preview statistics only (e.g. the preview-predicted B rate per stratum). This is exactly unbiased by Theorem 1. Recommended default.
- **(b) Fixed geometric design:**
  - strata top 1% / 2–4% / … / bottom 20%
  - allocation fractions fixed before any rollout
  - **register them in the protocol**

  Exactly unbiased. Our MC used oracle-but-fixed allocations, and that is what this option corresponds to.
- **(c) Two-stage sample splitting:**
  - Stage 1: n_p pilot full rollouts per stratum, used only to estimate σ̂_h.
  - Stage 2: fresh rollouts N_h(σ̂) from the *remaining* pool units of stratum h.
  - Estimator: Ȳ_h = λ_h Ȳ_h^{pilot} + (1−λ_h) Ȳ_h^{fresh}, with λ_h **fixed in advance** (e.g. n_p/(n_p + E N_h)).

  Conditional on stage 1, the fresh mean is unbiased for the stratum pool mean, so E Ȳ_h = μ_h exactly. Do NOT use the pooled mean with a data-dependent N_h.
- Always enforce N_h ≥ 1 (or merge empty strata before any rollout) and a weight floor N_h ≥ ν_min·W_h·N. Together these give the bounded-weight guarantee.
- η_h (HY) and the MFMC η must also be fixed or cross-fitted. Plug-in η makes these estimators only consistent.

## 4. Phase diagram (B = 2400 NFE, p(B) = 0.01, p(A) = 0.10, π(B) = 0.418)
IID-equivalent N (96 = IID). Analytic optimum; Monte Carlo agrees within ±10–15%. Full grid in `summary_tables.md`, picture in `phase_diagram.png`.

| latent ρ | AUC | recall@2% | ρ_g | K=1 SP / MFMC / HY | K=3 | K=5 | K=8 |
|---|---|---|---|---|---|---|---|
| 0.5 | 0.850 | 0.21 | 0.11 | 135 / 96 / 136 | 116 / 96 / 116 | 103 / 96 / 103 | 89 / 96 / 89 |
| 0.7 | 0.940 | 0.40 | 0.24 | 210 / 96 / 211 | 165 / 96 / 166 | 138 / 96 / 139 | 113 / 96 / 113 |
| 0.8 | 0.970 | 0.55 | 0.33 | 292 / 96 / 293 | 215 / 96 / 216 | 173 / 96 / 174 | 135 / 96 / 136 |
| 0.85 | 0.981 | 0.63 | 0.40 | 365 / 97 / 369 | 258 / 96 / 260 | 202 / 96 / 203 | 154 / 96 / 155 |
| 0.9 | 0.989 | 0.75 | 0.48 | 486 / 101 / 492 | 313 / 96 / 316 | 236 / 96 / 238 | 175 / 96 / 177 |
| 0.95 | 0.996 | 0.88 | 0.59 | 684 / 112 / 697 | 396 / 96 / 401 | 286 / 96 / 289 | 204 / 96 / 206 |
| 0.99 | 0.999 | 0.99 | 0.75 | 992 / 145 / 1009 | 497 / 113 / 503 | 337 / 96 / 340 | 229 / 96 / 231 |

**Contours (HY ≈ SP), separate cost:**

| K | break-even | 2× | 3× |
|---|---|---|---|
| 1 | AUC 0.73 | 0.94 | 0.97 |
| 2 | 0.73 | 0.97 | 0.98 |
| 3 | 0.85 | 0.97 | 0.989 |
| 4 | 0.85 | 0.97 | 0.993 |
| 5 | 0.85 | 0.98 | 0.996 |
| 6 | 0.90 | 0.989 | 0.999 |
| 8 | 0.90 | 0.993 | never |
| 10 | 0.94 | never | never |
| 12 | 0.97 | never | never |

- MFMC never reaches 3×, and reaches 1.1× only at AUC ≥ 0.99–0.999 with K ≤ 3.
- Prefix-preview costing (c_f = 1−γ) moves break-even to AUC 0.73 for all K. The 2× and 3× contours barely move.
- Removing the within-mode reward noise (sr = 0) changes the contours very little.

**Under-half failure P(π̂ < π/2), Monte Carlo (2000 reps, separate cost):**
- IID: 0.39
- At K=3:
  - ρ=.7: 0.23
  - ρ=.85: 0.16–0.18
  - ρ=.9: 0.12–0.13
  - ρ=.95: 0.08–0.10
  - ρ=.99: 0.07–0.10
- At K=1: 0.05–0.06 at ρ = 0.9, and 0.01–0.02 at ρ = 0.99.
- MFMC: 0.19–0.41 everywhere.
- Mean full-rollout B hits for HY at ρ=.9, K=3: only about 4. The estimator gets most of its information about B's *share* from the preview-stratum masses W_h, which are known exactly. Full rollouts only calibrate P(B | stratum).
- **Implication for the paper:** the method fixes the "13/32 under-half" failure mode only when the preview reaches AUC ≳ 0.99. At today's coarse AUC (≈0.94), under-half failure goes from 0.39 to about 0.23. That is real, but it is not a solve.

## 5. Kill-Gate 1 decision rule (apply to the real CIFAR-10 / Butterflies numbers)
Measure on held-out coupled pairs:
1. AUC of preview score → full-rollout B
2. recall of B in the top-2% preview stratum
3. σ_h by stratum

Plug them into G = 1/(√(γη²) + √(c_f κ(1−η²)))², using η² and κ from the measured strata rather than the latent-Gaussian model.

| Measured at K=3 | Verdict |
|---|---|
| AUC < 0.94 | **Kill MF-SDS as the headline.** Gain < 2×, under-half > 20%. |
| AUC 0.97–0.989 | Solid 2–3× result. Accept-level. |
| AUC ≥ 0.99 (recall@2% ≥ 0.8) with κ ≲ 0.15 | 3–5× and under-half ≤ 10%. Headline-level. |

Fine texture (where previews carry no signal) will fall at ≤ 1×. Report it as a limitation, not hidden.

## 6. Honest novelty and ICML 2027 odds
**Standard (do not claim):**
- Neyman allocation (Neyman 1934)
- double sampling for stratification (Neyman 1938; Rao 1973)
- MLMC (Giles 2008)
- MFMC and optimal model management (Peherstorfer, Willcox & Gunzburger, SIAM J. Sci. Comput. 2016; SIAM Review survey 2018)
- the 2-fidelity MFMC break-even ρ > 2√γ/(1+γ)
- Horvitz–Thompson unbiasedness under pool-only allocation
- sample-splitting for adaptive allocation

**Very close ML prior art (must be cited and distinguished):**
- *Prediction-Powered Inference* (Angelopoulos et al., Science 2023) and PPI++. A cheap predictor on many points plus few expensive labels: the same control-variate structure as MFMC/HY.
- *Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation* (Fisch et al., NeurIPS 2024; verified title). Stratification + per-stratum λ + allocation. **It is structurally almost identical to our HY.**
- *Active Statistical Inference* (Zrnic & Candès, ICML 2024; verified). Uncertainty-driven label allocation with valid inference: the ML analogue of the preview-Neyman SP.
- In the diffusion literature, intermediate x̂₀ previews and noise search are used for **steering/selection**, e.g. FK steering and inference-time noise search. As far as I know (not verified this turn), they are not used for unbiased prior-mass estimation.

**Possibly new:**
- (i) The Corridor-Underestimation impossibility for single-proposal Girsanov IS (Track D), paired with a constructive escape that is provably free of path weights and **dimension-free**. The variance depends only on the scalar law of (s, g), not on the KL of a path measure that grows with dimension.
- (ii) The exact rare-event gain law G = 1/(√(γη²) + √(κ(1−η²)))². It shows that κ (variance concentration), not ρ, governs multi-fidelity gains for tilted rare modes, and that MFMC/PPI-style linear control variates provably fail there. This is a clean, citable insight, but it is a corollary of standard two-phase theory.
- (iii) Coupled-noise prefix previews as the cheap fidelity, with c_f = 1−γ.
- (iv) Real diffusion evidence for "finding ≠ counting".

**Brutal odds** (my judgement):
- If KG1 passes at AUC ≥ 0.99 with 3–5× and under-half ≤ 10% on CIFAR-10 + Butterflies-128: accept ~35–45%, **Oral ~3–6%**. The estimator is textbook survey sampling, and reviewers will cite StratPPI / Active Inference. The Oral case rests entirely on the impossibility theorem plus a striking empirical "IID / Girsanov fail, this works" story.
- If KG1 lands at AUC ≈ 0.94–0.97 (2×): accept ~20–30%, Oral < 2%.
- If AUC < 0.94: kill as headline. Keep the impossibility + gain law as a diagnostic paper.

## 7. Caveats
- Latent-Gaussian preview model. Real previews can have heavier-tailed σ_h or miscalibrated top strata; plug in the measured η² and κ.
- The MC used oracle-but-fixed η and allocation. Preview-only estimated allocation will lose a few %.
- Delta-method variance for π̂: at ≤ 5 B hits the ratio bias is visible (−0.02 to −0.05) and it drives the under-half rate.
- No GPU, no M4, no Git touched.
