# ORAL PIVOT SCOUT — 2026-11-27 (written ~01:58 EST)

Scope: CPU only. No new GPU jobs were launched. The only M4 work was read-only checks and a CPU analysis of an existing bank. Literature searches used exact titles only: "A* Sampling", "The OS* Algorithm: a Joint Approach to Exact Optimization and Sampling", "Grammar-Aligned Decoding", "Fast Controlled Generation from Language Models with Adaptive Weighted Rejection Sampling", and "Constrained Adaptive Rejection Sampling".

## 0. M4 housekeeping (read-only)

- At 01:55 EST the leftover collector PID 95329 (`a1_collect.py 20 2`) had **not exited**:
  - It is inside problem 4, with an elapsed time of 15 min, at nice'd 13% CPU.
  - Its 9-minute deadline is checked only *between* problems. So it will print "deadline hit" and exit after problem 4 finishes, and should not start another problem.
  - `a1_rollouts.jsonl` still has 4 rows. Problems 2 and 3 each have p-pass 0.312.
- I did **not** kill it, per the "only check" rule.
- PID 34620 no longer exists.
- A different job, `run.py` (PID 6114, aidemo env, about 241% CPU, started about 01:49 EST), is now running. This leftover collector competes with it for MPS for a few minutes.
- **Parent decision:** let it finish (recommended, a few minutes), or SIGTERM 95329. It is our own process and nothing is lost except a partial problem 4.

## 1. Task 1 — A* / Poisson best-first sampling seals Threat #1

### Script and log

`b1_killgate/verify_astar_b1.py` → `verify_astar_b1.log`.

### Algorithm (lazy Poisson best-first)

- **Envelope.** Requires λ(h) ≥ Σ_v λ(hv), i.e. a superharmonic envelope.
  - Power: λ(h) = p(h)^α. This is superharmonic because Σ_v p(v|h)^α ≤ 1.
  - Certified PRM: λ(h) = p(h)·u_h with consistent certificates u_h ≥ Σ_v p(v|h)u_hv.
- **Exponential race.** Each activated node h carries one residual Exp clock. Its rate is the λ-mass of its *non-activated* children.
  - Clocks are invalidated with version counters and redrawn at the current time. This is valid by memorylessness.
  - Popping the heap is an arrival at a new node. It then descends by thinning: λ(hv)/λ(h).
  - At a leaf it accepts with probability target/λ.
  - An empty heap means ⊥ ("no solution").
- **Equivalence to rejection.** It is a Poisson-process coupling of cached uniform-first rejection R. Splitting plus memorylessness means rejections on cached nodes are never simulated.
  - The transcript of *distinct* reads therefore has exactly R's law.
  - So Pr(read h) = λ/(λ+M_h). This equals ρ_h for power and I_cert for certified PRM, with constant 1.
- **Time.** Pops ≤ reads + calls + 1. Non-oracle time is O(R·(|V| + log R)). The |V| term comes from re-summing non-activated children and could become O(log|V|) with a Fenwick tree. There is **no 1/𝒵 term anywhere**.

### Verification (all PASS)

**Power, V ∈ {2,3}, T=3, α ∈ {2,4}, 40k runs per case:**
- TV(output, π) is within Monte Carlo noise in 8/8 cases.
- Read frequency matches ρ_h within ≤ 2.25σ.
- E[reads] = C*: 3.240 vs 3.240; 5.250 vs 5.256; 5.985 vs 5.982.
- 0 runs violated pops ≤ reads+1.

**Certified PRM, δ-inflated consistent certificates, δ ∈ {0, 0.2, 0.5, 1}:**
- TV is within noise.
- Read and call frequencies match λ/(λ+M) within ≤ 3.02σ. That is the maximum over about 60 node-statistics, so it is expected.
- max|λ/(λ+M) − I_cert| = 5.6e-17, i.e. constant 1.
- Total cost, PRM vs no PRM: 5.000 vs 8.346; 7.145 vs 10.242; 5.181 vs 5.460; 10.389 vs 11.768.

**Deep instances: rejection-attempt blow-up vs best-first:**

| V | T | α | R attempts 1/𝒵 | exact C* | best-first reads | pops |
|---|---|---|---|---|---|---|
| 4 | 8 | 2 | 437 | 34.4 | 35.8 | 19.5 |
| 4 | 8 | 4 | 3.95e6 | 52.4 | 52.0 | 42.8 |
| 3 | 12 | 4 | 2.1e7 | 112.1 | 113.9 | 73.8 |
| 6 | 7 | 4 | 2.8e8 | 116.5 | 116.9 | 107.9 |

### Verdict

**Threat #1 (the 1/𝒵 attempt explosion) is sealed.** The optimal *read* count is now achieved with near-linear *total* compute.

### Caveats

1. With *inconsistent* certificates (real PRMs), the envelope is invalid. You must first tighten to ū_h = min(u_h, Σ_v p(v|h)ū_hv), and that requires reading children. Constant 1 is **not** claimed with respect to the raw I_cert in this case.
2. This rescues the cost model. It does **not** rescue practicality: on real models C* itself is astronomically large. A1 showed 𝒵 ≈ e^-40 or less.
3. Rates as small as p^α ≈ 1e-60 need log-domain clocks. That is an engineering issue, not a theoretical one.

### Novelty verdict (honest)

- **Maddison, Tarlow, Minka, "A* Sampling" (NeurIPS 2014).** Continuous, Gumbel-process based. It evaluates o(x) at complete points (no prefix oracle) and proves no lower bound. Its efficiency claims are empirical, versus adaptive rejection sampling.
- **OS* (Dymetman et al. 2012).** Adaptive refinement of an upper bound q ≥ p plus A*-style search. Discrete/HMM settings. No lower bound or instance optimality.
- **Constrained Adaptive Rejection Sampling (CARS)** (arXiv 2510.01902; **ICML 2026 poster**; PMLR v306). Exact rejection sampling over a trie that subtracts discovered invalid-prefix mass. This is **algorithmically our certified-PRM/⊥ setting with 0/1 certificates learned online**. It claims "monotonically improving" acceptance; from the abstract and method text, I see **no optimality lower bound**.
- Also close: ASAp ("Grammar-Aligned Decoding", NeurIPS 2024; converges asymptotically, not exact per sample) and AWRS (COLM 2025; minimizes constraint evaluations and produces SMC weights; a different cost axis).
- **Conclusion.**
  - The *algorithm* is not novel. It is folklore exponential-race / A* / OS* / CARS.
  - What still looks new: the **instance-optimal lower bound in prefix reads (constant 1, all price vectors, all adaptive and randomized exact algorithms)**, the 2× sandwich, the ε-fidelity floor, and the I_cert formula.
  - Unverified: whether the CARS paper body or a follow-up proves optimality. I did not read the full PDF. That is a 10-minute check and must happen before any submission.
  - Reviewers will frame B1 as "a lower bound showing CARS / rejection-with-caching is optimal". That is a good theory paper, not an Oral headline.

## 2. Task 2 — Oral-gap scout

The bottleneck decomposition for test-time sampling on reasoning tasks:
- (i) **coverage**: does any sample hit a correct answer?
- (ii) **selection**: pick it without a verifier;
- (iii) **allocation**: where to spend tokens, across problems, depths, and restarts.

Each candidate below attacks one of these.

### C1 — Answer-level without-replacement ("never sample the same wrong answer twice") via early-commitment probes. Bottleneck: coverage.

1. **What it could do.**
   - Successive answer-level WOR dominates IID pass@k (inclusion-probability dominance).
   - With a probe predicting the final answer mid-trace, duplicate traces are aborted early.
   - It also cuts zero-advantage GRPO groups.
   - Theory hook: exact answer-WOR is the verifier-conditioning p·1[ans∉S]. By B1, uncertified probes cannot reduce *exact* cost, so any win is approximate and governed by our ε-floor.
2. **Why it would fail.** Wrong answers may be diverse rather than duplicated. Probes may not predict answers early. The space is crowded: DeepConf, ESC, DAPO dynamic sampling, QuasiMoTTo.
3. **If it worked.** A plug-in for GRPO rollouts and best-of-N.
4. **Core bottleneck?** Only partly. It reallocates away from duplicates and does nothing when p(correct) is tiny.

**Already killed this session on existing data (CPU-only, 0 GPU):**
- Data: `e1p-20261125/iid_F2.jsonl`, 64 MATH-500 problems × 32 IID samples, Qwen-family ~1.5B per the project logs (the exact model string is ambiguous in the logs). Mean pass 0.616. 15 problems all-right, 13 all-wrong, 36 mixed.
- **Upper bound with free abort**, real answers, capped traces counted as distinct: ideal AWOR gain is −0.1 / +0.8 / +0.8 / +0.4 pp at k = 1/2/4/8.
- Only 24% of wrong samples duplicate another wrong answer. 8/64 problems have a dominant wrong answer with ≥25% mass.
- If all capped/no-answer traces are merged into one class, the gain is 2.8 / 5.5 / 3.2 pp at k = 2/4/8. That gain is almost entirely "abort rambling or capped traces", which is DeepConf / early-termination territory.
- Expected zero-advantage group fraction is 0.62 (n=8) and 0.54 (n=16). That is real waste, but AWOR barely touches it, because most of it comes from all-right and all-wrong problems.
- **Verdict: KILL**. The answer-WOR headroom is ≤ 1 pp, far below the ≥ 5 pp gate, and that is with an *oracle* probe.

### C2 — Branch-or-restart law (prefix martingale). Bottleneck: allocation across depth.

1. **What it could do.** A theorem (Jensen): any non-adaptive forking scheme is at most IID per token, since E[(1−W_d)^k] ≥ (1−E W_d)^k. Adaptive restart after a verified failure could win when W_d jumps at identifiable "decision points".
2. **Why it would fail.** Archived evidence is already negative:
   - restart midpoint efficiency of 0.54–0.75× fresh;
   - the fixed cutoff tied IID in 7/7 cells;
   - reused late prefixes repeat the wrong answer 24–62% of the time;
   - the only positive result is +5.1 pp on 16 BRUMO problems, with a CI that includes small effects and does not transfer (1/12 vs 1/12 on M4 Qwen).
3. **If it worked.** An optimal-restart-depth law. But the Jensen theorem is near-folklore, and Thought Anchors already covers it.
4. **Core bottleneck?** No. It is at best a constant-factor token saving on mixed problems. **Oral ≈ 2–4%.**

### C3 — Exact constrained generation at optimal cost: B1+A* moved to the regime where exactness is *affordable*. Bottleneck: fidelity/cost of conditioning.

1. **What it could do.**
   - Use constraints with moderate P(C) (≈1e-3–0.3): grammar/JSON, a length budget ("finish within B tokens"), integer-boxed format. Unlike p^α with 𝒵 ≈ e^-40, these are affordable.
   - There, the best-first sampler (≡ CARS when certificates are 0/1) is exact and **provably instance-optimal in forward passes** (B1 lower bound plus our A* result).
   - The ε-floor bounds every approximate method (ASAp, GCD, AWRS-SMC at finite particles).
   - Falsifiable claim: the measured cost on a real LLM equals Σ I_cert, and no exact method uses fewer forward passes.
2. **Why it would fail.**
   - CARS (ICML 2026) already has the algorithm and the empirical wins. Our contribution would be "CARS is optimal", which is a theory add-on.
   - GAD/ASAp already showed that GCD is biased.
   - The "dramatic empirical win" is missing: optimality says *nothing beats it*, not that it beats CARS.
3. **If it worked.** The length-budget variant is the most interesting: exact sampling of p(·|len ≤ B) vs budget forcing (s1-style truncation). If exact budget-conditioning beats truncation in accuracy at matched tokens, that is a new, practical result with theory behind it.
4. **Core bottleneck?** It fully solves the *cost-of-exactness* question (a closed theory) but not reasoning accuracy. **Oral ≈ 5–8%; Spotlight/poster ≈ 40–55%.**

### Head-to-head

| Candidate | Theorem sharpness | Empirical drama | Falsifiability | Feasibility on M4/Kaggle | Prior-art risk | Oral prob. | Accept prob. |
|---|---|---|---|---|---|---|---|
| B1 + A* (pure theory, power/PRM) | High (constant-1, LP-certified) | None (C* astronomical on real models) | High (exact checks) | Done | Medium (OS*/CARS algorithmic overlap) | 4–8% | 40–55% |
| C1 answer-WOR | Medium | **Killed**: ≤ 1 pp headroom | High | Done (CPU) | High | <2% | — |
| C2 branch/restart | Low–medium (Jensen is folklore) | Negative so far | High | High | High | 2–4% | 15–25% |
| C3 exact constrained gen (B1+A* repositioned) | High | Low–medium (only if budget-conditioning beats truncation) | High | High (short outputs) | **High (CARS, ICML 2026)** | 5–8% | 40–55% |

The parent/user earlier estimated B1+A* at 10–15% Oral. My evidence-based estimate is lower (4–8%), because CARS now occupies the algorithmic ground and the real-model cost is astronomical for power targets.

### Recommendation (highest conviction): C3, framed as B1+A* plus a length-budget test. It is also the paper B1 becomes anyway.

Rationale: it is the only option where (a) the theory is finished and certified, (b) there is a regime with real-model experiments, and (c) one cheap test could add empirical drama. If that test fails, submit B1/C3 as a solid theory paper (poster/spotlight odds) and stop chasing an Oral on this line.

### < 15-minute Kill-Gate design for C3 (NOT run)

**Gate 0: novelty (CPU, ~5 min).**
- Read the CARS PDF (arXiv 2510.01902v2): its theorems section and appendix.
- KILL the theory novelty if CARS or a follow-up proves a lower bound or optimality in LM forward passes or prefix reads.
- Also confirm CARS caches LM reads across draws. If it doesn't, our sampler strictly beats it in reads: an easy empirical win.

**Gate 1: budget-conditioning value (GPU ≤ 9 min, M4 only when `run.py` / other MPS jobs are idle).**
- Setup:
  - Model: Qwen2.5-Math-1.5B. Problems: 12 MATH-500 dev problems (levels 3–5), excluding problems already used.
  - Budget B = 192 tokens, so P(finish ≤ B) is about 0.05–0.3 given the mean length of about 455.
- Arms:
  - (a) exact p(·|len ≤ B, boxed) via best-first with the dead-prefix certificate "len > B without EOS";
  - (b) budget forcing: truncate at B and append "Final answer: \boxed{";
  - (c) IID unconstrained at the same total token spend.
- Metrics:
  - accuracy per arm at matched total generated tokens;
  - forward passes for (a) vs naive rejection;
  - whether (a)'s measured reads ≈ Σ Î_cert. Use leave-one-out estimates of M_h from the same run's trie, a consistency check rather than a proof.
- Decision rule:
  - **PASS** if (a) beats (b) by ≥ 5 pp accuracy at matched tokens on ≥ 8/12 problems, or in aggregate with a bootstrap CI excluding 0.
  - **KILL the Oral angle** if (a) ≤ (b) + 2 pp, or if P(C) < 0.02. Then exactness is unaffordable and/or worthless, and the line becomes a theory-only submission.

**Gate 2 (CPU, 1 min):** check that the A* sampler's empirical read law on the real-model trie matches its prediction. Kill if it is off by more than 3σ, which would indicate an implementation or float issue.

Prior for Gate 1 (my honest guess): ~30% PASS. Budget forcing is a strong baseline, and short correct solutions may be systematically different (easy-problem selection).

## 3. Bottom line

- Threat #1 is dead (a clean win).
- B1's novelty now rests only on the lower bound, because the algorithm is CARS/OS*-style.
- None of the three scouted problems, nor B1+A*, is a credible ≥15% Oral today:
  - C1 died on existing data (≤ 1 pp headroom);
  - C2 is evidence-negative;
  - C3/B1 is a strong theory paper whose Oral chance depends on one cheap, untested budget-conditioning gate.
- A genuine Oral probably needs a different, empirically dramatic problem: e.g. RLVR sample efficiency (zero-advantage waste is 54–62% of groups here). This scout did not find a theorem-backed attack on that which isn't already crowded (DAPO, QuasiMoTTo).
