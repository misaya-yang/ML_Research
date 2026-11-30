# Track 2B: rare-event pass@1 estimator after the KG1 kill (2026-11-27, times EST)

Status at this writing is in section 5.

## 1. Why the KG1 forced-readout SMC failed (diagnosis from real KG1 logs, CPU only)
Script: `track2b_estimator/DIAGNOSIS_KG1.py` -> `track2b_estimator/kg1_diagnosis.json`.
KG1 stored, for every GT-correct rollout plus 64 GT-incorrect ones, the readout log q(gold | prefix + forced suffix) at 128..640 tokens.

| problem | p_gt | gold tokens | mean len | AUC(readout -> final correct) @128/256/384/512/640 |
|---|---|---|---|---|
| pair-17 | 0.0244 | 3 | 529 | 0.53 / 0.62 / 0.63 / 0.50 / 0.36 |
| pair-3158 | 0.0186 | 30 | 990 | 0.55 / 0.53 / 0.51 / 0.57 / 0.58 |
| pair-1699 | 0.0254 | 3 | 956 | 0.50 / **0.37** / 0.44 / **0.35** / 0.42 |
| pair-1997 | 0.0381 | 4 | 563 | 0.67 / 0.40 / **0.21** / **0.94** / n/a |

Pooled mean AUC over the 19 cells is **0.509**. The potential carries essentially no information about final success.
1. **The readout is uninformative, and sometimes anti-informative.** On pair-1699 the AUC is below 0.5 at 4 of 5 checkpoints. Resampling on that signal actively removed future-correct lineages: β=0.5 gave 0 hits over 4×64 = 256 final particles, while iid sampling at p=2.54% would give P(0/256) ≈ 0.0014.
2. **Resolution is late and problem-specific.** On pair-1997 the signal only turns informative at 512 tokens (AUC 0.94), after it had been anti-informative at 384 (AUC 0.21).
3. **The ESS gate hid genealogical collapse.** Per-step weight ESS stayed high (pair-1699: 37–47 of 64). But the number of unique ancestors dropped to 13–36 of 64 at every resampling step, and several runs ended with all 64 final particles on a single lineage (final_hits = 64 on pair-17 β=1 and pair-1997 β=0.5). The gate measured weight evenness, not outcome diversity.
4. **Long gold answers make q tiny and noisy.** pair-3158 has a 30-token gold answer, so log q ≈ −38. The 4/4 overestimates there (1.8–4.5×) are possible for an unbiased but heavy-tailed estimator, but they look suspicious. They are unresolved with R=4.
Conclusion: what failed is the forced-answer readout used as an intermediate value proxy, combined with resampling at every checkpoint. The SMC framework itself is not refuted.

## 2. New estimator: answer-conditioned importance sampling (ACIS), exact likelihood ratio
- Target p = Qwen2.5-Math-1.5B-Instruct with T=0.6 and top_p=0.95 (HF semantics), max 1024 tokens. This is the same target as KG1, so the KG1 1024-rollout GT stays valid.
- Proposal: q_λ(x_t) ∝ p_trunc(x_t | plain prefix)^(1−λ) · h(x_t | hint prefix)^λ, on supp(p_trunc). Here h is the same model with "(For reference, the correct final answer is $G$.)" appended to the prompt. It is decoded in lockstep with the plain context.
- Weight: log w = Σ_t [log p_trunc − log q_λ], computed exactly online. Then p̂ = mean(w·1[correct]), which is exactly unbiased, and E_q[w] = 1 holds exactly. The control-variate IS and self-normalized IS variants are free to compute.
- Why this could break the bottleneck: it uses the terminal event information (the verifier's answer) directly instead of an intermediate proxy. The optimal IS proposal is p(·|A), and the hint model is a cheap approximation of it.
- Exactness checks:
  - top-p/temperature log-probs are identical to HF's warpers on real logits (Kaggle: same support, max |Δ| = 0.0).
  - On CPU, the online log w equals the teacher-forced log w (−1.35657 vs −1.35658 dense; −1.039916 vs −1.039912 gated).
- **Decision-point gating (v2):** λ_t = λ only where KL(p_trunc ‖ h) > τ, else 0. This is a deterministic function of the prefix, so it stays exact. It is meant to stop log-weight noise from building up on cosmetic tokens.

## 3. Smoke 1 (dev problems only, not in the test set S): `mingjieyang1/track2b-acis-smoke-20261127-6486`
- Ran 7:57 PM – 8:41 PM EST, COMPLETE, 2581 s. Output in `track2b_estimator/smoke_out/`.
- Per-sample cost: MC 3.7–3.8 s; ACIS 7.3–7.5 s (2×, two contexts per step).
- Throughput was 64 rows × 1024 steps in about 470 s, the same slow rate as HF generate.

| dev problem | MC hits | λ=0.05 | λ=0.1 | λ=0.2 | λ=0.4 |
|---|---|---|---|---|---|
| pair-1739 | 8/128 (6.3%) | 3/64, p̂ 0.041, lw sd 0.27 | 5/64, p̂ 0.020 (z −4.9) | 9/64, p̂ 0.153, sd 1.31 | 8/64, p̂ 0.109, sd 2.85 |
| pair-751 | 24/128 (18.8%) | 9/64, p̂ 0.144, sd 0.12 | 5/64, p̂ 0.086 | 16/64, p̂ 0.293 | 11/64, p̂ 0.190, sd 1.42 |

**Honest reading: dense tilting with λ ≤ 0.4 does not raise the success rate, costs 2× per sample, and makes the weights more spread out as λ grows.**
- The pre-registered smoke-1 rule picked λ=0.05 with geo-mean "eff" 2.93. That number is an artifact: there were only 3–9 hits, w ≈ 1, and the sample variance is underestimated.
- The expected true efficiency of λ=0.05 is about 0.5× MC.
- The rule is judged unsound and was superseded by rule v2 (`track2b_estimator/SMOKE2_PROTOCOL.json`, frozen before smoke 2).
- The full test-set run was not launched on smoke-1 evidence.

## 4. Claim framing (what a working estimator would re-measure)
The settled belief is that "RLVR does not expand the reasoning boundary": base models overtake RLVR models at large-k pass@k, and problems with 0/k hits are treated as unsolvable. A valid rare-event estimator would turn 0/k into a measured p (1e-4..1e-6). It would then test whether the "boundary" is a real support statement or an artifact of the sampling budget. This is the pitch, not "a better estimator".

## 3b. Smoke 2 (dev only): `mingjieyang1/track2b-acis-smoke2-20261127-14f9`
- Pushed 8:52 PM EST after the 2-session GPU limit freed up (two other tracks had been running). COMPLETE at about 9:25 PM, 1991 s. Output in `track2b_estimator/smoke2_out/`.
- Cost: 7.4–7.5 s per sample. Dev baseline p_dev: pair-1739 = 0.0781 and pair-751 = 0.1667 (MC 128 + screen 64).

| arm | pair-1739 hits/64, p̂, z, lw sd (succ) | pair-751 hits/64, p̂, z, lw sd (succ) | rule v2 |
|---|---|---|---|
| dense λ=1.0 (full hint) | 16, 0.0646, −0.21, 4.13, eff_v2 0.56 | 6, 0.0354, −7.33, 0.98 | FAIL |
| gated λ=1, τ=0.5 (1.2% / 0.4% of tokens tilted) | 7, 0.0039, −20.6, 2.93 | 10, 0.374, +0.77, 1.37, eff 0.06 | FAIL |
| gated λ=1, τ=2.0 (0.5% / 0.2% tilted) | 9, 0.0057, −25.2, 3.10 | 12, 0.1726, +0.13, 0.83, eff 1.94 | FAIL (1739) |
| dense λ=0.7 | 12, 0.0024, −50.0, 3.34 | 7, 0.0894, −2.05, 0.59, eff 3.99 | FAIL (1739) |

(The z-scores use the sample SE. The large |z| values mean the estimate fell far below p_dev because the successes carry tiny weights, which is the signature of heavy-tailed weights. They do not indicate a bug: E_q[w] = 1 is the exact identity, and the unbiasedness checks passed.)

**Verdict for ACIS (dense and gated), by pre-registered rule v2: KILL on dev. No arm qualified on both dev problems, so the full test-set run was not launched (per protocol).**

**What this shows from first principles:**
1. **Telling the model the gold answer barely raises its success rate.** At full λ=1, pair-1739 went from 7.8% to 25% (3.2×) and pair-751 went down, from 16.7% to 9.4%. A 1.5B model with the answer in its context still mostly fails to produce a correct derivation inside p's top-0.95 nucleus.
2. **The weights carry the cost.** Even this small success gain comes with log-weight sd ≈ 3–4 nats on the successful samples, so the proposal is far from p(·|A).
3. **Gating at "decision points" does not help.** Tilting only the 0.2–1.2% of tokens where KL(p‖h) is large left the success rate unchanged.
4. Taken together with KG1 (readout AUC 0.509): the success-relevant variation for these rare events is not concentrated in a few identifiable tokens or prefixes that cheap, model-internal signals can see.

That is the bottleneck. It is consistent with the anchor Oral needing heavy machinery (TPS + MBAR) rather than cheap twists.

## 5. Status (about 9:35 PM EST)
- Kaggle GPU used by Track 2B: smoke 1 (2581 s) and smoke 2 (1991 s). No quota error.
- Full run: **NOT launched.** The pre-registered gate (rule v2) failed. `track2b_estimator/make_full.py` is ready if a future arm passes.
- KG1 forced-readout SMC: still KILLED. ACIS with answer-hint tilting (dense λ ≤ 1, gated τ ∈ {0.5, 2}): KILLED on dev.
- The direction is not dead. Proposed next falsifiable step (Track 2C, not run):
  - Train a cross-problem hidden-state value probe on new rollouts (about 40 problems × 64 rollouts, storing last-layer states at 128/256/384 tokens; about 80 min on 2×T4).
  - Gate before any SMC: held-out-problem AUC ≥ 0.75 at ≤ 384 tokens (KG1 readout: 0.51). If the probe passes, use it as the twist, with ESS-triggered (not every-checkpoint) resampling and an unique-ancestor ≥ 16/64 diagnostic.
  - If the probe fails, that is itself evidence for the framing claim: rare success in RL-tuned math models is not predictable from early state, so 0/k "boundary" conclusions cannot be shortcut by cheap estimators. Plain large-N MC (or the Oral's TPS) would then be required to re-measure the RLVR-boundary belief.

## 6. Track 2C (hidden-state value probe), status 22:27 EST
- The pre-registration is frozen in `track2c_probe/PREREG_2C.json`, before any GPU run.
- **Training data:** 40 problems from the ARMD bank with success rate in [0.05, 0.95]. Test problems are excluded. The list is in `probe_problems.json`.
- **Rollouts and features:** 64 rollouts per problem. Features are recorded at 128/256/384 tokens:
  - final-layer last-token state;
  - layer-14 last-token state;
  - layer-14 mean state;
  - control: prompt-only state, F0.
- **Evaluation:** 5-fold problem-level GroupKFold.
- **Gate A:**
  - G1: within-problem held-out AUC ≥ 0.75 at ≤ 384 tokens, on at least 10 eligible problems.
  - G2: pooled AUC exceeds the prompt-only control by at least 0.05.
- **Phase B (only if Gate A passes):** probe-twisted SMC on 7 test problems (the 4 with KG1 ground truth plus 3 new with 1024-rollout ground truth), R=4, N=64.
  - Resampling is ESS-triggered.
  - Ancestor floor: KILL if the median is below 8/64, WARN if below 16/64.
  - Baseline: wall-clock- and token-matched MC.
- **Code checks (CPU only):**
  - `analyze_a.py` recovers a planted signal on synthetic data.
  - In a toy test of `body_b.py` (SMC with KV-cache reorder), SMC gave 0.281±0.040 vs MC 0.344±0.048 (z≈1.0).
- **GPU status:** phase A kernel `mingjieyang1/track2c-probe-a-20261127-416a` has **not started**. Every push since 9:36 PM EST has been rejected with "Maximum batch GPU session count of 2 reached". The two slots are held by `track1-access-kg3m-20261127-e1e2` and `track3-dsf-kg1-20261127-d4c1`. An auto-retry loop pushes every 3 min, up to 6 h (`track2c_probe/launch_a.log`).
- **Gate A verdict: not yet measured.** No AUC numbers exist yet.


## 7. Track 2C phase A result: **GATE A = KILL** (computed 12:29 AM EST, Nov 28)
- **Run:** kernel `mingjieyang1/track2c-probe-a-20261127-416a`, pushed 10:37 PM EST after the GPU slot freed. COMPLETE at about 12:08 AM EST, 4651 s, workers rc [0, 0]. Output in `track2c_probe/a_out/`.
- **Data:** 40 problems × 64 = 2560 rollouts, 1405 hits.
- **Results:** `track2c_probe/gateA_result.json`. Held-out (5-fold, split by problem) within-problem AUC / pooled AUC:

| c (tokens) | F1 last final-layer | F2 last layer-14 | F3 mean layer-14 | F0 prompt-only | eligible problems |
|---|---|---|---|---|---|
| 128 | 0.496 / 0.443 | 0.466 / 0.394 | 0.522 / 0.476 | — / 0.465 | 35 |
| 256 | 0.491 / 0.461 | 0.503 / 0.440 | 0.497 / 0.400 | — / 0.462 | 35 |
| 384 | 0.535 / 0.529 | 0.538 / 0.542 | 0.546 / 0.463 | — / 0.468 | 34 |

- **G1:** best within-problem AUC is **0.546** (c=384, F3, 34 eligible problems), against the 0.75 threshold. **FAIL.**
- **G2:** that probe's pooled AUC is 0.463, against 0.468 for the prompt-only control (Δ = −0.005, needed +0.05). **FAIL.**
- **Verdict: KILL.** Per protocol, no SMC (phase B) was run.
- **Pipeline sanity check** (`track2c_probe/sanity_a.json`), using the same features, CV and probe:
  - Predicting "finishes under 700 tokens" gives held-out within-problem AUC **0.701** (pooled 0.709). The features do carry trajectory information, so the failure is not an extraction bug.
  - Correctness gives 0.533.
  - A per-problem in-sample fit reaches 0.992 on correctness. That is pure overfitting and confirms the held-out number is the honest one.
- The inner CV picked the smallest C (1e-3) in every fold, another sign that no generalizable correctness direction exists.
- **Caveat:** pair-1739 got 0/64 here, against 8/128 in smoke 1 (same problem, answer and sampler). P(0/64 | p=0.0625) ≈ 0.016. That is unusual but not impossible across 40 problems. Noted, not explained.

## 8. Next angle from first principles: measure the *ceiling* before building more twists
Three independent cheap signals all sit at chance for within-problem success while the trajectory is still running:
- the answer readout (AUC 0.51);
- the answer-hint proposal (no success lift);
- a linear hidden-state probe (0.55, while length is predictable at 0.70).

The open question is whether the *signal does not exist yet* at τ ≤ 384–512 tokens, or whether the *probes are too weak*. A cheap branching experiment answers this independent of any probe. Let V_τ = P(success | x_1:τ) and R(τ) = Var(V_τ) / (p(1−p)), the fraction of outcome variance resolved by token τ.
- Any prefix-based predictor has within-problem AUC bounded by the AUC of V_τ itself.
- Any prefix-based variance reduction (twisting, splitting, value-SMC) gains at most G*(τ) ≤ p(1−p) / (E√(V_τ(1−V_τ)))² over MC, even ignoring prefix cost.
- A perfect twist with a single continuation gives exactly MC variance (derivation: E_q[w²] = p, so relVar = (1−p)/p). Any gain must come from branching on resolved variance.

If R(512) is small, the whole prefix-based estimator class is ruled out on principle. That is a strong, reusable negative ("rare math successes are decided late") and supports the paper's claim that 0/k cannot be cheaply resolved. If R is large, the bottleneck is learnability, and the next step is probes trained on V̂ (low-noise branching labels) instead of binary outcomes.
Pre-registration: `track2c_probe/PREREG_2D_RESOLUTION.json` (draft, see STATUS).
