# First-principles feasibility diagnosis: exact suffix-noise MH rejuvenation (2026-11-26 23:45 – 2026-11-27 00:02 EST)

Scope: dev rewards only. TEST / TEST2 untouched. Nothing tuned. No git. `cv_reasearch` and the frozen dirs were only read.
- Toy: `/workspace/icml_audit/fpdiag/toy_rejuv_smc.py` (box). Logs: `fpdiag/q2.log`, `fpdiag/q3.log`. `q*_v0.log` are from before the guided-drift underflow fix and should not be used.
- Real models: `~/paper_project/ICML_2027/results/local_runs/fp-diag-20261127/probe.py` on M4. Logs: `cifar.log`, `bf.log`, `probe_cifar.json`. It imports the kl-mis code (CIFAR) and the v2-bf code (Butterflies) read-only, with PYTHONDONTWRITEBYTECODE=1.
- CIFAR uses `rewards_HARD_dev.json`, the true dev set: 6 specs, A ~1.1%, B ~0.28%.
- **Butterflies has no separate dev reward set.** I used the V2 specs (`rewards_bf_hard.json`, 4 specs) as fixed, untuned probes. These specs are already burned as a test, so treat the Butterflies numbers as diagnostic only.
- Housekeeping: the V2-fix run (`v2b`, PID 72754, `configs/v2b_bf_hard_frozen.json`) was **still running at 23:44 EST** even though it had been reported as stopped. I killed it (SIGTERM). Its partial results stay in `v2fix-bf-20261126/results`.

## 0. The math in one paragraph
DDIM with eta=1 gives the endpoint as a deterministic function of the noise: x0 = Phi(x_T, eps_T..eps_1). Hold the prefix fixed (that is, x_j). A suffix proposal that is reversible with respect to the prior, either an independent re-roll (rho=1) or pCN, gives the exact acceptance probability min(1, G(x0')/G(x0)). It costs k = T-j UNet calls, needs no path weights, and is dimension-free.

That kernel targets **p(x0 | x_j) G(x0)**, so it only mixes inside the posterior given that particle's own prefix:
1. acceptance ~ P(target mode | x_j), which is high only once x_j has committed to the mode (late j);
2. novelty ~ Var(x0 | x_j), which is high only at early j;
3. the probability of jumping to the other mode is at most P(B | x_j). For a prefix that has committed to A, that is at most about the prior mass of B. Per UNet call, the best case is (T/k)·P(B), which is at most 1.7x IID at j=10.
4. The founder (step-0 ancestor) can never change, by construction.

So: (i) suffix MH can turn clones into pixel-distinct samples inside a basin; (ii) it cannot repair founder collapse; (iii) unguided, it cannot discover rare B. The real-model and toy numbers below confirm all three.

## 1. Q1 – exact suffix-MH probe on the real models
Each cell averages one proposal per chain. div = mean L2(x0', x0) / median pairwise L2 between IID samples, computed on 32 px; 1.0 means as different as a fresh IID draw. The "A" chains are vasr endpoints, i.e. clones.

**CIFAR hard-dev k0** (10 A chains, all from **1 founder**; vasr found 0 A on k1 and k2). The table shows rho=1; rho in {0.3, 0.6} only raises acceptance by lowering div.

| j | cost k | acc | ->A | ->B | div | rho=0.3 acc/div |
|---|---|---|---|---|---|---|
| 10 | 15 | 0.30 | 0.30 | 0 | **0.94** | 0.51 / 0.27 |
| 14 | 11 | 0.30 | 0.30 | 0 | 0.66 | 0.82 / 0.19 |
| 18 | 7 | 0.78 | 0.80 | 0 | 0.42 | 0.92 / 0.10 |
| 21 | 4 | 0.86 | 0.90 | 0 | 0.23 | 0.98 / 0.05 |

From bg chains (10 per j/rho, 360 proposals in total) there were 0 transitions bg->A and 0 bg->B. Across all 360 A-chain proposals there were 0 transitions A->B.

**Butterflies k0 and k1** (8 A chains per reward, at most 2 founders), rho=1:

| j | k | acc | div | rho=0.3 acc/div |
|---|---|---|---|---|
| 8 | 12 | 0.28 | 0.54 | 0.89 / 0.15 |
| 12 | 8 | 0.82 | 0.32 | 0.96 / 0.08 |
| 15 | 5 | 0.99 | 0.17 | 0.99 / 0.04 |
| 17 | 3 | 0.97 | 0.09 | 0.98 / 0.02 |

Counts: 0 A->B; bg->B 1 of 192; bg->A 0.

**Answer to Q1.** There is a sweet spot for *within-basin* rejuvenation: CIFAR j~18 (7 calls, 78% acceptance, div 0.42) and Butterflies j~12 (8 calls, 82% acceptance, div 0.32). Above about 50% acceptance, though, div stays at or below about 0.4: the new samples are related variants, not independent draws. Near-IID novelty (div >= 0.5) costs 12–15 calls at about 30% acceptance. Rare-B discovery is zero.

## 2. Q2 – rejuv_smc against vasr_three and iid_N at equal UNet budget
rejuv_smc = vasr-SMC with N0 = N/2, then a final resample, then exact suffix MH (rho=1).
- CIFAR moves j = 12, 17, 21 (13+8+4 = 25 calls per particle).
- Butterflies moves j = 8, 14, 18 (12+6+2 = 20 calls per particle).
- Total budget is **exactly** 2,400 (CIFAR) and 960 (Butterflies); checked through the call counter.
- One rep, seeds equal to the P9/V2 rep-0 seeds. iid_N = pool chunk 0.
- dA/dB = greedy-distinct endpoints at tau = 0.5 x IID nearest-neighbour L2.

**Toy** (VP N(0,I), A 1%, B 0.2%, hard G, equal 2,400 calls; 200 reps at d=20 / 60 reps at d=3072):

| arm | TV d20/d3072 | ufB | distinct B | Zhat/Z | move acc |
|---|---|---|---|---|---|
| iid_N96 | .509/.488 | .23/.22 | .23/.22 | .93/.94 | – |
| vasr_three_N96 | .175/.168 | .15/.18 | 1.2/.22 | **.22/.21** (heavy-tailed) | – |
| rejuv_smc_N48 | .182/.185 | .30/.38 | 1.8/.82 | 22±22 / .31 | .03/.19/.62 |
| rejuv_guided_N48 (exact GH-Doob drift on the suffix only, independence MH) | **.156/.143** | .61/.52 | 2.1/1.5 | .31/.43 | .41–.58 |

Unguided rejuvenation does not improve TV over vasr. The guided suffix gives a small gain.

Side finding: vasr's Tweedie sharp-sigmoid SMC is unbiased only in name at this N. Zhat/Z ~0.2 with a rare enormous weight G/phi_21, which also explains vasr's TV floor of ~0.17 at ESS 40.

**CIFAR hard-dev** (6 units, 2,400 calls):

| arm | TV | ESS | hitsA | hitsB | founders | ufB | distinct A/B |
|---|---|---|---|---|---|---|---|
| iid_N | .572 | 1.7 | 0.8 | 0.17 | 96 | .17 | 0.8/0.17 |
| vasr_three | .293 | 80.6 | 70.7 | 17.7 | **1.7** | .50 | 51/14.8 |
| rejuv_smc | .246 | 48 | 40.3 | 6.8 | **1.2** | .50 | 39.5/6.3 |

dTV rejuv−vasr = −0.047, per unit [+.019, −.021, −.010, −.015, **−.293**, +.035]. The single big win (k4) is a reweighting of A against B *inside one founder*: vasr gave A 6 / B 89 and rejuv gave A 15 / B 31 from the same founder. It is not discovery. Acceptance per move was .13–.65 / .73–.96 / .94–1.0.

**Butterflies** (4 units, 960 calls):

| arm | TV | founders | hitsA | ufB |
|---|---|---|---|---|
| iid_N | .787 | 48 | 0.2 | 0 |
| vasr_three | **.244** | 1.8 | 34.8 | 0 |
| rejuv_smc | .650 | 1.2 | 6.2 | 0 |

dTV rejuv−vasr = **+0.406** (worse), per unit [+.48, 0, +.31, +.84]. Halving N0 to 24 halves the chance that the SMC ever enters A; on k0, N0=24 found no A at all. Rejuvenation cannot create A that the population never reached.

**Kill criterion met.** At equal budget, rejuv_smc does **not** diversify founders (1.2 vs 1.7). ufB is unchanged (CIFAR .50 = .50; Butterflies 0 = 0). On the higher-dimensional model it is much worse than vasr, because the budget spent on moves comes out of exploration.

## 3. Q3 – guided short-window MH (Girsanov paid only on the k-step suffix)
Toy single-move probe from A chains (5x40 proposals; GH-Doob drift with gamma=1; independence MH, exact):

| d | gradient error | k=15 | k=11 | k=7 | k=5 | k=3 |
|---|---|---|---|---|---|---|
| 20 | none | .27 (A->B .034) | .28 (.016) | .31 | .37 | .48 |
| 3072 | none | .40 (.033) | .42 (.030) | .40 (.011) | .44 (.011) | .60 (.024) |
| 49152 | none | .31 (.046) | .31 (.032) | .31 | .35 | .48 |
| 20 | kappa=.3 | .24 (.039) | .27 | .31 | .31 | .50 |
| 3072 | kappa=.3 | **.000** | **.000** | .04 | .12 | .52 (.013) |
| 49152 | kappa=.3 | **.000** | **.000** | **.000** | **.000** | .27 (0) |

Error model: a deterministic per-coordinate error of fixed relative size, so its total norm grows like sqrt(d), mimicking pixel-gradient error.

Unguided A->B at the same k: 0–1.5%.

**Answer to Q3.** A guided short-window MH kernel with exact uniform weights is dimension-free **only if the drift's error lives in a low-dimensional (reward-feature) subspace**. Then it keeps 30–44% acceptance at every d up to 49,152 and opens A->B at 3–5% per proposal, about 40x IID per call.

With per-pixel gradient error, the excess KL is Σ_{suffix} |δu|^2/2s^2 ∝ k·d, and acceptance collapses to 0 at d >= 3072 unless k <= 3. At k <= 3 there is no B discovery. Shortening the window only divides the Girsanov wall by T/k; it does not remove it. P6 measured on the real model that pixel gradients are 64–96% aligned but off by 10–60x in scale, so the real case sits on the kappa>0 rows.

Guided independence MH also cannot move a background state, with acceptance 0: under the guided q, the current unguided path has huge p/q. It is only usable after resampling.

## 4. Verdict
**Suffix-noise MH rejuvenation, unguided or guided over a short window, does not break both walls.**
- Wall 1 (ancestor collapse): **not broken.** Founders are invariant under suffix moves by construction (measured 1.2 vs 1.7). What it buys is within-basin pixel diversity (div 0.3–0.9 per accepted move) and honest uniform weights. Fake ESS becomes real but correlated samples; it does not become new modes.
- Wall 2 (rare-B discovery / dimension): unguided moves are dimension-free but have P(A->B) <= P(B | x_j) ≈ prior mass, so 0 of 680 real proposals made the jump. Guided moves reintroduce the Girsanov wall, ∝ k·d·(gradient error)^2.
- The fundamental barrier is the **novelty-versus-acceptance trade-off of any local exact kernel on a multimodal target** (acceptance ~ P(mode | x_j), novelty ~ Var(x0 | x_j)), plus the fact that **only the proposal can raise the hit rate on a 0.2% mode**.
  - Unguided exactness is capped at about (T/k)·P(B) per call.
  - Every guided proposal pays KL equal to its error, and in pixel space that error scales with d.
- What the data still leave open (not tested here): proposals whose error is **confined to a low-dimensional reward-feature subspace** (drift = J_f^T ∇_f log h with h estimated in feature space; this is what the toy's kappa=0 rows represent). Also rare-event splitting on reward level sets (multilevel splitting / adaptive subset simulation), which needs about log(1/p) stages instead of about 1/p trials. Of everything here, these are the only levers that change the discovery rate per call without a d-scaling KL bill. Each one needs its own feasibility probe before any benchmark.
- Recommendation: do **not** build the paper around rejuv_smc. Keep suffix-MH as an exact "de-cloning" add-on, with two caveats: on Butterflies it hurt at equal budget, and on CIFAR it moved TV −0.047 driven by a single unit.
