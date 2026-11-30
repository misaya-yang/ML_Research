# Track 2 paper draft: "0-of-k is a sampling-budget statement, not a capability statement"
Draft started 2026-11-27, 11:45 PM EST; updated 12:40 AM EST Nov 28. Status: framing draft. Numbers marked **[measured]** come from our own Kaggle logs, with file paths. Numbers marked **[TBD]** are not measured yet and must not be quoted.

## 0. Positioning, using the Oral playbook in /workspace/oral_asset
- **Discovery move:** U2, challenge a settled assumption, plus D1, introduce a measurable quantity. This is the same pattern as the NeurIPS 2025 RLVR runner-up, which challenged "it is widely believed that RLVR ... develop[s] novel reasoning patterns" by re-measuring with "pass@k at large k values" (quotes as recorded in CROSS_VENUE_SYNTHESIS.md, verified there).
- **What we do NOT claim:** we do not claim "a better rare-event estimator". The ICML 2026 Oral *Rare Event Analysis of LLMs* (2RJN5vDHG0) already owns that framing: "an end-to-end framework for the systematic analysis of rare events in LLMs". Our contribution is a measurement claim about a conclusion the community draws from finite k.
- **How we relate to 2RJN5vDHG0:** that Oral frames rare events as "behaviour that is far from typical but highly significant" and imports statistical-physics tools (TPS + MBAR). We take its estimand, P(event) in the tail, and point it at a specific, consequential inference: "the model cannot solve x because 0 of k samples were correct".

## 1. The settled belief and the gap
**Belief.** Large-k pass@k comparisons are read as statements about the *reasoning boundary*. If the base model solves a problem at large k and the RLVR model shows 0/k, the problem is "outside the RLVR model's boundary", and the RLVR model is said to have *narrowed* its capability.

**Gap: a 0/k observation is a budget statement.** For i.i.d. sampling, 0 hits out of k gives only p < 3/k at 95% confidence (the rule of three); it never gives p = 0. Pass@k = 1 − (1 − p)^k depends on p only through k·p when p is small. So any "boundary" conclusion at budget k is a conclusion about whether p is above or below about 1/k, not about whether p = 0.
- Illustration (arithmetic, not data): with p_RL = 1e-4 and p_base = 1e-2 on the same problem, pass@1024 is 0.097 for RL and > 0.9999 for base. The "crossover" says nothing about whether RL has lost the solution.
- The quantity that decides "narrowing" vs "re-weighting" is the distribution of p in [1e-6, 1e-3] on problems that are 0/k at the published budgets. MC at k ≈ 1e3 cannot resolve that range.

**Our own data shows the effect at small scale [measured].** Qwen2.5-Math-1.5B-Instruct, T=0.6, top_p=0.95, max 1024 tokens; GT = 1024 fresh rollouts; files under `track2_rare_event_rlvr/kaggle_out/`.

| problem | earlier bank | 64-rollout screen | 1024-rollout GT p |
|---|---|---|---|
| pair-1699 | 0/16 | 1/64 | 26/1024 = 0.0254 |
| pair-1997 | 0/16 | 3/64 | 39/1024 = 0.0381 |

pair-249 and pair-2428 were 1/16 in the bank but 0/64 in the screen. Caveat: the bank's sampling settings are not re-verified against KG1. Only the screen and GT rows above share identical settings.

So "0-of-16 = unsolvable" would have been wrong for problems with p ≈ 2.5–3.8%. These cases are not surprising statistically (P(0/16 | p = 0.038) ≈ 0.54), and that is the point: at the published budgets the inference is underpowered by construction.

## 2. Claim (to be earned)
> For RLVR-vs-base boundary claims, "unsolvable" sets defined by 0/k contain a measurable mass of problems with p in [1e-5, 1e-2]. Whether RLVR *removes* solutions (p → 0) or *down-weights* them (p small but positive) is decidable only with a tail-probability measurement. We provide that measurement and re-score the boundary conclusion. **[TBD: requires a working tail estimator and base-vs-RLVR runs on 0/k problems.]**

The D1 quantity: **boundary mass curve** B(τ) = fraction of 0/k problems with p̂ > τ, for τ ∈ {1e-2, …, 1e-6}, with confidence bands, for the base and RLVR models.

## 3. Why naive twists fail: honest negatives that motivate the method section [measured]
Each step below was pre-registered before its run, and each was killed by its own gate.

1. **Forced answer-readout twist (twisted SMC), KG1 HARD KILL.** Kernel `track2-rea-kg1-20261127-681c`; report `TRACK2_RARE_EVENT_REPORT_20261127.md`; |S| = 4.
   - Pooled relMSE 1.938, against 0.465 for wall-matched MC.
   - Mechanism (`track2b_estimator/kg1_diagnosis.json`): the readout's AUC for final success, pooled over 19 problem × checkpoint cells, is **0.509**. It is anti-informative on pair-1699 (0.35–0.44), where 0 of 256 final particles succeeded against P ≈ 0.0014 under iid sampling.
   - Per-step ESS (37–47 of 64) hid genealogical collapse to 13–36 distinct ancestors per step.
2. **Answer-conditioned importance sampling (ACIS), KILL on dev.** Smokes `track2b-acis-smoke-20261127-6486` and `track2b-acis-smoke2-20261127-14f9`; report `TRACK2B_ESTIMATOR_REPORT_20261127.md`.
   - The proposal is the same model told the gold answer, with exact token-level likelihood ratios. Unbiasedness was verified (identical top-p log-probs to HF; online log-weight = teacher-forced log-weight).
   - **Finding:** giving the model the answer barely changes its success rate. At full hint, pair-1739 went 7.8% → 25% and pair-751 went *down*, 16.7% → 9.4%. Successful samples carry log-weight sd ≈ 3–4 nats.
   - Gating the tilt to high-KL "decision tokens" (0.2–1.2% of tokens) did not change success.
3. **Interpretation.** For these rare successes, the success-relevant variation is spread across the derivation. It is not concentrated in a few tokens, it is not visible to a readout of the answer, and it is not recoverable by conditioning on the answer. Cheap model-internal twists therefore inherit no information.
   - This is a substantive statement about the structure of rare successes, and it motivates either (a) learned state-value twists, tested by Track 2C, or (b) the Oral's heavier path-space methods.

## 4. Track 2C: does early hidden state predict rare success? **KILL [measured]**
- Pre-registration: `track2c_probe/PREREG_2C.json`. Kernel: `track2c-probe-a-20261127-416a`. Data: 40 problems × 64 rollouts.
- **Result:** the best held-out within-problem AUC is **0.546** (mean layer-14 state at 384 tokens, 34 problems), against the 0.75 gate. Pooled AUC is 0.463 against 0.468 for the prompt-only control.
- **The pipeline works.** The same features predict "finishes before 700 tokens" at **0.701**.
- **Reading:** the hidden state at ≤ 384 tokens encodes the trajectory (e.g. its length) but not, linearly, whether the trajectory will succeed.
- **This is the third independent cheap signal at chance.** The others are the answer readout (0.51) and the answer-conditioned proposal (no success lift).
- **Next: measure the ceiling instead of building twists** (pre-registration `track2c_probe/PREREG_2D_RESOLUTION.json`; kernel `track2d-resolution-20261128-*` queued). Define R(τ) = Var(P(success | x_1:τ)) / p(1−p), the variance already resolved by τ. It bounds every prefix-based method; a perfect twist without branching gives exactly MC variance.
  - If R(512) is small, rare math successes are *decided late*, and 0/k sets cannot be resolved cheaply by any prefix method. That is a strong, general negative for this paper.
  - If R is large, the bottleneck is learnability, and value labels from branching are the fix.

## 5. Experiments needed for the claim (plan, nothing run)
1. **Problem pool:** problems that are 0/k for the RLVR model at k = 256 and solved by the base model at large k (base vs Instruct/RLVR Qwen2.5-Math-1.5B; a second family if compute allows).
2. **Tail measurement:**
   - Primary: the best estimator that passes a pre-registered matched-MC gate.
   - Fallback: stratified large-N MC (N = 8–16k per problem on 2×T4 is about 9–18 GPU-h per problem at our measured 3.8 s per rollout, so only for about 10 problems).
3. **Output:** B(τ) for both models, plus the per-problem ratio p_RL/p_base on the "lost" set. The decisive question is whether there is a mass at p_RL = 0, i.e. upper bounds below 1e-5, or a shifted-but-positive distribution.
4. **Controls:**
   - truncation at 1024 tokens (re-measure at 2048);
   - grader false negatives (manual audit of 50 hits);
   - temperature (0.6 vs 1.0).

## 6. Threats and honest status
- Without a working tail estimator, the paper reduces to a statistical-power argument (sections 1–2) plus negatives (section 3). That is closer to a strong workshop paper or a NEG-style note than to an Oral.
- The Oral-level version needs the measured B(τ) contrast, which is **[TBD]**.
- Compute: our measured throughput is 3.7–3.8 s per rollout per T4 at batch 64. Large-N MC is expensive, which is exactly why the estimator question matters.

## [Result 2026-11-28 07:25 EST] Track 2D resolution ceiling (5/8 problems, moderate p)
Pre-registered verdict LEARNABILITY_BOTTLENECK: median fraction of success variance resolved by the prefix R(tau) = 0.15 / 0.40 / 0.83 at tau = 128 / 256 / 512 tokens; continuation-agreement AUC ceiling 0.83 at tau=256 (clean: no answers finished by 256). Linear hidden-state probes (exploratory) read none of it (Spearman about 0). Framing candidate: "outcomes are decided early, but not where probes look" -- the gap between the 0.83 ceiling and the 0.55 probe is the object of study. Caveats: n=5, wide CIs, rare-p regime (the 0-of-k case) untested, 3 problems lost to OOM.
