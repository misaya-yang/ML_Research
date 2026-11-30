# Track C — Estimating mode proportions with no importance weights in diffusion noise space (AMS / pCN / reverse bridge)
2026-11-27, finished 02:17 EST. CPU-only toy. Nothing on the M4 was touched: no git, no GPU jobs.
Code and raw results: `/workspace/icml_audit/prop_est_C/` (`test_ams_noise.py`, `exp2_scaling_decoy.py`, `exp2b_kernel_sweep.py`, `exp3_stratified_preview.py`, `exp3b_blackbox_preview.py`, `results_*.json`, `run_*.log`).

## Short answer
1. **Weight-free splitting (AMS or Subset Simulation with exactly invariant pCN or ESS moves) is mathematically sound, and it does not depend on dimension.** In our runs d=100 and d=1000 behave the same. **At N=96, though, it does not beat IID on B-proportion MSE.** With practical kernels its efficiency is 0.7–1.0× IID at every budget from 96 to 768. With an *oracle* kernel, where each killed particle is replaced by an exact independent conditional draw at 1 rollout, it reaches 3.7–4.0×. All of the missing gain is lost in the MCMC kernel: 1–4 pCN rollouts per clone do not decorrelate the clone from its parent.
2. **Bimodal trap, confirmed.** AMS on the black-box total reward R stays unbiased, but it **cannot enrich B relative to A**. Only about 1.4–1.7 unique B particles survive at the last level, and efficiency drops to 0.4–0.6× IID. Splitting enriches the level set of whatever score you split on, not the rare mode. To help B you need a B-specific continuous score S_B, i.e. the decomposable-reward case. That matches the project's earlier finding that the black-box version did not win.
3. **Starting from a found B seed (reverse bridge, umbrella, radial shell) fails.** At a feasible budget (84 rollouts) the estimate of P(B) is **15–33× too high**: chains never reach equilibrium, so each level ratio comes out ≈1. With a 35× budget (3,360 rollouts) it is unbiased when the B basins are symmetric, but **27–33% too low** when the seed's basin holds only 20% of B. The error comes from basins the seed never connects to. Neither error can be detected from the run's own data. **A seed from a guided sampler cannot weigh B. It can only tell you which score to split or stratify on.**
4. **Single-scale guided IS at KL 6–8 nats is a disaster**, as expected. Self-normalized IS has an IID-equivalent n of 1–4 (vs 96). The top B weight carries about 52–65% of all B weight, effective sample size ≈3.5, and P(A) is wrecked (RMSE 0.17–0.22 vs 0.03). A 50/50 defensive mixture is safe but still loses to IID (0.6–0.8×).
5. **What actually decouples finding B from weighing B with bounded weights: stratify a pool of cheap previews, then spend rollouts across strata on a fixed design.** The estimator is P̂(B)=Σ_h (N_h/M)·mean_h 1_B. Every weight is set by the design (≤2.8–4.2× an IID weight), so no weight can blow up. The rest of the outcome depends on how good the preview is:
   - **Preview of the B-specific score** with correlation to 1_B of 0.2–0.3: **2.2–26× IID** (nIIDeq 217–2495 vs 96), with 7–20 B hits instead of 1.
   - **Preview that only sees the black-box total reward:** 1.4–2.4× on B, and P(A) RMSE also improves (0.012–0.023 vs 0.03).
   - **Preview correlation ≤0.15:** break-even or worse.
   This is the direction I would push. It is the "stratify by score without favoring high scores" control from the parent conversation, turned into the estimator itself.

## 1. Setup (the toy)
- z ~ N(0, I_d), d ∈ {100, 1000}. One evaluation of a new z = one "UNet rollout" and is charged against the budget. Exact budget is **N = 96**.
- s1=z0, s2=z1, t = standardized χ²₆₄ "texture" over z2..z65. The remaining dimensions are nuisance.
- Modes:
  - **A** = {s1>1.2816}, mass **0.10**, connected.
  - **B** = {s1<a, |s2|>2.0099, t>0.6386}, mass **0.0100**. It has **two disconnected basins** (s2 ≷ ±b) and a 64-dim texture condition.
  - **O** is everything else, mass 0.89.
- Scores:
  - S_A = s1−a.
  - S_B = min(|s2|−b, t−c, a−s1), which is continuous with B={S_B>0}.
  - Black-box reward **R = max(S_A, S_B)**, which is high in both A and B.
- Metrics:
  - **Equivalent IID sample size for B:** nIIDeqB = p_B(1−p_B)/MSE(P̂_B). Above 96 means better than IID; bootstrap 95% CIs are in the JSON.
  - B relative RMSE, bias, miss rate (P̂_B=0), RMSE of A, and TV on (A,B,O).
- Main table: 2,000 replicates per method. Reverse-bridge runs: 400 replicates.

## 2. Exact NFE accounting at N=96 (Q1)
Ideal relative variance, assuming a perfect conditional move costs 1 rollout:
- **k=1 AMS:** about log(1/p)/n, at a cost of n(1+log(1/p)·M).
- **Subset Simulation:** about K(1−p₀)/(p₀n).

| p_B | Scheme | Particles n | Ideal gain vs IID |
|---|---|---|---|
| 0.005 | AMS k=1, M=1 | 15 | 5.96× |
| 0.005 | SubSim p₀=0.5 | 19 | 5.21× |
| 0.01 | AMS k=1, M=1 | 17 | 3.84× |
| 0.01 | AMS k=1, M=3 | 6.5 | 1.45× |
| 0.01 | SubSim p₀=0.25 | 24 | 2.48× |
| 0.01 | SubSim p₀=0.5 | 21 | 3.31× |
| 0.02 | AMS k=1, M=1 | 19.5 | 2.55× |
| 0.02 | AMS k=1, M=3 | 7.5 | 0.98× |

So **the budget can work at N=96 only if a single rollout gives an essentially fresh conditional sample.** If you need M≥3–4 rollouts per clone to decorrelate, the ideal gain is gone at p≈0.01–0.02.

What we measured:
- **At N=96:**
  - Best pCN-AMS-B reaches nIIDeqB = **87–94 [CI 76–105]**, vs IID 94–97. Other settings land at 44–90.
  - 90–100% of runs **run out of budget before reaching level 0.** The estimate then uses Π(1−K_j/n)·(fraction above 0 at the level reached). No bias is visible within SE.
- **Budget scaling (d=100), efficiency = nIIDeq/N:**

| N | pCN M=1, ρ=0.7 | pCN M=3 | Oracle kernel | Deceptive score |
|---|---|---|---|---|
| 96 | 0.91 | 0.88 | **3.66** | 0.36 |
| 192 | 0.92 | 0.80 | 3.69 | 0.36 |
| 384 | 0.96 | 0.95 | 4.05 | 0.36 |
| 768 | 1.03 | 0.99 | 3.84 | 0.34 |

- **Kernel sweep at N=384, ρ ∈ {0.5…0.99}, M ∈ {1,2,4}:** best is 1.02× (ρ=0.7, M=1). Larger ρ and larger M are both worse, 0.29–0.84×. Near-independent proposals become rejection sampling from the prior, and smaller ρ copies the parent.
- **ESS (elliptical slice):** 0.7× IID. Its random cost overran the budget, to 99 evals on average and up to 124. Truncating the shrink at 10 steps is only approximately invariant.
- **Burn-in verdict:** burn-in does not eat N=96 in the usual sense. AMS needs no burn-in, since it starts from exact prior draws. The problem is **decorrelation per clone**. The unique B particles at the last level average only 2.4–5, so the estimator effectively has about 3–5 independent B lineages. That is about what IID gets with 96 draws.

## 3. Multi-modality and disconnected modes (Q2)
- **AMS on black-box R** (n24 k6 and n32 k4):
  - Unbiased: mean B = 0.0097–0.0101.
  - nIIDeqB **40–62**, below IID. Miss rate 36–48% (IID 37%).
  - The B share among final particles stays ≈ P(B)/P(A∪B) ≈ 9%. **Splitting never sees a reason to favor B**, so B is not enriched.
  - It is not biased, because AMS unbiasedness (Bréhier et al. 2016) needs only an invariant kernel, not mixing between A and B. The cost of the trap is variance, not bias.
- **Mode-specific AMS on S_B:** unbiased across all configurations, including two disconnected B basins (mean 0.0098–0.0107, SE ~0.0003). Miss rate drops from 37% to 7–13%. MSE does not improve (§2).
  - Splitting finds B more often but **doesn't weigh it more accurately**. Many runs report a B mass built on only one or two lineages.
  - It also costs P(A): only the n=24–32 initial particles are IID, so P(A) RMSE is 0.05–0.08 vs 0.03, and TV is 0.045–0.067 vs IID 0.029.
- **Deceptive score:** S_B with a decoy region holding 31% of the mass sitting just under threshold (−0.02). It stays unbiased, but efficiency falls to **0.34–0.36× at every budget**, and miss rate at N=96 is 61%. In a real diffusion model, "looks almost like fine texture B, never crosses" is exactly the expected failure mode. AMS has no protection against it.
- **Reverse bridge / umbrella from a found B seed.** Downward levels 0 → −0.25 → … → −2.5 → −∞, constrained pCN, product of chain fractions (P(B)/truth below means the estimate divided by the true 0.01):

| Variant | Rollouts | P(B)/truth | Within 2× |
|---|---|---|---|
| 1 seed, n12 M1 ρ.5 | 84 | **29–33×** | 0% |
| 12 seeds (one basin), ρ.9 | 84 | **28–29×** | 0% |
| 6 seeds, n6 M2 ρ.7 | 84 | **15–17×** | 0–1% |
| Oracle-length (M40, burn-in 20), symmetric basins | 3,360 | 0.99–1.01× | 91–93% |
| Oracle-length, **asymmetric basins** (seed basin holds 20% of B) | 3,360 | **0.67–0.73×** | 69–78% |

  First-principles reason:
  - P(B) is a ratio of normalizing constants, P(B)/P(Ω). Estimating it needs either an equilibrated path that connects the *prior* to B, or a density ratio, which is a weight.
  - A guided seed is a draw from q, not from p|B. It has no information about P(B) until you equilibrate back to the prior.
  - Under-equilibrated chains bias the estimate up, because chains stay near the seed. Unvisited basins bias it down. **The number of B basins is unknown, and the run cannot detect either error.**
  - Radial-shell or level-set integration around z* estimates at best the mass of z*'s own component, and in the 49k-dim Gaussian prior it relies on that same untestable mixing.
  - **Verdict: drop seeded or reverse estimators of P(B).** Use found B samples only to (a) define or learn S_B or the preview score, and (b) estimate quantities *within* B.

## 4. Guided IS (single scale)
| Method (N=96) | nIIDeqB | Top B weight's share of B weight | ESS | RMSE of A |
|---|---|---|---|---|
| Self-normalized, KL 6 | 3–4 | 0.52–0.54 | 4 | 0.17 |
| Self-normalized, KL 8 | 1 | 0.54–0.55 | 3.3 | 0.19 |
| Self-normalized, KL 7, 40% of KL on nuisance directions | 2–3 | 0.65 | 3.6 | 0.18 |
| Self-normalized, well-tuned KL 2.5 | 6–23 | 0.50 | 8.9 | 0.12 |
| Unnormalized, KL 7 | 0–10 | — | — | **0.5–3.3** |
| Defensive 50/50, KL 7 / KL 2.5 | 60–61 / 73–75 | 0.69–0.72 | 50–59 | 0.04 |

- **Any proposal that hits B almost surely has KL(q‖p) ≥ log(1/P(B)) ≈ 4.6 nats.**
- **Path KL beyond about log(1/p_B) is spent off-target**, and that excess becomes heavy-tailed weights.
- **Diagnostic for the real project:** compare the measured path KL of the guidance to log(1/P̂(B)). If it is 6–8 vs 4–5 nats, the ≈2–3 excess nats explain the 13/32 groups where B was sampled but its corrected share stayed below half the target.

## 5. The positive result: bounded-weight stratification on a free preview
**Design:**
- Draw M=4096 prior z and compute a cheap preview y for each. No rollouts are spent here, but **the preview's real cost has to be counted** in the project.
- Split the pool into strata: top 2%, next 8%, next 20%, rest 70%.
- Roll out a fixed 24/24/24/24 (or 40/24/16/16) from those strata.
- P̂(m) = Σ_h (N_h/M)·mean_h 1_m. It is unbiased and has no learned weights.

**Results, preview = S_B + Gaussian noise σ:**

| σ | corr(y, 1_B) | Equal allocation nIIDeqB | Top-heavy nIIDeqB | B hits (IID = 1) |
|---|---|---|---|---|
| 0.1 | 0.31 | 1810 | **2495** | 12–20 |
| 0.3 | 0.28 | 857 | 878 | 10–17 |
| 0.6 | 0.21 | 296 | 217 | 7–11 |
| 1.0 | 0.15 | 130 | 95 | 4.5–6 |
| 2.0 | 0.08 | 69 | 46 | 2–3 |

With a black-box R preview: nIIDeqB 135–227, and P(A) RMSE 0.012–0.023 (better than IID).

**Why it works where AMS and IS fail:**
- Finding B (allocation) and weighing B (known stratum masses N_h/M) are separated *by construction*.
- Weights are capped by the design rather than by the luck of a heavy tail.
- A mediocre preview cannot add bias, only lose efficiency. Proportional allocation never does worse than IID.

**Caveats:**
- The preview-noise model (additive Gaussian on S_B) is optimistic.
- A real preview's errors may be mode-dependent. The decoy case would hurt here too: the top stratum fills with lookalikes, which costs efficiency but not unbiasedness.

## 6. What I would do next (no new side-routes)
1. **Replace corrected-share estimation with stratified estimation on the existing replays.** Use the existing 32-image-calibrated black-box preview (or the decomposable score) as y. Stratify the replay pool and use the fixed-allocation estimator. Report nIIDeqB for B and four-bin TV against IID and against the current corrected estimates. The per-stratum hit rates the project already has are enough to predict the gain before any GPU run (Neyman formula).
2. **Keep the guided or double-suffix sampler only as a B finder.** Its samples can feed the B-specific score or preview and within-B quantities. **They never enter P̂(B).**
3. For a reward-tilted target π∝p·e^{r/β}:
   π(B) = P_p(B)·E_p[e^{r/β}|B] / Σ_m P_p(m)·E_p[e^{r/β}|m].
   P_p(m) comes from the stratified estimator. The within-mode tilt factors come from within-mode averages, whose weights are mild if r is nearly flat inside a mode. This step is not tested here.
4. **Drop AMS and pCN unless a kernel decorrelates in one rollout.** That would be a pCN move whose rollout cost is far below a full rollout, e.g. reusing a shared prefix. Even then the deceptive-score case shows it is fragile. **Drop seeded, reverse or umbrella estimators of P(B) outright.**

## 7. Honest limits of this toy
- B is defined by a few linear and χ² features with a known, continuous S_B. The real S_B, the fine-texture score, is noisy and may be deceptive.
- The modes are prior-mass proportions. The tilted target is not simulated.
- A rollout here costs one function call. In the real model, AMS clones are sequential, with batches of k=4–12, which is a wall-clock penalty not modeled here.
- ESS slightly overran the budget, as noted in §2.
- The exp2 seeds use Python `hash`, so that run is reproducible in distribution only.
