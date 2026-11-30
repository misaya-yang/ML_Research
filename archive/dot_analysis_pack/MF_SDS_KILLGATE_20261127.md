# MF-SDS / Stratified-MLMC Kill-Gate — 2026-11-27 (EST)

## 0. Status
- At 02:33 EST, M4 MPS was busy: PID 38919 `run.py` (dots `mode_specialists_20261127`, CIFAR DDPM, 260% CPU). It finished on its own before 02:39 EST and wrote REPORTED. PID 6114 was not running. I did not touch any other process.
- GPU pilot: N=512 (seed 26), with the split arm. It finished in 189 s at 02:44 EST.
- GPU main run: N=2048 (seed 27, `--nosplit`), 02:45–02:50 EST, 296 s. The M4 was briefly offline after that; it reconnected, and analysis finished at ~03:05 EST. Total GPU time ≈ 8 min (pilot 189 s + main 296 s).
- All files are in `~/paper_project/ICML_2027/results/local_runs/mf_sds_killgate_20261127/` on M4: cpu_gate.py, neyman_gate.py, split_gate.py, gpu_gate.py, analyze_gpu.py, analyze_split.py, and *_results.json. No git operations. Nothing in cv_reasearch or frozen run dirs was touched.

## 1. Facts checked against the codebase
- TEST2 (`kl-mis-doob-20261127/configs/test2_hard_frozen.json`) uses CIFAR-10 DDPM-32 with **DDIM-25 trailing, eta=1 (stochastic)**, clip_sample. This comes from `common.py` ("explicit Gaussian transitions"). So it has 25 fresh noises per trajectory, not one z.
- TEST2 rewards: 8 hand-feature pairs (`rewards_TEST2_hard.json`, `newrewards.py`). A means feature fa > q.99 and B means fb > q.9975, both on the dev bank. The reward is G = sigmoid(max(vA, vB)) with width 0.05·std and eps=0. The "texture" B features are v_edge, h_edge, contrast and diag_quad. The coarse ones are mean_lum and yellow_frac.
- Truth from the 19,456-IID pool: **p0(B) = 0.20–0.40%** (37–77 hits in 19,456) and p0(A) is about 0.8–1.2%. π(B) is 0.14–0.21.
- **This changes the design.** With N_eval=256 you'd expect only **0.5–1.0 B per reward**, so B recall can't be measured at all. IID with 96 rollouts gets 0.19–0.38 B on average. The task is really estimating a probability of about 0.25% with the equivalent of 96 rollouts.

## 2. Cheap-preview correlation (heldout bank: 512 eta=1 trajectories, real Tweedie x̂0 saved at j=1..21)
In the "prefix-Tweedie" preview, the x̂0 at step j costs j+1 NFE, and the completion **reuses** those steps. Below is the normal-score corr between each preview feature and the final feature:

| feature | j=3 | j=5 | j=7 | j=9 | j=11 | j=13 |
|---|---|---|---|---|---|---|
| v_edge (B, texture) | −0.01 | 0.03 | 0.19 | 0.31 | 0.49 | 0.65 |
| h_edge (B, texture) | 0.04 | 0.05 | 0.27 | 0.36 | 0.57 | 0.72 |
| contrast | 0.12 | 0.15 | 0.42 | 0.61 | 0.79 | 0.90 |
| diag_quad | −0.06 | 0.16 | 0.20 | 0.46 | 0.67 | 0.83 |
| yellow_frac | −0.01 | 0.08 | 0.25 | 0.39 | 0.54 | 0.65 |
| cyan_frac | 0.09 | 0.58 | 0.70 | 0.75 | 0.77 | 0.79 |
| mean_lum | 0.29 | 0.53 | 0.74 | 0.88 | 0.94 | 0.97 |

**Kill criterion at K=5 (j=5, 6 NFE):** ρ < 0.45 holds for **7 of 8** TEST2 B features. Only mean_lum reaches 0.53. All texture B features sit at 0.03–0.16, which is noise.
**The prefix-Tweedie preview fails K=5.** The independent coupled K-step DDIM preview, however, does much better (§5).

## 3. First-principles bottleneck: the Poisson pool floor (new, and the decisive point)
Any estimator with bounded weights that stratifies or filters a phase-1 pool can only observe B events that are already in the pool. A pool built with prefix step j holds at most 2400/(j+1) prefixes, which means **at most 2400·p/(j+1) B events, about 6/(j+1) for p=0.25%**. That is 1.0 at j=5 and 0.6 at j=9. So:
- Without splitting, the under-half rate is at least P(Poisson(6/(j+1)) small), about 0.37 at j=5. gh_late_B8's is 13/32 = 0.41. **Even a perfect preview with ρ=1 can't push under-half "sharply below gh_late_B8".**
- A Monte Carlo of the actual two-phase estimator confirms this. It uses a Gaussian copula calibrated on the r values in §2, with strata 2/8/20/70% and Neyman allocation. The best two-phase design reaches 0.93–2.08× IID efficiency on B. Under-half is 0.65–0.83, against 0.68–0.83 for IID.

## 4. The only variant that gets past the floor: prefix SPLITTING
Here each kept prefix x_j gets k fresh eta=1 continuations, and each prefix's clones are averaged. The weights stay exactly the stratum fractions, so the estimator is unbiased and bounded with no Girsanov term. Because the chain is stochastic, splitting is exact. Copula-model MC results, with the best j and M from the grid, at 2400 NFE:

| reward (B) | best j | r | eff_B vs IID | under-half (IID) | mean B hits (IID) |
|---|---|---|---|---|---|
| k0 v_edge | 11 | 0.49 | 1.23× | 0.62 (0.78) | 0.49 (0.25) |
| k1 h_edge | 11 | 0.57 | 1.50× | 0.61 (0.83) | 0.51 (0.19) |
| k2 contrast | 11 | 0.79 | 2.49× | 0.31 (0.76) | 1.53 (0.28) |
| k3 diag_quad | 11 | 0.67 | 2.04× | 0.47 (0.79) | 0.83 (0.24) |
| k4 yellow_frac | 11 | 0.54 | 1.41× | 0.46 (0.68) | 0.80 (0.38) |
| k5 contrast | 11 | 0.79 | 2.18× | 0.30 (0.76) | 1.55 (0.28) |
| k6 mean_lum | 9 | 0.88 | 3.03× | 0.35 (0.81) | 1.50 (0.21) |
| k7 mean_lum | 9 | 0.88 | 3.12× | 0.38 (0.81) | 1.67 (0.21) |

Sensitivity at p=0.25% with an assumed r: at r=0.7 you get only 1.25–1.75×. At r=0.9 you get about 3.6×, but under-half is still 0.31–0.47. **Even with an ideal r=0.9, under-half doesn't fall sharply below 0.41.**

## 5. Real GPU results (2,560 paired trajectories, eta=1, TEST2 rewards)
### 5a. Independent coupled 5-step DDIM preview (ck5: 5 NFE, eta=1, coarse noise = block-sum of the same fine noises / sqrt(m))
| reward | nB in bank | ck5 Pearson(w_K,w_25) | ck5 Spearman(vB_K,vB_25) | ck5 B recall @top10% | tw5 Spearman vB | tw11 Spearman vB |
|---|---|---|---|---|---|---|
| k0 yellow/v_edge | 4 | 0.58 | 0.76 | 1.00 | −0.02 | 0.45 |
| k1 mean_lum/h_edge | 4 | 0.81 | 0.76 | 1.00 | 0.05 | 0.51 |
| k2 h_edge/contrast | 8 | 0.77 | 0.84 | 1.00 | 0.12 | 0.75 |
| k3 v_edge/diag_quad | 5 | 0.50 | 0.91 | 1.00 | 0.12 | 0.60 |
| k4 cyan/yellow | 9 | 0.66 | 0.73 | 1.00 | 0.11 | 0.49 |
| k5 yellow/contrast | 8 | 0.63 | 0.84 | 1.00 | 0.12 | 0.75 |
| k6 yellow/mean_lum | 5 | 0.81 | 0.91 | 1.00 | 0.49 | 0.93 |
| k7 h_edge/mean_lum | 5 | 0.60 | 0.91 | 1.00 | 0.49 | 0.93 |

**This is a real positive finding:** a nonlinear 5-NFE coupled preview tracks the final B features (Spearman 0.73–0.91, texture included), while a 6-NFE Tweedie prefix shows essentially nothing. The coupled preview passes the ρ gate. Caveat: there are only 4–9 B per reward in the bank, so recall@10% = 1.00 rests on 4–9 points.

### 5b. NFE-matched bootstrap (2,400 NFE, 300 resamples from the 2,560 paired trajectories; truth = the bank's own π; TV is over 4 classes; B = B_only + both)
| reward | IID TV / rmseB / under-half | best stratified | best MLMC-CV | best strat-MLMC |
|---|---|---|---|---|
| k0 | 0.412 / 0.182 / 0.89 | ck5 M400 n16: TV 0.202, effB 1.47, uh 0.93 | effB 1.45, uh 0.97 | effB 2.02, uh 0.93 |
| k1 | 0.524 / 0.233 / 0.86 | ck5 M400: TV 0.264, effB 1.89, uh 0.81 | effB 1.93, uh 0.98 | effB 1.94, uh 0.76 |
| k2 | 0.578 / 0.350 / 0.71 | ck5 M150: TV 0.513, effB 1.13, uh 0.63 | effB 1.24, uh 0.95 | effB 1.10, uh 0.84 |
| k3 | 0.459 / 0.261 / 0.81 | tw5: effB 1.14, uh 0.87 | ck5 effB 1.39, uh 0.96 | effB 1.06 |
| k4 | 0.519 / 0.307 / 0.72 | tw5: effB 1.06, uh 0.79 | effB 0.91 | effB 1.10, uh 0.78 |
| k5 | 0.472 / 0.295 / 0.72 | ck5 M400: TV 0.273, effB 1.60, uh 0.93 | effB 1.75, uh 0.95 | effB 1.75, uh 0.94 |
| k6 | 0.435 / 0.243 / 0.83 | ck3 M400: TV 0.254, effB 1.45, uh 0.94 | effB 1.89, uh 0.96 | effB 1.60, uh 0.92 |
| k7 | 0.556 / 0.297 / 0.80 | ck5 M150: effB 1.00, uh 0.75 | effB 1.38, uh 0.96 | effB 1.19, uh 0.81 |

- The best effB per reward is **1.10–2.02×**. It is ≥1.3× on 6/8 rewards and below 1.3× on k2 and k4. **No reward reaches 2.5×.**
- **Under-half does not improve and often gets worse** (0.76–0.98 against IID's 0.71–0.89). The ck5 designs that win on RMSE use M=400 previews (2,000 NFE) and only n=16 full rollouts. A pool of 400 holds about 1 expected B, which is the Poisson pool floor from §3 measured directly. TV gains (for example k0 0.41→0.20) come mainly from estimating the A/background split better, not from counting B.
- Bootstrap caveat: with 4–9 B per reward, resampling reuses the same few B, so the effB values have wide error bars.

### 5c. Real prefix splitting (pilot: top-5% prefixes by Tweedie score, 25 prefixes × 8 eta=1 clones per reward)
P(B | top-5% x_j) vs base rate: **coarse B is strongly enriched.** mean_lum 34–39× (q_max 0.75–0.875), diag_quad 18–24×, yellow_frac 10–11×, contrast 2–12×. **Texture B is barely enriched:** v_edge 2–8× and h_edge 2.5×, 1–4 hits out of 200 clones. This matches the copula prediction in §4: splitting works for coarse B and not for texture.

### Timing (M4 MPS, batch 512)
- full 25-step: 151.7 s per 2,048, about 337 image-NFE/s
- ck1/2/3/4/5/8: 6.0/12.3/18.3/25.0/31.0/50.4 s per 2,048, linear in K, so wall-clock cost ≈ NFE cost
- splitting continuations (pilot): 60–72 s per 1,600 continuations

## 6. Verdict (against the pre-set criteria)
- **The PASS criteria are not met.** ρ ≥ 0.70 is met (ck5 Spearman 0.73–0.91). But efficiency is 1.1–2.0× rather than ≥2.5×, and under-half is not lower than IID, let alone sharply below gh_late_B8.
- **The KILL criterion is only partly triggered.** ck5 ρ is above 0.45, so it is not killed on correlation. Efficiency is below 1.3× on 2/8 rewards (k2 and k4). For the Tweedie prefix, KILL clearly applies (ρ<0.45 on 7/8 at j=5).
- **Root cause, structural and measured:** bounded-weight stratification of a pool of previews can't count B events that aren't in the pool. Under 2,400 NFE, the pool holds about 2400·p/K ≈ 1 B. A better ρ can't fix this. This is the same "counting" barrier as before, reached from a different direction.
- **Only lever left:** splitting with bounded weights (exact under eta=1), driven by a nonlinear look-ahead. The suggested next gate, not run: at prefix j≈5–9, score each x_j with a **coupled K=3–5 coarse DDIM roll-out started from x_j**, then split the top 5% of prefixes into many continuations. This combines ck5's informativeness (§5a) with splitting's ability to multiply B hits (§5c). Success metric: real B hits ≥ 10 per 2,400 NFE and under-half ≤ 0.2 on coarse B. Texture B is expected to stay weak.
- **Fine texture is not unlocked** by any variant: prefix enrichment is only 2–8×, the Tweedie ρ is noise, and ck5 ranks texture well but the pool floor still binds.

Files (M4): `~/paper_project/ICML_2027/results/local_runs/mf_sds_killgate_20261127/` — gpu_gate.py, analyze_gpu.py, analyze_split.py, cpu_gate.py, neyman_gate.py, split_gate.py, gpu_gate_N512_s26.npz (+meta, which includes the split clones), gpu_gate_N2048_s27.npz, gpu_gate_analysis.json, split_pilot_analysis.json, *_results.json, logs.
