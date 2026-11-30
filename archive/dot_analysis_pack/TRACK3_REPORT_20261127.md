# TRACK 3 REPORT — audit problem #4 (DiScoFormer / in-context score estimator consistency)
Status: **v2 COMPLETE at ~23:28 EST (wall 7320 s). Frozen verdict = INCONCLUSIVE.** d=1 passes the floor gate G2; d=2 misses G2 by 0.0003. The n-aware fix gate G3 fails in both d. Live log: track3/STATUS.md.

## 0. Status (all times EST, 2026-11-27)
| Run | Kernel | Start | State | Notes |
|---|---|---|---|---|
| Smoke v1 | mingjieyang1/track3-dsf-smoke-20261127-d4c1 (v1) | 19:56 | crashed | fp16 dtype bug in target transform; fixed |
| Smoke v2 | same slug (v2) | 20:05 | COMPLETE | Ran end to end on 2×T4, including eval at n=16384. G0 duplication invariance for M0 = 5.1e-5 (d=1) and 6.7e-5 (d=2); M1 and M2 differ, as they should. ~14 steps/s. |
| Full v1 | mingjieyang1/track3-dsf-kg1-20261127-d4c1 (v1) | 20:30 | **COMPLETE = crashed at ~20:50** | Both workers hit `torch.multinomial: probability entry < 0` during M0 training (d=1 at step ~11.5k, d=2 at ~3.5k). Cause: `-log(rand)` with rand==0 → inf → NaN weights (≈2^-24 per draw, ~10^7 draws). **No gate numbers.** Logs in `track3/kaggle_out_v1_crash/`. Not a quota failure. |
| Full v2 | same slug (v2) | 21:25:52 | COMPLETE ~23:28, no crash, wall 7320 s | Fix: `rand.clamp_min(1e-12)`. Code sha256 98912da5…. Pre-registration unchanged (sha256 03e447a7…). Launcher `track3/launch_when_free.sh` (log `track3/launch2.log`) pushes once fewer than 2 GPU sessions are busy (Kaggle limit = 2). At 21:23 both slots were held by other tracks (track2b-acis-smoke2, track1-access-kg3p). |

GPU quota at 20:13: used 0.41h / 30h, resets 2026-12-04 19:00 EST.
## 1. First-principles assessment of audit problems #3, #4, #5 (written before any run)

### #3 — Are light (sub-exponential) score-error tails necessary for high-accuracy diffusion sampling?
- **Core problem.** Two ICML'26 Orals (71085, 71132) reach polylog(1/δ) steps, but only if the score error has sub-exponential tails. Real networks have tails nobody has measured.
- **Success would prove** a necessity theorem (heavy tails at matched L2 force poly(1/δ)) plus a first tail audit of learned scores. That turns a theory arms race into a practical verdict.
- **Failure implies** heavy tails cost nothing at matched L2, so the assumption is an artefact of the proof. That is publishable as a note but is not a strong paper.
- **Real bottleneck?** Only partly. In practice diffusion error is dominated by the *size* of the score error, not by δ-accuracy. High-accuracy samplers are not used in practice.
- **Anti-scoop (re-checked 2026-11-27, arXiv API, Jul–Nov 2026).** No diffusion-specific necessity result was found. But **arXiv:2602.14342** already proves "light-tailed stochastic gradients are necessary for high accuracy" for log-concave sampling (Θ(1/δ) under bounded variance). The diffusion case risks being read as a reduction of that result, and the theorem would have to survive that reading.
- **Decision:** not run tonight. It is not ruled out: the open sub-path is "deterministic (non-stochastic) score error with multi-noise-level structure", which 2602.14342 does not cover.

### #4 — Consistency of train-once transformer density/score estimators (DiScoFormer, Oral 1D)
- **Core problem.** An in-context estimator reads n samples and outputs a score. Does it get better without limit as n grows, the way a statistical estimator should, or does it saturate?
- **First-principles observation.** The DiScoFormer architecture (whitening, no positional encodings, softmax attention, token-wise MLP/LN) is a function of the empirical measure only. It cannot see n. With bounded weights it is W1-continuous (2610.07717). So it converges to a fixed population map T(p), and Theorem 1 shows T(p) ≠ ∇log p uniformly: the worst-case floor is ≍ R·L^{-(s-1)/2}.
- **Success would prove** a clean separation, "in-context estimators must be told n (or grow with n) to be consistent", with a one-line fix (Scott-whitening). It applies to the whole TabPFN-style family.
- **Failure implies** the floor sits beyond practical n for realistic model sizes. The theorem stays true but loses practical relevance. That kills only the "practical floor" sub-path.
- **Real bottleneck?** Yes, for this family. "Does more context keep helping" separates estimators from pattern matchers.
- **Anti-scoop (2026-11-27).** No paper proves (in)consistency of measure-only in-context density or score estimators. The closest papers are 2610.07717 (W1 stability, used as input), 2610.05333 (DiT minimax with resources growing with n, which is consistent with Theorem 1 and must be contrasted), 2608.09348 ICED (empirical, no theory) and 2608.20445 (amortized KDE bandwidth: the learned map is to an explicit h, which is n-aware by construction).
- **Decision: CHOSEN.** It has the cleanest theorem and the cheapest decisive control (same model with vs without an n-channel), and it fits a single ~2h dual-T4 run.

### #5 — Provable grokking under label noise (ridge)
- **Core problem.** Extend end-to-end provable grokking (Oral 4F) to non-realizable or noisy targets.
- **Success would prove** that grokking survives noise, with a plateau length ∝ 1/λ.
- **Failure implies** that label noise destroys the delay: a negative result.
- **Real bottleneck?** No. It is a theory extension inside a crowded micro-area.
- **Anti-scoop (2026-11-27).** **2610.18811** "Statistical Vignettes on the Grokking Phenomenon" derives sharp provable grokking conditions and plateau lengths with signal strength, sample size and weight decay. **2609.15047** shows structured features remove the delay. Others: 2607.23967 and 2609.38453. The noisy-ridge case is not explicitly scooped in the abstracts, but the area is saturated.
- **Decision:** not run. This is lowest priority and is not ruled out.

## 2. Theory (done; CPU only) — full text in track3/THEORY_T3_20261127.md
**Theorem 1.** Suppose an in-context score estimator T(μ_n, y) depends on the sample only through its empirical measure and is L-Lipschitz in W1. This covers DiScoFormer as specified: whitening, no positional encodings, softmax attention, token-wise MLP/LN, bounded weights. 2610.07717 supplies the regularity. Then T(μ_n) → T(p), and over the class {||log p||_{C^s} ≤ R} on the circle:
sup_p ||T(p) − ∇log p||_∞ ≥ (R/(s+1))·((s+1)L/(s−1))^{−(s−1)/2} ≍ R·L^{−(s−1)/2} > 0.
So the estimator is **not uniformly consistent**. Proof: a two-point construction, p_0 = 1 against 1 + R k^{−s} sin(kx); W1 ≤ ε/k while the score gap is εk.
**Proposition 2.** Scott-whitening x̃ = n^{1/(d+4)}·Ŝ^{−1/2}(x−μ̂), combined with the paper's own Prop. A.3, gives an architecture with fixed weights that contains a consistent estimator (Scott KDE).
**Numerical check** (`track3/theory_check.py`): the fixed-h KDE population floor scales as h^{0.99} for s=2 (prediction 1) and h^{1.88} for s=3 (prediction 2). This supports "measure-Lipschitz ≈ fixed-bandwidth KDE".
**Exactness check (smoke):** M0 is duplication-invariant to 5e-5 relative in fp32, so it cannot see n. This is as the theorem says.

## 3. Pre-registration — track3/PREREG_T3_20261127.json (sha256 03e447a794aca0948366b1b64c768f13f08b3bdcb1db19cf7b8b7655be3c6461)
Arms:
- M0: DiScoFormer-like, measure-only.
- M1: Scott-whitened, n-aware.
- M2: log n token feature.
- KDE baselines: Scott, and oracle-h per n.

Setup: d ∈ {1,2}. Train with n ∈ 2^5..2^10, an equal 40-minute budget per arm, and the same seeds. Test with n ∈ 2^6..2^14 on two GMM families inside the training support, "paper" and "fine" (std 0.05–0.15).

Gates:
- G0: M0 duplication invariance ≤ 1e-3.
- G1: M0 ≤ Scott KDE at n=2^9 (paper family).
- G2 (floor): ρ_M0 = relMSE(fine, 2^14)/relMSE(fine, 2^10) ≥ 0.8 and ρ_oracleKDE ≤ 0.6.
- G3 (fix): min(ρ_M1, ρ_M2) ≤ 0.8·ρ_M0, and the best n-aware relMSE at 2^14 ≤ 0.8× M0.

Verdicts: PASS / PARTIAL_PASS / KILL_practical_floor / INCONCLUSIVE, exactly as frozen in the JSON.

## 4. Framing (from oral_asset/cross_venue/CROSS_VENUE_SYNTHESIS.md §3, §7)
Moves used:
- D4: a theorem as the problem statement ("in-context estimators that cannot see n cannot be consistent").
- D6: make a hidden degree of freedom explicit (n is invisible to measure-only architectures).
- D2: one controlled intervention (the same model with vs without an n-channel).

Working title, which is only usable if G2 and G3 pass: *"In-Context Estimators Must Know n"*. If KILL, the paper loses its empirical leg. The theorem would still stand and would need the rate question (how L must grow with n) to carry it.

## 5. Results — KG1 v2 (`mingjieyang1/track3-dsf-kg1-20261127-d4c1`, version 2; started 21:25:52 EST, done ~23:28 EST)
Raw outputs:
- `track3/kaggle_out/results.json` (the kernel computed the gates itself)
- Full tables: `track3/kg1v2_summary.md`

Each arm trained 2400 s on one T4, about 23k steps (d=1: M0 22,970, M1 23,020, M2 22,959; d=2: M0 23,462, M1 23,502, M2 23,480).

### 5.1 Pre-registered gates (exact values)
| Gate | d=1 | d=2 |
|---|---|---|
| G0: M0 duplication invariance ≤ 1e-3 | **PASS**: 1.29e-5 (M1 1.16, M2 2.16 differ, as they should) | **PASS**: 1.84e-5 (M1 2.65, M2 2.92) |
| G1: M0 ≤ Scott-KDE, paper family, n=2^9 | **PASS**: 0.0815 vs 0.1936 | **PASS**: 0.1140 vs 0.3214 |
| ρ = relMSE(fine, 2^14)/relMSE(fine, 2^10) | M0 **1.377**, M1 4.080, M2 2.025, oracle-KDE 0.284, Scott-KDE 0.894 | M0 **0.7997**, M1 1.917, M2 1.054, oracle-KDE 0.500, Scott-KDE 0.931 |
| G2 (floor): ρ_M0 ≥ 0.8 and ρ_oracleKDE ≤ 0.6 | **PASS** | **FAIL**: ρ_M0 = 0.79974 is 0.0003 below 0.8 (oracle 0.500 passes) |
| G3 (fix): n-aware ρ ≤ 0.8·ρ_M0 and relMSE ≤ 0.8 × M0 at 2^14 | **FAIL**: M1 0.2039, M2 0.1466 vs M0 0.1138 | **FAIL**: M1 0.1975, M2 0.1064 vs M0 0.0952 |
| **Frozen verdict** | | **INCONCLUSIVE.** The PARTIAL_PASS rule needs G2 in both d, and d=2 missed it by 0.0003. |

### 5.2 Fine-family relMSE vs n (from results.json)
| n | d1 M0 | d1 oracle-KDE | d2 M0 | d2 oracle-KDE |
|---|---|---|---|---|
| 2^9 | 0.1630 | 0.4912 | 0.1365 | 0.9037 |
| 2^10 (train max) | 0.0826 | 0.3729 | 0.1190 | 0.5602 |
| 2^11 | 0.1265 | 0.2861 | 0.0992 | 0.5572 |
| 2^12 | 0.1210 | 0.2715 | 0.1221 | 0.4840 |
| 2^13 | 0.1037 | 0.1379 | 0.0992 | 0.3678 |
| 2^14 | 0.1138 | **0.1058** | 0.0952 | 0.2802 |

### 5.3 What the numbers show, and what they do not
1. **M0 stalls on fine-structure targets once n exceeds the training range, while oracle-KDE keeps improving.**
   - In d=1, M0 sits between 0.10 and 0.13 for n = 2^11 to 2^14, and oracle-KDE drops from 0.286 to 0.106. Oracle-KDE **overtakes** M0 at 2^14 (0.1058 vs 0.1138).
   - In d=2, M0 is flat at about 0.10 (0.099, 0.122, 0.099, 0.095) while KDE goes from 0.56 to 0.28. KDE has not caught up yet.
   - This is the pattern the floor hypothesis (H1) predicts.
2. **Caveat that weakens the ρ gate.** Each n uses a *different* set of 64 GMMs (the seed depends on log2 n). The n=2^10 set is visibly easier for every model (d=1 fine: M0 0.083, M1 0.050, M2 0.072, against 0.13–0.16 at 2^9). That inflates every ρ. A ratio against an average over 2^9–2^10 would read differently. This is a design flaw in the frozen pre-registration, not a code bug. The verdict above stands as frozen.
3. **Mechanism evidence against a hard "freeze".** M0's effective bandwidth h_eff (the best-matching KDE bandwidth) **keeps shrinking with n beyond training**. In d=1 fine it goes 0.051 → 0.043 → 0.043 → 0.030 → 0.025 for n = 2^10 to 2^14, tracking oracle-h (0.043 → 0.021). In d=2 it goes 0.061 → 0.036, exactly equal to oracle-h. So M0 does sense granularity from the empirical measure, as H0 says, yet its error stops improving. At this scale the stall is therefore not explained by a fixed resolution. It looks more like an estimation-quality or extrapolation limit. This is honest evidence *against* the simple "measure-Lipschitz freeze" story at n ≤ 2^14. The worst-case theorem is unaffected.
4. **The n-aware fixes, as implemented, extrapolate worse than M0.** M1's input scaling pushes inputs outside the training magnitude: on the paper family in d=1 it rises from 0.065 at 2^10 to 0.396 at 2^14. M2 (log n feature) also degrades: d=1 paper family goes from 0.048 at 2^10 to 0.051 at 2^14 (best 0.034 at 2^11), and d=2 paper family from 0.118 to 0.391. The fix sub-path "input-level n-channel trained up to 2^10" is **killed**. The theory-motivated fix (Theorem 2: grow the attention logit scale β_n while keeping inputs bounded) is untested.
5. **M0 keeps improving on the smooth paper family** (d=1 0.053 → 0.017; d=2 0.107 → 0.072). This matches DiScoFormer's Table 2 and Theorem 1's prediction that the floor is small for smooth targets.

### 5.4 Status of the claim
- **Theory: holds.** Theorem 1 (floor ≍ L^{-(s-1)/(d+2)}) and Theorem 2 (L_n ≍ (n/log n)^{(d+2)/(2s+d)}, necessary and sufficient) are in track3/THEORY_T3_rate.md and TRACK3_PAPER_DRAFT.md.
- **Practical floor: INCONCLUSIVE.** It is visible in d=1, borderline in d=2, and confounded by per-n test-set variation.
- **Input-level fix: dead.** Both the input-scaling and log n feature variants extrapolate worse than M0.
- The next falsifiable experiment is in §6.

## 6. Next falsifiable experiment: KG2 (pre-registered 23:32 EST, after KG1 results)
- **Pre-registration:** `track3/PREREG_T3_KG2_20261127.json` (sha256 d6d782c3ec3d82f22876805b3b654e52b7367ce17c2932cf6d547df934617308).
- **Code:** `track3/kernel2/run.py` (sha256 647882243a4c…).
- **Kernel:** `mingjieyang1/track3-dsf-kg2-20261127-d4c1`.

**What changes from KG1:**
1. **Nested test sets.** The same 64 GMMs and the same queries are used for every n, with context = the first n points of one 2^14 sample. This removes the per-n confound.
2. **Robust ratio.** ρP = mean relMSE(fine, {2^13, 2^14}) / mean relMSE(fine, {2^9, 2^10}).
3. **Theorem-2 fix arms**, which keep inputs bounded:
   - M3: every attention logit is multiplied by t_n = (n/256)^{2/(d+4)}.
   - M4: the multiplier is (n/256)^{a_h}, with a learned per-head exponent a_h initialized at 0, so M4 starts identical to M0.

**Gates:**
- G0: M0 duplication invariance ≤ 1e-3; M3 must differ (> 1e-2).
- G1: as in KG1.
- G2: ρP_M0 ≥ 0.8 and ρP_oracle ≤ 0.6.
- G3: the better of M3/M4 must satisfy all three: ρP ≤ 0.8·ρP_M0, fine relMSE at 2^14 ≤ 0.8 × M0, and paper relMSE at 2^14 ≤ 1.2 × M0.

**Verdicts:** PASS / PARTIAL_PASS / KILL_logit_fix / KILL_practical_floor / INCONCLUSIVE, exactly as in the JSON.

**Status at 23:34 EST:** CPU smoke passed (M0 duplication 3.1e-6, M3 0.21). Not yet launched: both Kaggle GPU slots are held by other tracks (track1-access-kg4p, track2c-probe-a). `track3/launch2_when_free.sh` pushes as soon as a slot frees up. `track3/chain2.sh` then collects into `track3/kaggle_out2/` (log `track3/poll_kg2.log`). Expected runtime is about 2h05m after launch.

## KG2 result (collected 2026-11-28 02:20 EST)
Frozen verdict INCONCLUSIVE: G2 misses in d=2 (0.7875 vs 0.8), G3 fails in both d. The attention logit-scale fix (M3 fixed, M4 learned) cuts error by 26-37% within the training range n<=1024, but extrapolates far worse beyond it (d1 n=16384: M3 0.334, M4 0.176 vs M0 0.108). Sub-path "logit scale extrapolates out of the training n range" is killed; the in-range effect is real and the next test is a wider training n range.
Replicate (same code, rerun 03:14-07:20 EST): verdict KILL_logit_fix; d2 floor ratio 0.842 vs 0.7875 in v1, so the d2 floor gate sits on the 0.8 line within run-to-run noise. Extrapolation failure of M3/M4 replicates (d1 n=2^14: .311/.172 vs M0 .110).
