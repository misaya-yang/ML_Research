# ORAL CANDIDATE SCOUT V2 — from "semantic attractors" to one Oral-grade bet (2026-11-27, written 18:58 UTC+8)

Scope and rules followed: box-only. No M4, no local MLX, no git. Web use was limited to **exact-title** lookups of known papers (listed in §6). Everything else is first-principles reasoning plus an audit of our own files: `REPULSIVE_PASSK_KG_20261127.md`, `REAL_LLM_ORAL_AUTOPSY_20261127.md`, `attractor_break_kg1/novelty_check.md`, and `attractor_break_kg1/kernel/run.py` for the Kaggle stack.
One piece of reversible prep work was done: the MATH-Perturb ↔ MATH-original pairing for KG1 (§4.3). It is saved in `/workspace/icml_audit/oral_scout_v2/`.

---
## 0. Verdict first

**#1 WINNER — "Semantic Gravitational Pull": why outcome-reward policy gradients cannot unlearn a confident wrong idea, and Answer-Readout Mirror Descent (ARMD), which can.**

- **Claim.** On a hard problem, the wrong *answer* behaves like the arm of a softmax bandit with probability m → 1. Because of an exact identity (§3.2), every path-level outcome-RL update (GRPO/REINFORCE/NSR, answer-level UCB bonuses with the answer masked, and so on) moves the escape mass 1−m at a rate proportional to (1−m) itself. So the more confidently wrong the model is, the *slower* RLVR can fix it, **no matter how many samples or how diverse the token paths are**. Our repulsive-Pass@K result is exactly this phenomenon seen at test time.
- **Fix.** A forced-answer **readout** turns the marginal over exponentially many paths into an explicit small categorical q_t(a) at chosen prefixes. On that categorical, anti-saturating objectives work: unlikelihood or mirror descent, whose push *grows* as q(a\*) → 1. ARMD needs only the verifier bit "a\* is wrong". It needs no gold answer, no teacher and no hint.
- **Decisive test.** KG1 checks whether readout edits flow back into free generation (escape) and **transfer to unseen numeric twins (MATH-P-Simple)**. The twin test separates "edited the concept" from "banned the token".

**Losers:**
- **B. Prior-locked CoT / commit-time law.** Real and cheap, but it is a diagnosis without a lever. It also sits inside the Lanham-2023 early-answering, Thought Anchors and MATH-Perturb memorization literature. It is folded into KG1 as a free diagnostic.
- **C. Shortcut reinforcement: RLVR deepens attractors on unsolved problems by rewarding lucky-right shortcuts on solved ones.** Largely pre-empted by *Outcome-based Exploration*'s "transfer of diversity degradation", by Yue et al. and by NSR. Its kill-gate needs RL-checkpoint comparisons that are confounded by data and recipe.

Honest prior that KG1 passes all gates: **~20–25%**. The two most likely failure modes are pre-registered: (i) readout edits do not propagate to generation, and (ii) escape goes only to the *next* wrong attractor, i.e. lexical suppression. Both have explicit KILL numbers in §4.5.

---
## 1. What our data actually says (the axioms we build on)

| Fact (ours) | Source | Consequence |
|---|---|---|
| On the both-IID-0/16 Level-5 problems, only 1–3 of 16 rollouts share their first 100 tokens, yet the modal wrong answer takes 50–55% of samples in every arm (geometry/965: 16/16 say "21", gold 28) | REPULSIVE_PASSK §"key mechanism" | The attractor lives in the **answer marginal**, not in a token prefix |
| Logit repulsion raised surface diversity (first-32-token max share 6.96→4.08) and gained 0 Pass@K. T=1.0 was worse than T=0.6 | same | Any fix that acts on *which tokens are sampled* is dead. It has to change the parameters, i.e. what the model believes |
| Clean wrong-consensus errors are confident deterministic local slips (p≈0.8–0.95 on the wrong token) or shortcuts (a skipped case, "64 ends in 6") | ORAL_AUTOPSY §3 | The attractor is a confident concept or computation, the bandit regime with m→1 |
| Selection headroom is ≤3/64 problems after CISC/DeepConf | ORAL_AUTOPSY §5 | Selection/reranking is not where the Oral is (already killed) |
| Binary-rejection retry is pre-empted by Critique-GRPO, UFO, RRR, Feedback Friction and NuRL; indicative-critique refinement succeeds only ~7% | novelty_check.md | Inference-side "tell it it's wrong" is dead. A **training-dynamics** account of *why* it is weak is still open |

The central question the field gets wrong: the RLVR community treats 0/K and low-pass groups as an **exploration / sampling-budget** problem (more samples, temperature, entropy bonus, answer-diversity bonus, hints). Our data says the binding constraint is an **optimization-geometry** problem. The wrong idea sits in a softmax-like gravity well in *answer space*. Path-level gradients are the wrong tool to climb out of it, however diverse the paths are.

---
## 2. The three candidates, steelmanned and stress-tested

### Candidate A — Semantic Gravitational Pull + Answer-Readout Mirror Descent (WINNER, details §3–5)

**"Wait, really?" statement:** *"Penalizing all 16 of the model's wrong trajectories for a problem it is 100% confidently wrong on is nearly the slowest thing policy gradient can do. The update rate on the wrong answer's mass goes to zero as confidence goes to one. A 30-token forced-answer readout loss on the same 16 trajectories escapes an order of magnitude faster, and the fix transfers to numerically different twin problems."*

**Steelman of the closest work, with an attempt to kill it:**
- **Mei et al., *Escaping the Gravitational Pull of Softmax* (NeurIPS 2020 Oral).** Softmax PG has gravity wells: the rate depends on π of the good action, and an escort transform fixes this. *Threat:* our theory is "Mei et al. at the answer level". *Defense:*
  - Mei et al. study a tabular softmax over actions. In an LLM the "action" (answer) is a **marginal over exponentially many latent paths**, with no answer-level parameterization to escort-transform.
  - The new objects are (i) the exact path-marginal identity and its SNR consequence (§3.2), (ii) the **readout** as the device that creates an answer-level categorical where anti-saturation works, and (iii) the readout→generation propagation coefficient, which is an empirical, model-level quantity.
  - *Residual risk:* reviewers call the theory "known". So the Oral must rest on the empirical law plus the twin-transfer result, not on the theorem alone.
- **Zhu et al., *The Surprising Effectiveness of Negative Reinforcement in LLM Reasoning* (NeurIPS 2025).** NSR alone improves Pass@k by "redistributing mass to plausible alternatives". *Threat:* "negative-only already works". *Defense:* our law makes a **discriminating** prediction that NSR does not: NSR's benefit should concentrate on *shallow* attractors (m≈0.5) and vanish on *deep* ones (m→1). Their aggregate Pass@k gains are consistent with that. KG1 tests the depth-dependence directly.
- **Ren & Sutherland, *Learning Dynamics of LLM Finetuning* (ICLR 2025 Oral).** eNTK decomposition and the squeezing effect: negative gradients on unlikely sequences push mass to the already-argmax output. *Threat:* our hydra/pull effect is "squeezing". *Defense:* squeezing predicts mass flowing **into** the argmax. Our case is the inverse: the argmax answer is the *penalized* one, reached through unsampled paths. We use their eNTK lens (per-path gradient inner products) as the measurement instrument and cite it as such.
- **Song et al., *Outcome-based Exploration for LLM Reasoning* (2025).** Answer-level UCB and batch-repetition penalties, **with the final answer masked so that the gradient flows only through π(y|x)**. *Threat:* "answer-level signal for RLVR exists". *Defense:* their gradient is path-level by design, so our law predicts it inherits the pull. In a 16/16 group, their batch penalty is constant across samples, which gives zero advantage with a mean baseline. ARMD sends the gradient *through the answer readout*, which is exactly the channel they mask. This is a clean, testable disagreement, and their method becomes a KG2 baseline.
- **Zhou et al., *Reinforcing General Reasoning without Verifiers* (VeriFree, ICLR 2026).** Maximizes π(y\*|x,z), the probability of the reference answer given the reasoning, so it has an answer-readout gradient term. *Threat:* "ARMD = negative VeriFree". *Defense:*
  - VeriFree needs the gold answer and *raises* it. That invites answer-swapping (writing gold after a wrong derivation), and it says nothing about the pull.
  - ARMD uses only "a\* is wrong", so it applies to code (tests) and proofs (Lean), where no single reference answer exists. Its readout positions are *early prefixes*, which target where the commitment forms.
  - VeriFree-gold becomes a KG1 arm, with an answer-swap metric.
- **Critique-GRPO / UFO / NuRL / RRR / Feedback Friction.** Inference- or context-side feedback. ARMD never puts the rejection in the context; it edits weights through a readout. Our law *explains* their reported weakness (the ~7% indicative-critique success, the "feedback resistance" plateau) as the same gravity well.
- **Lanham et al. 2023 (early answering), Thought Anchors 2025.** These are readout/forcing as *measurement tools*. We use the readout as an *optimization channel*.

**Kill attempts on the idea itself:**
1. *"The readout is a different distribution, so editing it may not change free generation."* This is the main risk. It becomes the measured propagation coefficient, KILL K2.
2. *"Lowering q(a\*) just bans the string."* Lexical-ban control arm, plus twin transfer on MATH-P-Simple, where the gold and wrong answers are *different numbers*. KILL K3.
3. *"Mass flows to the next wrong attractor."* Escape is reported in three parts: gold, new wrong, and answer-swap. Unlocks are counted only for verified, swap-free traces.
4. *"Qwen2.5-Math is contaminated on MATH."* The edit is evaluated on MATH-P-Simple twins (new answers by construction, eval-only), and KG2 adds a second model family.

### Candidate B — Prior-locked reasoning: on attractor problems the CoT inherits a pre-reasoning answer

- **Claim.** For 0/K attractor problems, the forced-answer readout at t=0 (no CoT) already puts its argmax on a\*, and q_t(a\*) stays flat along the CoT. For solvable problems, q_t(gold) rises mid-CoT. "On problems the model can't solve, the CoT is decorative."
- **Kill-gate.** Forward-only, about 5 min on a T4.
- **Steelman / overlap.** Lanham et al. 2023 (early-answering AOC) is the same instrument. Thought Anchors (2025) does resampling-importance of sentences. MATH-Perturb (ICML 2025) already documents "blindly applying learned solution templates" on hard perturbations, which is a memorization-attractor story. Faithfulness work (Turpin 2023 and others) covers the rest.
- **Why it loses.**
  - (i) It is a diagnosis with no lever: once you know the CoT is decorative, what do you train?
  - (ii) A null result is likely for many problems. The 16 diverse openings in our data suggest the commitment forms *during* the CoT, not at t=0.
  - (iii) It is analysis-paper grade, a poster at best.
  - It costs nothing on top of A's readouts, so **it is folded into KG1 as diagnostic D1**. If it fires strongly, it sharpens A's "where to read out" choice.

### Candidate C — Shortcut reinforcement: RLVR deepens wrong attractors on unsolved problems

- **Claim.** On solved problems, the shortcuts that happen to give the right answer get reinforced ("right for the wrong reason", 2 of 9 cases in our autopsy). This deepens the *same* shortcut's attractor on problems where it is wrong, which explains why Pass@K shrinks under RLVR.
- **Steelman / overlap.**
  - *Outcome-based Exploration* (2025) names and measures the "transfer of diversity degradation" from solved to unsolved problems.
  - Yue et al. 2025 (*Does RL Really Incentivize…*) covers Pass@K shrinkage.
  - Zhu et al. 2025 (PSR collapses diversity) and *Spurious Rewards* (RLVR amplifies pre-existing behaviours) cover the mechanism.
  - *Reasoning or Memorization?* (Wu et al., 2025) shows Qwen2.5 MATH contamination, which poisons any base-vs-RL comparison on MATH.
- **Why it loses.**
  - The headline phenomenon is already published.
  - The specific "shortcut" causal claim needs a counterfactual training run (train with and without shortcut-lucky problems). That cannot be done cleanly in 45 min on 2×T4.
  - Comparisons between public RL checkpoints are confounded by data and recipe.
  - The surviving piece, gradient alignment between positive updates on solved problems and log m\_{a\*} on unsolved ones, becomes a KG2 analysis inside A.

(Also considered and dropped in one line each: **D.** guidance-induced mode collapse in diffusion/flow. It is crowded (the CFG-diversity literature) and has no link to our evidence. **E.** a cross-problem "misconception steering vector": steering-for-accuracy work is crowded, and correct contrasts don't exist on 0/K problems by definition.)

---
## 3. The winner in full

### 3.1 Problem statement (what the field misunderstands)
On hard problems, RLVR stalls on prompts where the policy is **confidently and consistently wrong**. The standard diagnosis is exploration: 0/K groups give zero advantage, so sample more, raise entropy, add answer-novelty bonuses, inject hints or critiques. Our evidence says sampling diversity is already high and useless. **The real obstruction is optimization geometry.** The wrong answer's probability m is a marginal over paths, and every outcome-reward gradient estimator built from sampled paths is an estimator of ∇log m. That gradient's useful component vanishes as m → 1.

### 3.2 Mathematical core

Let π_θ(y|x) be the policy, A(y) the answer map, m_a = π(A=a|x) the answer marginal, and g(y) = ∇_θ log π_θ(y|x).

1. **Marginal identity.** ∇log m_a = E_{y∼π(·|x,A=a)}[g(y)] =: ḡ_a. The score has mean zero, E_π[g] = 0, so m_a ḡ_a + (1−m_a) ḡ_{¬a} = 0, i.e.
   **ḡ_a = −((1−m_a)/m_a) · ḡ_{¬a}.**
2. **Path-level negative update** on K wrong samples (NSR / REINFORCE with r=−1; GRPO+any baseline on a 0/K group reduces to this or to zero): Δθ = −η Σ_i g(y_i), with y_i ∼ π(·|x, A=a\*). To first order, in expectation:
   - E[Δ log(1−m)] = ηK · (m/(1−m)) · ‖ḡ_{a\*}‖² = **ηK · ((1−m)/m) · ‖ḡ_{¬a\*}‖²**.
   - The escape-mass growth rate is linear in the escape mass, so d(1−m)/dt ∝ (1−m)². Starting from 1−m₀, the escape time scales as **1/(1−m₀)**: the semantic gravity well.
3. **SNR.** The K-sample estimator of ∇log m has signal ‖ḡ_a‖² against per-sample energy E_{y|a}‖g‖². Define the answer coherence **ρ_a = ‖ḡ_a‖² / E_{y|a}‖g‖²**. Then:
   - the SNR is about Kρ_a;
   - the "hydra ratio" (answer-mass change ÷ sampled-path log-lik change) is H = Kρ/(1+(K−1)ρ);
   - with surface-diverse long paths and m→1, ρ_a = O(((1−m)/m)²) · ‖ḡ_{¬a}‖²/E‖g‖², which is tiny. **The 16 trajectories die, the answer survives.**
   ρ_a is directly measurable from pairwise inner products of per-path gradients: an unbiased estimate is mean_{i≠j}⟨g_i,g_j⟩ / mean_i‖g_i‖². This is the eNTK instrument of Ren & Sutherland.
4. **Answer readout.** For a prefix y_{<t} of a sampled path, append a fixed forcing string F (`"\n\nTherefore, the final answer is $\boxed{"`) and define q_t(a) = π_θ(tokens(a) ⊕ "}" | x, y_{<t}, F) over the candidate set 𝒜_x (the distinct answers in the bank). This is an explicit, low-dimensional categorical in which a\* typically has non-negligible probability.
5. **ARMD objective** (verifier bit only):
   L = E_{i, t∈T} [ −log(1 − q_t^{(i)}(a\*)) ] + β·KL_ref,
   with readout positions T = {0, ⅓, ⅔} of each path (sentence-snapped).
   - Its gradient is (q/(1−q))·∇log q(a\*), which **grows** as q→1. This is the opposite of the path-level (1−m) factor, the anti-gravity property (the same role as Mei et al.'s escort / NPG, obtained here without an answer-level parameterization).
   - Mirror-descent variant: cross-entropy to q̃(a) ∝ q(a)·exp(−η·1[a=a\*]) over 𝒜_x, whose escape per step is independent of q(a\*).
6. **Propagation coefficient** (the empirical law to establish): α = Δlog(1−m_gen) / Δlog(1−q_readout), measured after the update with free generation. The Oral claim needs α bounded away from 0 *and* the escape not explained by lexical bans (twin transfer).

### 3.3 Pre-registered scientific predictions
- **P1 (pull, mechanistic).** On attractor problems (m̂ ≥ 0.5), the answer-discriminative coherence of path gradients is ≤ 1/5 of that of readout gradients. Coherence = mean cos within (same problem, same answer) minus mean cos across problems.
- **P2 (pull, behavioural).** Under NSR at matched reference-KL, escape on deep attractors (m̂ ≥ 14/16) is ≤ ⅓ of escape on shallow ones (8–11/16). Under ARMD the ratio is ≥ 0.7, i.e. no depth penalty.
- **P3 (escape).** ARMD escape exceeds NSR escape by ≥ 0.20 absolute at matched KL.
- **P4 (concept, not token).** On the eval-only MATH-P-Simple twins of the trained originals, ARMD lowers the twin's modal-wrong share by ≥ 0.10 more than the lexical-ban control.

---
## 4. Kill-Gate 1 — exact protocol (Kaggle 2×T4, < 45 min with vLLM)

### 4.1 Stack
Same Kaggle setup as `attractor_break_kg1` (private kernel, NvidiaTeslaT4 ×2, internet on).
- **Model:** `Qwen/Qwen2.5-Math-1.5B-Instruct`, fp16 (T4 has no bf16), with an fp32 fallback copied from our worker.
- **Generation:** vLLM, one engine per GPU, data-parallel. Pin a vLLM build that supports sm75; the AIMO-1 Kaggle T4 setups ran vLLM with fp16. **Fallback if vLLM fails to install in ≤5 min:** split into KG1a (bank, HF batched, about 35 min) and KG1b (gradients + updates + regen), each < 45 min.
- **Training/gradients:** HF + PEFT LoRA, gradient checkpointing, fp16 autocast with fp32 adapters.
- **Grading:** math_verify, plus exact normalized boxed match (our `grade()`).
- **Prompt:** the system prompt we always used.
- **Sampling:** T=0.6, top-p 0.95, max_new_tokens 1536 (truncation was 0.3–2.9% at 2048).

### 4.2 Data (prep already done on the box)
- `oral_scout_v2/kg1_pairs_clean.json` (sha256 `20e535d2…cfe824a`): **260** MATH-Perturb items whose MATH original was matched by fuzzy ratio ≥85 (median 98.6). Items with `[asy]` are dropped. 152 originals come from MATH train and 108 from MATH test.
- Each record has the original problem, gold answer and solution; the MATH-P-Simple twin and its answer; and the MATH-P-Hard variant and its answer.
- **License compliance:** P-Simple/P-Hard are used *only for evaluation*, as the MATH-Perturb README requires. All weight updates touch MATH originals only.

### 4.3 Pipeline and budget (2×T4)
| Step | What | Cost estimate |
|---|---|---|
| 0 | pip vllm + math-verify; model download | 4–6 min |
| 1 Bank | 260 originals × K=16 (~4,160 rollouts, ~2.9M tok at ~700 mean) | 7–9 min (vLLM, about 3k tok/s/GPU) |
| 1b | Select **𝒜** = pass@16 = 0 and modal-wrong share ≥ 8/16. Expect ~25–40 problems: ~15–20% of L5 are 0/16 for this model, and about half of those are attractors per our REPULSIVE data. Select **𝒞** = 40 solved controls (SHA-ranked). Split 𝒜 in half by SHA into **𝒜_train** (updated) and **𝒜_hold** (never updated; tests within-distribution transfer). Pre-registered minimum: |𝒜| ≥ 16, else KG1 = INCONCLUSIVE (raise K or add P-Hard originals) | — |
| 1c | Base twins: P-Simple twins of 𝒜 × K=16 | ~1 min |
| 2 M1 law | For each problem in 𝒜 plus 20 mixed problems: per-path gradients g_i for 16 paths, and readout gradients ∇log q_t(a\*) at t∈{0,⅓,⅔}. **Sketch** with LoRA-B gradients (fixed random A, r=8, all linear layers, 28 layers ≈ 5.2M dims, an unbiased JL sketch of full-weight gradients). Also log q_t(·) over 𝒜_x (diagnostic **D1**, the Candidate-B commit curve) | ~60 problems × 64 backward ≈ 6 min split over 2 GPUs |
| 3 Updates | 4 arms on 𝒜_train jointly, LoRA r=32 (all linear), AdamW lr 1e-4. Every 5 steps (max 40), measure reference KL on 32 base rollouts from 𝒞 (per-token KL(π_new‖π_base)), then select the checkpoint closest to **ε = 0.01 nats/token**. GPU0: NSR, then LEX. GPU1: ARMD, then VF-gold | ≤ 6 min per arm, ~12 min total |
| 4 Regen | For each arm (base = bank): 𝒜_train ×16, 𝒜_hold ×16, twins(𝒜_train) ×16, 𝒞 ×4. About 4 × 1,100 rollouts ≈ 3M tok | ~8–10 min incl. LoRA merge + engine reload |
| 5 Analysis | CPU, inside the kernel; writes summary.json | 1 min |
| **Total** | | **~38–44 min** (priority if over budget: drop VF-gold first, then 𝒜_hold regen) |

**Arms** (all matched at ε reference-KL):
- **BASE**: no update.
- **NSR**: minimize Σ_i log π(y_i|x)/|y_i| over the 16 wrong paths per 𝒜_train problem (Zhu et al. 2025).
- **LEX**: token unlikelihood −log(1−p) at every position where the a\* string's tokens occur in the 16 paths (lexical-ban control).
- **ARMD**: §3.2 item 5, unlikelihood form, T={0,⅓,⅔}.
- **VF-gold**: maximize log q_t(gold) at the same readout positions (VeriFree-style; it *uses* gold, so it is a competitor and reference, not a GT-free method).

### 4.4 Metrics
- **Escape** = 1 − m_after(a\*) on fresh samples. It is decomposed into gold, new-wrong, and **swap**. A swap is a trace whose last 400 chars before `\boxed` contain the a\* string but whose boxed answer ≠ a\*.
- **Unlock** = ≥1/16 verified-correct, swap-free sample.
- **Twin attractor share**: the share of the twin's base modal-wrong answer, and the twin's accuracy. Also the rate at which the twin outputs the *original's* gold answer (the memorization tell).
- **Collateral**: ΔPass@1 on 𝒞.
- **Law statistics**:
  - coherence (P1);
  - the NSR deep/shallow escape ratio (P2);
  - α (§3.2 item 6);
  - D1: the fraction of 𝒜 with argmax q_0 = a\* (prior-locked) vs solved problems.
- All CIs use 2,000-sample problem-level bootstrap.

### 4.5 PASS / KILL (pre-registered)
**PASS** requires all of the following:
- **G1 (P1):** median over 𝒜 of (readout discriminative coherence ÷ path discriminative coherence) ≥ 5, and path discriminative coherence ≤ 0.02 in ≥ 70% of 𝒜.
- **G2 (P3):** mean escape(ARMD) − escape(NSR) on 𝒜_train ≥ **+0.20**, 95% CI > 0.
- **G3 (P4 + unlocks):** ARMD unlocks ≥ 25% of 𝒜_train and ≥ 2× NSR's unlocks. **And** on P-Simple twins, the drop in modal-wrong share for ARMD exceeds LEX's by ≥ **0.10**, CI > 0. **And** ARMD's swap rate is ≤ 10%.
- **G4:** |ΔPass@1| on 𝒞 ≤ 3 pts for ARMD, with reference-KL matched within ±20% across arms.
- **Bonus (Oral-strength, not required):** P2, the deep/shallow NSR ratio ≤ ⅓ with ARMD ≥ 0.7. Also positive transfer to 𝒜_hold.

**KILL** if any of the following:
- **K1:** the G1 ratio is < 2. Path gradients already see the answer, so there is no pull.
- **K2:** escape(ARMD) − escape(NSR) < 0.10, or α < 0.1. Readout edits don't reach generation.
- **K3:** ARMD's twin effect is within 0.05 of LEX **and** it unlocks < 3 problems, i.e. lexical suppression. In that case the method reduces to a variant of Outcome-based Exploration / UFO.
- **K4:** ARMD collateral is > 5 pts at matched KL.

**Pivot (not Oral):** G1+P2 pass but G2/G3 fail. That is a clean negative-result analysis ("why RLVR can't fix confident errors"), a workshop or poster paper. Stop there.
**VF-gold reading:** if VF-gold beats ARMD on escape but has a swap rate ≥ 2× ARMD's or no twin transfer, that *strengthens* the story (gold readout teaches answer-swapping). If VF-gold beats ARMD cleanly on every metric, the GT-free selling point narrows to code/proof domains, which forces KG2 onto LiveCodeBench.

---
## 5. If KG1 passes — Kill-Gate 2 and the ICML 2027 Oral arc

**KG2** (≤ 3 Kaggle sessions, each < 45 min, or a rented A100 day):
- **Online mini-RLVR.** Qwen2.5-Math-1.5B, LoRA, on the 152 MATH-*train* originals plus DAPO-style train data. Arms: GRPO; GRPO+NSR (W-REINFORCE); GRPO+UCB-Con (Outcome-based Exploration); and **GRPO+ARMD** on 0/K and m̂ ≥ 0.5 groups.
- **Evaluation:** MATH-P-Simple/Hard (eval-only), AIME24/25, AMC23. Report pass@k for k=1…256 and an "attractor census", the histogram of modal-wrong depth over training.
- **Kill if** pass@64 gain over the best baseline is < +3 pts on AIME+AMC pooled, or the census shows no deep-attractor reduction.

**Paper arc:**
1. *Phenomenon.* Surface-diverse, answer-collapsed failures. Repulsive sampling and temperature fail, with our real numbers.
2. *Theory.* The semantic gravitational-pull theorem: the exact identity, the escape-time ODE ∝ 1/(1−m₀), the SNR = Kρ bound, and why answer bonuses applied through masked paths inherit it. This extends Mei et al. 2020 from tabular softmax to path-marginalized answers.
3. *Instrument.* Sketched eNTK coherence and the readout→generation propagation coefficient α, measured across models.
4. *Method.* ARMD, plus its mirror-descent form. It is GT-free and needs only the verifier bit.
5. *Results.*
   - Full RLVR on Qwen2.5-Math-1.5B/7B, Qwen3-1.7B/4B-Base and Llama-3.2-3B. The cross-family runs answer the contamination critique raised by *Reasoning or Memorization?*.
   - Baselines: GRPO, NSR/W-REINFORCE, UCB-Con/batch exploration, NuRL, Critique-GRPO, VeriFree, entropy bonus, Pass@k training.
   - Headline: escape of deep attractors and large-k pass@k without Pass@1 loss.
6. *Beyond math.* LiveCodeBench, where answer = output-signature cluster on held-out inputs and no single gold exists, the natural home for a GT-free readout. Also Lean proofs.
7. *Mechanism.* Where the commitment forms (D1 commit curves, readout position ablation) and whether one problem's ARMD edit fixes its twin, i.e. concept editing.

The Oral pitch in one line: *"RLVR's hardest failures are not unexplored; they are gravity wells in answer space that no path-level gradient can climb. We prove why, measure it, and climb out through the answer readout."*

---
## 6. Literature checks done (exact titles only) and residual risk
Verified by exact-title search today:
- *MATH-Perturb: Benchmarking LLMs' Math Reasoning Abilities against Hard Perturbations* (ICML 2025; data on GitHub; eval-only license)
- *The Surprising Effectiveness of Negative Reinforcement in LLM Reasoning* (NeurIPS 2025)
- *Learning Dynamics of LLM Finetuning* (ICLR 2025 Oral)
- *Outcome-based Exploration for LLM Reasoning* (arXiv 2509.06941)
- *Reinforcing General Reasoning without Verifiers* (ICLR 2026)
- *Thought Anchors: Which LLM Reasoning Steps Matter?* (2025)
- *Reasoning or Memorization? Unreliable Results of Reinforcement Learning Due to Data Contamination* (AAAI 2026)
- *Measuring Faithfulness in Chain-of-Thought Reasoning* (2023)
- *Escaping the Gravitational Pull of Softmax* (NeurIPS 2020 Oral)

Earlier checks in novelty_check.md: Critique-GRPO, UFO, RRR, Feedback Friction, NuRL.

**Residual risk:** under the no-keyword-scraping rule, a 2026 paper on "answer-level / semantic natural policy gradient" or "forced-answer unlikelihood for RLVR" may exist that I could not see. Before KG2, run exact-title checks on any title a team member recognises. The theory half is the most exposed (Mei et al. lineage); the empirical half (α, twin transfer, depth law) is the defensible core.

## 7. Files
- `/workspace/icml_audit/oral_scout_v2/kg1_pairs_clean.json`: 260 matched original/P-Simple/P-Hard triples, with gold answers and original solutions.
- `/workspace/icml_audit/oral_scout_v2/perturb_pairs.json`: all 279, with match scores.
- `/workspace/icml_audit/oral_scout_v2/math_L5_full.json`: 3,628 MATH Level-5 items (train+test).
- `math_perturb_{simple,hard}.jsonl`: raw MATH-Perturb downloads.
- The KG1 kernel is **not yet written or pushed**. It is the next step if approved, reusing `attractor_break_kg1/kernel/run.py`'s worker and grading code.
