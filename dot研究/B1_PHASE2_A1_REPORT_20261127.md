# B1 Phase 2 + A1 report (2026-11-27, 01:20–01:45 EST)

No `cv_reasearch`, frozen dirs, or git were touched. **PID 34620 had already exited when I checked** (`ps -p 34620` came back empty), so it was not touched. Other processes on the M4 (a pytest in another worktree, Chrome, the Monday first-proof sleepers) were left alone.

M4 MPS was used only by my own job, `results/local_runs/b1_a1_20261127/a1_collect.py`. I killed two of my own earlier attempts: the first was too slow under HF `generate`, the second ran out of memory while teacher-forcing. Neither affected anything else.

Files on the box:
- `b1_killgate/phase2_lp.py`
- `b1_killgate/phase2_lp.log` (ε-LP)
- `b1_killgate/phase2_cert.log` (certified-PRM LP)
- `b1_killgate/a1/` (collector and analyzer copies, plus `a1_summary_first2.json`)

On the M4: `~/paper_project/ICML_2027/results/local_runs/b1_a1_20261127/`, containing the rollouts JSONL (all 49 rollouts per problem, with full-vocab log Z_α and top-20 per prefix), the logs, and the analysis.

---
## 0. Verdict up front

**A1 does NOT produce an Oral-grade empirical punchline in its current form.** Three findings, each fatal or near-fatal for the "measured price of exactness" headline:

1. **Certified bounds on real logits are vacuous.** The certified lower bound C*_min is only **5–32 prefix reads**. That is below one decoding pass (T̄ ≈ 416–481). The certified interval for the normaliser 𝒵 spans **10 to 42 orders of magnitude**.
   - This is structural, not a tuning problem. A certified lower bound on C* needs a certified *upper* bound on 𝒵.
   - From black-box reads, that requires reading essentially the whole high-mass region, which costs about C* reads.
   - The user's inequality is correct (Z_{h'} ≤ p(h')^α for α ≥ 1), but on Qwen it is useless: unexpanded early siblings are charged as if their continuations were deterministic.
2. **The non-certified point estimates are enormous.**
   - C* ≈ **10^8 to 10^11.6 distinct prefix reads per exact sample**, at every α in {1.25, 1.5, 2, 4}, even α = 1.25. That is about 10^6–10^9 decoding passes.
   - **But the estimate rests on a heavy-tailed 𝒵̂.** At α = 2 on problem 0, the q_α estimate fell *below* the certified lower bound L.
   - It also rests on a Horvitz–Thompson count from 16 samples. It is an order-of-magnitude estimate, not a theorem-grade number.
   - There is also a **model-critique red flag**. R's oracle cost stays around 10^8–10^12 because caching caps it near T/𝒵^{1/α}, while R's *number of attempts* is 1/𝒵 ≈ 10^9 to 10^45. So "instance-optimal in oracle reads" coexists with an astronomically large non-oracle running time.
   - A reviewer will say the prefix-read model undercounts the true cost. That must be addressed, either with a time lower bound or an explicit disclaimer, before any headline is written.
3. **Q3 and Q4 are both negative.**
   - **Q3.** The ε-bound cannot separate practical samplers from each other. Every practical budget is ≪ C*, so every sampler gets the same floor (point estimate ε* ≈ 0.21–0.25). That floor is only a worst case over *single-subtree neighbours*, not a statement about accuracy on p itself.
   - **Q4.** On real traces, caching saves **nothing** for verifier conditioning: Σ_x I(x) = 5.3333 = 1/pass rate to 4 decimals. Prefix reads were 2,213.6 vs 2,219.7 uncached, a **0.27%** saving.

**Coverage caveat.** A1 covered only **2 MATH-500 problems** (idx 0, level 2; idx 1, level 5). Each problem took 222–266 s on MPS (49 rollouts × 512 tokens plus exact teacher-forced full-vocab stats). Two more problems (idx 2–3) were still running when this report was written; they cannot change the qualitative verdict (§2.5).

**Overall: B1 stays at "solid theory paper, accept band" at best.** The Oral path through A1 does not hold up. Part 1's theory results are clean and add value.

---
## 1. Part 1: exact LP checks (CPU)

### 1.1 ε-fidelity: is the coefficient 2ε tight?
Setup: LP over all adaptive randomized algorithms that are within ε TV on **every** model of {p} ∪ {p^{h⋆}}, with the per-model constraint ||out_m − π_m||₁ ≤ 2ε. Instances: V=2/T=2, V=2/T=3, V=3/T=2, all at α=2. ε ∈ {0.01, 0.05, 0.10}. Solved with HiGHS (floats, ~1e-9). There is no exact dual certificate for this one.

- **Non-root nodes:** min Pr(read h) = **ρ_h − 2ε exactly** on 10 of 11 non-root nodes, at all three ε.
  - Example: T=3, h=(0,1), ρ = 0.0665. The LP gives 0.0465 at ε = 0.01, and 0 once 2ε ≥ ρ.
  - So **the coefficient 2 is tight**; ρ − ε is violated.
- **Exceptions are sharper than 2ε, never weaker:**
  - **Root:** LP = 1 − 1.5ε for V=2 and 1 − (5/3)ε for V=3. Skipping the root means one fixed output law has to be ε-close to *all* |H|+1 targets at once, so the multi-neighbour bound bites harder.
  - **T=3, h=(1,):** at ε = 0.05 the LP is 0.8220 vs ρ − 2ε = 0.8201, because descendant neighbours add constraints.
- **Theorem statement:** Pr(read h) ≥ ρ_h − 2ε, and the constant 2 is attained. The exact optimum is the multi-neighbour LP value.

**Inverse problem, ε*(B) at an expected budget B of total reads:**

| instance | B = 0.9 C* | B = 0.75 C* | B = 0.5 C* |
|---|---|---|---|
| V2 T2: LP ε* / closed form / ratio | 0.0538 / 0.0358 / 1.50 | 0.1344 / 0.0896 / 1.50 | 0.3082 / 0.1974 / 1.56 |
| V2 T3 | 0.0482 / 0.0260 / 1.86 | 0.1307 / 0.0702 / 1.86 | 0.2918 / 0.1698 / 1.72 |
| V3 T2 | 0.0507 / 0.0317 / 1.60 | 0.1389 / 0.0880 / 1.58 | 0.2972 / 0.1935 / 1.54 |

The closed form ε solves Σ_h (ρ_h − 2ε)_+ = B. It **is a valid lower bound but is loose by a factor of 1.5–1.86**. The per-node relaxations cannot all be realised at once by one algorithm, so the true ε*(B) has no simple closed form. Stating the closed form as "the" ε*(B) would be wrong; it is a lower bound.

### 1.2 Certified PRM: I_cert(h)
**Setup.** For every internal g, a public certificate [l_g, u_g] ∋ W(g), the pass probability from g. The class is every instance consistent with all certificates, with the ⊥ convention.

**Statement.** Write a = p(h)W(h) and M = Z_V − a. Then

  b_hi = min( p(h), min_{g ⪯ h} [ a + p(g)(u_g − W(g)) ] ),  and  **I_cert(h) = max(a, b_hi) / (M + max(a, b_hi))**.

**Proof sketch.**
- A neighbour that changes only S_h moves W(g) by (b − a)/p(g) at every g ⪯ h, including g = h, and nowhere else.
- So b ≤ b_hi is exactly the feasibility condition.
- A disjoint-support (⋆) neighbour with pass-mass b gives TV = max(a, b)/(M + max(a, b)).
- Apply Lemma 2 (common-part bound) and take the sup over feasible b.

**Limits.**
- Exact PRM (u = W) gives b_hi = a, so I = a/Z_V = π(h), matching the earlier exact-PRM result.
- Vacuous certificates (u = 1) give back the no-PRM I(h).

**LP check** (depth-2 binary tree, V = 0100, widths |u − W| ∈ {0, 1/10, 1/4, 1}): **min Pr(read h) = I_cert(h) exactly** for all 3 nodes at all 4 widths. Exact rational duals certify these finite-class LP optima.
- Example, h=(1,): 0 → 0.0909 → 0.2 → 0.5 as the width grows. The no-PRM value is 0.5.

**Caveats.**
- (i) This covers prefix reads only. A root certificate with l > 0 *is* the promise from Phase 1, so the unique-passer loophole for **leaf verifier calls** can come back. That case was not checked.
- (ii) Tightness is shown in a finite class only.

---
## 2. Part 2: A1 on Qwen2.5-Math-1.5B × MATH-500 (M4 MPS)

### 2.1 Protocol
- p is the model's fp32 log-softmax of bf16-weight logits; that is the object the bounds certify.
- Per problem, 49 rollouts with T = 512 and EOS → padding (pad reads are priced 0):
  - 16 samples from p (temperature 1, no top-k/p);
  - 8 samples from q_α (temperature 1/α) for each α;
  - 1 greedy rollout.
- One exact teacher-forced pass per rollout stores, at every prefix: log p(chosen), log Z_α for all four α (full 151,936-token vocab), and the top-20.
- The trie merges shared prefixes: about 22k internal nodes per problem.
- Correctness uses a simple `\boxed{}` string match. This is coarse; Math-Verify is not installed on the M4.

### 2.2 What each number is (stated precisely)
1. **Certified bounds** are deterministic (up to fp32 rounding, with 1e-5 relative slack). They come from branch-and-bound over the trie:
   - U(g) = p(g)^α (Z_α(g) − Σ_{expanded v} p(v|g)^α) + Σ_v U(gv);
   - L is the sum of observed complete leaves of p(x)^α;
   - this gives L ≤ 𝒵 ≤ U, and per node, out_lo(h) ≤ M_h ≤ out_up(h).
   - **C*_min = Σ_{trie nodes} p(h)^α/(out_up(h) + p(h)^α), plus top-20 unexpanded siblings with M ≤ U. It is a valid lower bound on the full-tree C*** (unvisited prefixes contribute ≥ 0).
   - **No useful certified upper bound exists.** The best certified one is about T·U_d/L.
2. **"statLB" and "statUB"** are Horvitz–Thompson estimates from the 16 p-samples:
   - statLB is **unbiased** for Σ_h p^α/(U + p^α), which is a rigorous lower bound on C*;
   - statUB is unbiased for Σ_h min(1, p^α/L), which is a rigorous upper bound on C*;
   - this gives a statistically valid interval, though wide.
3. **"mid"** is the HT estimate of Σ_h min(1, p^α/𝒵_c) with 𝒵_c = max(𝒵̂_{q_α}, L), where 𝒵̂ = mean over q_α samples of ∏ Z_α is unbiased for 𝒵.
   - By the 2× sandwich, C* ∈ [mid/2, mid] *if 𝒵̂ = 𝒵*.
   - It is **consistent but not unbiased**, because 1/𝒵̂ is biased and 𝒵̂ is heavy-tailed. It is a point estimate only.
4. **A finite-sample sum over the observed subtree is never the full-tree C*.** Only item 1 is a certified lower bound, and item 2's statLB/statUB are unbiased estimates of rigorous bounds.

### 2.3 Numbers (log10 unless noted)

| problem | α | 𝒵 certified [L, U] | 𝒵̂ (q_α) | C*_min certified (reads) | statLB | **mid (point)** | statUB | T̄ |
|---|---|---|---|---|---|---|---|---|
| 0 (L2) | 1.25 | [−10.67, −0.65] | −8.95 | **4.9** | 1.03 | **8.07** | 9.45 | 416 |
| 0 | 1.5 | [−12.81, −1.21] | −12.11 | 6.3 | 0.92 | 8.80 | 9.32 | |
| 0 | 2 | [−17.07, −2.20] | −18.20 (**below L**) | 8.8 | 0.92 | 9.24 | 9.24 | |
| 0 | 4 | [−34.15, −5.52] | −32.04 | 13.1 | 1.04 | 8.26 | 9.19 | |
| 1 (L5) | 1.25 | [−14.75, −0.61] | −8.68 | 14.7 | 1.62 | 8.18 | 12.81 | 481 |
| 1 | 1.5 | [−17.73, −1.14] | −12.52 | 18.7 | 1.58 | 9.45 | 12.65 | |
| 1 | 2 | [−23.66, −2.10] | −21.24 | 25.1 | 1.60 | 11.21 | 12.53 | |
| 1 | 4 | [−47.34, −5.25] | −44.65 | 31.7 | 1.60 | 11.59 | 12.38 | |

**Reading the table.**
- The certified lower bound is **far below even the trivial bound** C* ≥ E_π[length] (the expected number of non-pad prefixes, about hundreds).
- The statistically rigorous interval spans about 8–11 orders of magnitude.
- The point estimate says exact p^α costs **10^8–10^11.6 distinct prefix reads** per sample, i.e. **10^6–10^9 decoding passes**.
- The cost grows with α only weakly, while 1/𝒵 grows from 10^9 to 10^45. Caching caps the distinct-prefix count near Σ_d #{h : p(h) ≥ 𝒵^{1/α}}.

### 2.4 Answers to the four A1 questions
1. **The exact price C*(α).**
   - Point estimate: 10^8–10^11.6 reads. Even at α = 1.25 it is about 10^8.
   - Certified: only ≥ 5–32 reads, which is vacuous.
   - The honest claim available is "the statistical estimate is around 10^8–10^12, and certification from black-box reads is impossible at this scale". That impossibility follows from what certification needs: an upper bound on 𝒵.
2. **Where the price sits along the trace.**
   - The certified mass is entirely in the first 20 tokens (4.1 of 4.1 and 12.3 of 12.3 on problem 0), but that only reflects where certification works.
   - The estimated C* mass sits **in the middle of the trace, not at the start**. Depth quantiles of the HT mass (1% / 10% / 50% / 90%):
     - problem 0, α = 4: 3 / 7 / 21 / 103;
     - problem 0, α = 1.25: 3 / 8 / 71 / 132;
     - problem 1, α = 4: 5 / 39 / 157 / 198.
   - So the first ~10 tokens hold about 10% of the price, and the median sits at token 20–160. This is "early-to-middle branching", not "first 20 tokens".
3. **Does the fidelity bound separate samplers? No.**
   - Point estimate with ρ̃ = ½ min(1, p^α/𝒵_c): ε* ≈ 0.25 at B = T̄, 16·T̄ and 256·T̄, and 0.21–0.25 at B = 4096·T̄ (about 1.7–2M reads).
   - 0.25 is the ceiling of the ½-sandwich surrogate; with the upper surrogate the floor would approach 0.5.
   - So "at B = 16 rollouts, any sampler targeting exact p^α has worst-case TV ≥ ~0.25" holds as a **point estimate, not certified**.
   - It holds **uniformly over the instance and its single-subtree neighbours**, not on p itself. Power-SMC can be accurate on p and fail only on contrived neighbours.
   - Every practical budget sits ≪ C*, so every sampler gets the same floor. There is **no separation between Power-SMC, MH and Best-of-N**.
4. **Verifier conditioning p·1[V].**
   - Problem 0: pass rate 3/16 = 0.1875 → Σ_x I(x) = **5.3333 = 1/pass rate exactly** (max sampled p(x) = e^−62; greedy p(x) = e^−43, and greedy was wrong).
   - Prefix reads: lower bound 2,213.6 vs T̄/Z = 2,219.7 uncached, a **0.27% caching saving**.
   - Problem 1: pass rate 0 (level 5). The exact target is ⊥, which no feasible algorithm can certify.
   - Conclusion: no heavy failing modes exist at the sequence level. Each trace has tiny probability, so caching never helps. The Phase-1 "heavy failing leaf" effect is purely theoretical for long-form reasoning.

### 2.5 Why more problems would not change the verdict
- Certification failure is structural. The ratio U/L is 10^10–10^42 because every unexpanded early sibling is charged p(h')^α.
- Q3 needs budgets comparable to C*, and every practical budget is 6+ orders of magnitude smaller.
- Q4 needs p(x) ≳ pass rate for some failing x, which is impossible for 400-token traces.
- More problems would only tighten the point estimate of C*, which is already "astronomical".

---
## 3. What this means for B1 (brutally honest)
- **The theory (Phase 1 plus §1 here) is sound and clean.** It has the exact constant-1 optimality, a tight 2ε robustness constant, the I_cert formula with its LP check, and the impossibility result for uncertified PRMs.
- **A1 in its proposed form cannot deliver the Oral number.**
  - The only certifiable statements are vacuous.
  - The estimable statement ("exact p^α costs 10^8–10^12 reads") is unsurprising to a reviewer: everyone already believes exact power sampling is infeasible (Karan & Du; Power-SMC both say so).
  - The estimate also cannot rank practical samplers.
- **New threat exposed by A1.** R's oracle cost (≈ C*, 10^8–10^12) and R's compute (≈ 1/𝒵 attempts, up to 10^45) differ by up to 30+ orders of magnitude. "Instance-optimal in oracle reads" will be attacked as the wrong cost model unless we prove a matching lower bound on non-oracle work, or state the model's scope prominently.
- **If B1 continues**, the defensible framing is a theory paper:
  - "the oracle price of exact tilted sampling: exact optimal algorithms, tight robustness constants, and why certification and uncertified guidance cannot help";
  - with A1 used only as an illustration that the price is astronomical and uncertifiable.
  - Score band about 2.67–3.33. An Oral looks unlikely (my estimate: ≤ 5–10%).
- **Recommended next decision for the user:** accept B1 as a solid theory submission with modest empirics, or stop here and pick a direction with a measurable, surprising empirical effect. I would not spend more GPU time on A1.
