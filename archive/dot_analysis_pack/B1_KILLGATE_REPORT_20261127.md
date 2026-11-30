# B1 Kill-Gate Report: "The Price of Exact Tilted Sampling"
Written 2026-11-27, about 01:20 EST. CPU only: **no GPU runs; nothing touched in `cv_reasearch`, the frozen diffusion dirs, PID 34620, or git.**
Web lookups were exact-title only: Yin et al. (arXiv 2411.00841), and Block & Polyanskiy, "The Sample Complexity of Approximate Rejection Sampling with Applications to Smoothed Online Learning". For the collision-scale paper I used our local mirror `landscape/mirrors/KegWkHURAG.txt`.

Files
- `b1_killgate/check_b1_verifier_and_adaptive.py`: main exact checker. Output is in `b1_killgate/check_output.log`; it runs in about 3 s.
- `b1_killgate/probe_extra.py` with `probe_extra.log`: verifier class under a promise (the loophole), and the per-node LP for the ⋆-free class.
- `b1_killgate/probe_bottom.py` with `probe_bottom.log`: verifier class closed under the all-fail model (the fix).
- The checker builds on `checks/check_exact_power_readprob.py` and uses the same definitions (ρ_h, p^{h⋆}).

---
## 0. Verdict

**NARROW / CONDITIONAL PASS for the core theorem. FAIL for two of the corollaries as pitched.**

| Gate item | Result |
|---|---|
| Adaptive, randomized lower bound for **power sampling** p^α (α ≥ 1) | **PASS.** The proof is complete (§1). I checked every loophole I could construct. The LP over *all* adaptive randomized algorithms equals Σ_h ρ_h, certified by exact rational duals, on 6 instances and 33 objectives (total cost, each single node, random prices). |
| Does cached rejection R achieve I(h) at every prefix simultaneously? | **Yes, with constant exactly 1, not 2×.** Pr(R reads h) = ρ_h was computed exactly (not by MC) on 120 (model, α, prefix) units. So R is optimal for *every* additive price vector at once. |
| Verifier conditioning p·1[V] (no PRM) | **PASS only after fixing the class. The LP found a real loophole.** Under the natural promise "pass mass > 0", plain rejection is **strictly suboptimal**: the exact optimum is 2.19 verifier calls against 2.36 for rejection, when one leaf is the only passing one. If the class also contains the all-fail model (output ⊥ when Z = 0), rejection plus a ⊥ fallback is exactly optimal: the LP matches with exact certificates on 5 + 5 instances. |
| "No PRM ⇒ Θ(1/pass-rate)" | **FAIL as a universal statement.** The exact cost is Σ_x I(x). It is Θ(1/Z) only when the failing mass is spread out. With one heavy failing leaf, caching makes the cost O(1): Σ I = 1.98 at Z = 1/50. |
| "Exact/noisy PRM ⇒ Σ I(h)" | **FAIL / degenerate.** With an exact PRM, I(h) = π(h), so the price is T reads, the same as plain decoding (trivial). With an uncertified noisy PRM, the PRM can be arbitrary across the class, so I(h) is *identical* to the no-PRM bound: uncertified guidance can never lower the exact price on any instance. Only the certified-error regime is non-trivial, and that is open. |
| Fixed-budget fidelity corollary | Proved on paper (§1.6): Pr_p(read h) ≥ ρ_h − 2ε. **Not LP-verified** in this sprint. |
| Novelty: reduces to Yin et al.? | **No** (§3). Yin's lower bound is over a restricted family of rejection algorithms, with tokenwise target conditionals given for free. Those conditionals are exactly the expensive object here. |
| Novelty: reduces to collision-scale? | **No** (§3). That is a different oracle (samples only) and a different target (answer-level q_k). Its lower bound ("observe the output k times") is *false* in our model. |
| Novelty: is it "folklore / a two-line argument"? | **This attack partly succeeds.** Lemma 1 is the standard "an algorithm can't depend on what it never looked at" adversary argument, and the read probability of R is a geometric first-event calculation. The theorem is **not a corollary of Yin or collision-scale**, but it **is short**. For an Oral, the paper would have to rest on the real-model magnitude of C*, not on proof depth. |

Bottom line: by the gate's literal criteria, (1) the adaptive proof has no loopholes once the class is stated correctly, and it matches the exact LP, and (2) the reduction attacks fail. So **B1-core passes**. What did not survive is the verifier/PRM storyline as pitched in `ORAL_GAP_AUDIT`. The promise loophole, the non-universal Θ(1/Z), and the degenerate PRM claim must be rewritten before anything is drafted. The real remaining risk is not correctness or reduction. It is "**short theorem, so what?**", which only measurement can answer: A1, C* on Qwen2.5-Math × MATH-500.

---
## 1. Formal model and complete proof

### 1.1 Model
- **Tree.** Finite alphabet Σ with |Σ| ≥ 2, and horizon T (fixed-length padding convention). Internal prefixes are H = ∪_{d<T} Σ^d. Leaves are L = Σ^T. S_h = {g : h ⪯ g} is the subtree of h.
- **Instance.**
  - Power: a model p assigns a distribution p(·|h) ∈ Δ(Σ) to every h ∈ H.
  - Verifier: an instance is (p, V) with V : L → {0,1}.
- **Targets.**
  - Power, α ≥ 1: π_p(x) ∝ ∏_{s<T} p(x_s|x_{<s})^α. Notation: p(h)^α is the powered prefix mass; Z(g) = Σ_v p(v|g)^α ≤ 1; 𝒵 is the total normaliser; 𝒵(h) ≤ 1 is the normalised powered subtree mass; M_h = 𝒵 − p(h)^α 𝒵(h) is the mass outside S_h.
  - Verifier: π(x) ∝ p(x)V(x) if Z_V := Σ_x p(x)V(x) > 0; otherwise output ⊥ (this is the ⊥ convention, which §1.5 shows is necessary).
- **Oracle and access.**
  - Query R(h) returns the full vector p(·|h). It is allowed only if h = ∅ or R(parent(h)) has already been made (ancestor closure). This is exactly an autoregressive forward pass: teacher-forced scoring of a string reveals all of its prefixes at once.
  - Query C(x) returns V(x). It is allowed **at any time, for any string x**, with no prerequisite. This gives the algorithm more power, so the lower bound gets stronger.
  - Cost is Σ over *distinct* queries q of c(q) ≥ 0 (caching is free).
- **Algorithm.**
  - The algorithm has a probability space (Ω, 𝔉, P) of internal randomness, which may be arbitrary (continuous U, infinitely many coins).
  - A measurable deterministic rule maps (ω, transcript so far) to the next action: either a legal query, or STOP with an output y.
  - Adaptivity, randomized query order, and randomized stopping times all live inside this rule.
- **Exactness on a class 𝓜.** For every m ∈ 𝓜, the run stops a.s. and its output law equals π_m.

### 1.2 Lemma 1 (transcript coupling)
**Statement.** Let m, m′ be instances whose oracles give identical answers to every query outside a set D. Then:
- (i) the event E_D = {the run touches D} is the same subset of Ω under m and under m′;
- (ii) on Ω∖E_D, the runs under m and m′ produce identical transcripts, identical stopping steps, and identical outputs.

**Proof.** Fix ω.
1. Claim, by induction on k: if the first k actions under m and m′ coincide and none of them lies in D, then the k answers coincide, because the oracles agree off D. So the transcripts after k steps coincide, and since the rule is deterministic given ω, action k+1 coincides.
2. Hence the two action sequences agree up to and including the first action in D, if there is one. If there is none, they agree forever, including STOP and the output.
3. Both (i) and (ii) follow. E_D is measurable as a countable union over k of measurable events.

No assumption on adaptivity, randomness, or stopping is used. ∎

### 1.3 Lemma 2 (common-part bound; it generalizes Le Cam/TV to many neighbours)
**Statement.** Let m_0 and m_1, …, m_r ∈ 𝓜 agree pairwise outside D, and let 𝒜 be exact on all of them. Then
Pr_{m_0}(E_D) ≥ 1 − Σ_y min_{1≤i≤r} π_{m_i}(y).

**Proof.**
1. Let ν(y) = P(Ω∖E_D, output = y). By Lemma 1, ν is the same sub-probability measure under every m_i, including m_0.
2. Then ν(y) ≤ Pr_{m_i}(out = y) = π_{m_i}(y) for every i ≥ 1.
3. So 1 − Pr_{m_0}(E_D) = Σ_y ν(y) ≤ Σ_y min_i π_{m_i}(y). ∎

With r = 1 and m_1 ≠ m_0, this is Pr(E_D) ≥ TV(π_{m_0}, π_{m_1}), the classical form.

### 1.4 Theorem 1 (per-prefix lower bound, power, α ≥ 1)
**Statement.** Define ρ_h := p(h)^α / (M_h + p(h)^α). For every h ∈ H, every algorithm exact on a class containing p and its single-subtree neighbours satisfies Pr_p(query R(h)) ≥ ρ_h.

**Proof.**
1. Take D = {R(g) : g ∈ S_h}. Neighbours of p change p(·|g) only for g ∈ S_h, so they agree with p off D.
2. By ancestor closure, the first query in D must be R(h) itself, so E_D = {query R(h)}.
3. Choose the neighbours in one of two ways:
   - **(a) With a fresh token ⋆:** p^{h⋆} emits ⋆ deterministically below h. Its normaliser is M_h + p(h)^α (the subtree's powered mass becomes p(h)^α·1). The supports inside S_h are disjoint, and outside S_h, π_{p^{h⋆}} ≤ π_p because 𝒵(h) ≤ 1. So TV = 1 − M_h/(M_h + p(h)^α) = ρ_h.
   - **(b) ⋆-free; this resolves open item O1:** take two leaves x_0 ≠ x_1 in S_h (they exist because |Σ| ≥ 2 and h is internal), and the neighbours m_{x_j} that run deterministically from h to x_j (off-path nodes arbitrary). Both have normaliser M_h + p(h)^α. Outside S_h they coincide, with mass M_h/(M_h + p(h)^α). Inside S_h their supports {x_0} and {x_1} are disjoint. Lemma 2 with m_0 = p gives Pr_p(R(h)) ≥ 1 − M_h/(M_h + p(h)^α) = ρ_h.
4. Either way the bound is ρ_h. ∎

**ρ_h is the best any subtree-neighbourhood argument can give.**
- Any p′ that agrees off S_h has subtree mass b ≤ p(h)^α, since Z(·) ≤ 1 for α ≥ 1.
- So outside S_h, min_i π_{p_i}(y) ≥ p(y)^α/(M_h + p(h)^α), and Lemma 2 can never certify more than ρ_h.
- Random adversarial subtree perturbations, including partial ⋆ mass, never exceeded ρ_h in 480 exact trials (Part A).

### 1.5 Theorem 2 (matching upper bound, constant 1, all prefixes at once)
**Algorithm R** (classical; cite Solonen 2012 and RSPS):
1. Draw U ~ Unif(0,1).
2. Walk from the root. At each node g: read R(g), multiply the running product by Z(g), and reject the attempt if the product is < U. Otherwise sample v ~ q_α(·|g) = p(v|g)^α/Z(g).
3. Accept on reaching depth T.
4. Repeat until acceptance, caching every read across attempts.

**Exactness.** Per attempt, Pr(path = x and accept) = q_α(x)·∏Z = p(x)^α, so the accepted output has law π_p. This holds for every model with α ≥ 1, including the ⋆ neighbours.

**Read probability.**
1. Within one attempt, h at depth d is read iff the path passes through h and U ≤ ∏_{s<d} Z(h_{<s}). Since U is independent of the path, this has probability q_α(h)·∏_{s<d} Z(h_{<s}) = p(h)^α (event A).
2. "Accept along a path that avoids S_h" has probability M_h (event B). A and B are disjoint.
3. Attempts are i.i.d. and caching does not change their randomness. R pays for h iff A happens in some attempt no later than the first B, so Pr(R reads h) = p(h)^α/(p(h)^α + M_h) = ρ_h. ∎

**Corollary (instance optimality for all prices).** For every c ≥ 0, R minimises E_p[Σ_h c(h)·1{read h}] over all exact algorithms, with no constant loss.

**2× sandwich (verified exactly).** ½·min(1, p(h)^α/𝒵) ≤ ρ_h ≤ min(1, p(h)^α/𝒵).

### 1.6 Corollary (fixed budget ⇒ infidelity)
**Statement.** If 𝒜 is within TV ε of the target on m_{x_0} and m_{x_1} (or on p and p^{h⋆}), then Pr_p(read h) ≥ ρ_h − 2ε. Hence E_p[#reads] ≥ Σ_h (ρ_h − 2ε)_+, and an expected budget C forces ε ≥ ε*(C), where Σ_h (ρ_h − 2ε*)_+ = C.

**Proof.**
- In Lemma 2, ν ≤ min(out_0, out_1).
- Σ_y min(out_0, out_1) ≤ Σ_y min(π_0, π_1) + 2ε.

*Note:* the accuracy is needed only at the neighbours, not at p. This is proved on paper only; it was not LP-checked this sprint.

### 1.7 Verifier conditioning
**Closed forms** (W(h) is the pass probability from h; class closed under the all-fail model with the ⊥ convention):
- Prefix reads: I(h) = p(h)/(p(h) + Z_V − p(h)W(h)). Neighbour: the subtree of h replaced by ⋆ with V(⋆-leaf) = 1, or the ⋆-free two-leaf construction with V = 1 placed on the deterministic leaf. V is otherwise unchanged, so the only differing queries are reads inside S_h, and ancestor closure applies even though C-queries are free-standing.
- Verifier calls at leaf x: I(x) = p(x)/Z_V if V(x) = 1, and p(x)/(Z_V + p(x)) if V(x) = 0.

**Matching algorithm.** Plain cached rejection (sample x ~ p, call V(x)) attains every one of these probabilities exactly. Add a ⊥ fallback: once every leaf has been called and all failed, output ⊥. The fallback never fires when Z_V > 0.

**LOOPHOLE (found by the LP).** Under the promise "Z_V > 0", the class contains no all-fail model. If x* is the unique passing leaf, its flip neighbour does not exist, and an exact algorithm can exploit the promise ("everything else failed, so x* passes").
- With all 15 nonzero V-patterns in the class and reads free, the LP optimum is the *true* optimum for call cost: **2.19 vs 2.36** for rejection (also 2.20 vs 2.43 on two other instances). The gap appears only with a unique passer: on the 1010 and 0011 instances, LP = rejection.
- Adding the all-fail model with target ⊥ makes LP = rejection exactly on all 5 instances (`probe_bottom.log`).
- **Required fix:** state the verifier theorem for the ⊥-closed class, or (equivalently in spirit) for algorithms that must also certify "no solution".

**Θ(1/pass-rate) is not universal.**
- In general (1−Z)/(Z + max_{fail} p(x)) ≤ Σ_x I(x) − 1, and Σ_x I(x) ≤ 1/Z.
- Spread failures with K failing leaves at Z = 1/50: Σ I = 9.31, 33.9, 47.7 for K = 10, 100, 1000.
- One heavy failing leaf: Σ I = 1.98.
- The correct statement is the exact sum, ≈ 1/Z only under spread failure mass.

**PRM.**
- **Exact PRM** (oracle W(h) consistent with (p, V)): neighbours must preserve W at every ancestor. This forces b = a, so I(h) = π(h), and the Doob walk reads p(·|h) with probability exactly π(h). The total is T reads, equal to plain decoding, so this is trivial. The Doob walk also queries W at unchosen siblings with probability π(parent) > π(child). That cost is not captured by single-subtree bounds and was not LP-checked; it is at most a |Σ| factor.
- **Uncertified PRM** (any function, varying freely over the class): neighbours keep the PRM fixed outside S_h, so I(h) equals the no-PRM value. **No uncertified guidance can lower any per-prefix exact price**, and rejection without the PRM already attains it.
- **Open:** only a certified-error PRM (W ≤ R ≤ cW) gives a non-trivial intermediate regime.

---
## 2. Loophole audit (each item checked)

1. **"Skip h on some runs and reweight other runs."** Impossible. Lemma 1 shows that the runs that skip h produce a sub-measure ν that is *identical* under p and under every neighbour. Exactness forces ν ≤ min_i π_i. The LP over all adaptive randomized algorithms (set-state flow LP, below) found no cheaper algorithm on any of the 33 power objectives.
2. **Randomized stopping times and arbitrary internal randomness.** Covered: Lemma 1 conditions on ω pointwise, and stopping is part of the deterministic rule.
3. **Random-access prefix reads** (scoring h0 without "reading" h). In a transformer, scoring h0 computes p(·|h), so ancestor closure holds. Without ancestor closure, the theorem becomes "touch S_h with probability ≥ ρ_h". The bound survives, but the "pays for h" phrasing would need care.
4. **Free-standing verifier calls** (calling V on strings that were never generated). These are allowed in the model and in the LP. The prefix-read bound survives because the neighbours keep V unchanged.
5. **The ⋆ neighbour is unrealistic.** Removed: the two deterministic-leaf neighbours give exactly ρ_h (Thm 1b). The LP on the ⋆-free class gives total = Σρ (3 instances) and per-node = ρ_h (14 nodes), exactly. The pairwise-TV version is strictly weaker (Σ(ρ_h − min leaf π)), so the multi-neighbour Lemma 2 is genuinely needed. That is a small technical point in our favour.
6. **Promise classes.** Real loophole (§1.7). It is fixed by the ⊥ convention, and any paper must say so.
7. **Known limits, not loopholes.** These are excluded from the model and must be stated: white-box access to weights, batched / parallel-depth pricing (O2), α < 1 (R's envelope then fails), and variable length (handled by padding).

**LP construction.**
- States are the *sets* of (query, answer) pairs observed. For one decision maker facing an unknown fixed model, this is equivalent to sequence form, because answers do not depend on query order.
- Variables z(s, a) ≥ 0. Flow conservation: Σ_a z(s, a) = Σ_{(g,·)∈s} z(s∖g, g), with 1 at the root.
- Exactness: Σ_{s consistent with m} z(s, out y) = π_m(y) for every model m in the class and every output y.
- Objective: priced queries under p.
- Solved with HiGHS (up to 10.7k variables), then certified with **exact rational dual certificates**: the dual is rationalised, or rebuilt exactly from complementary slackness, then checked A^T y ≤ c exactly, with bᵀy == Σ_h c(h)ρ_h as Fractions.
- 27 objective/instance pairs in the main script plus the probe runs: every case `== theory` except the documented promise loophole.

---
## 3. Red-team on novelty (harshest AC)

**Attack A: "This is Yin et al. Theorem 1/2."**
- Three-line reduction attempt: let the target be q = π_α as an autoregressive model, π(v|h) ∝ p(v|h)^α 𝒵(hv), and the draft be q_α. Yin Thm 1 then gives E[rejections] = Σ E TV(q_α(·|h), π(·|h)), and Thm 2 gives optimality.
- It fails three ways:
  - (i) Yin treats target conditionals as oracle-given at unit cost. Here π(·|h) requires 𝒵(hv), a sum over the whole subtree. That is the *entire* cost being priced.
  - (ii) Yin's Thm 2 lower bound holds only within their Algorithm-2 family (customise b_t and P_t), not over all adaptive algorithms.
  - (iii) The cost measures differ: rejections there, distinct prefix reads here.
- **Shared DNA:** "price = TV" and an exact matching identity. Reviewers will call it "Yin-style", so cite it prominently.

**Attack B: "This is collision-scale powering."**
- Their oracle returns samples only, and their target is the power of a label or answer distribution. Their lower bound is "every universal exact sampler must see its output k times".
- In our oracle that statement is false: R never needs a repeat. The reduction would also have to go the wrong way, since our algorithms are strictly stronger.
- Their CFTP *is* implementable in our model by treating whole sequences as labels. Theorem 2 then implies R's paid reads ≤ CFTP's paid reads on every instance, a cross-paper corollary we can state.
- Their headline target (answer-level q_k on MATH-500) is not readable through a prefix oracle, so the two results do not conflict.
- **Not reducible.** The narrative overlap ("instance-optimal exact powering") is large, so the related-work section has to draw the oracle distinction in the first paragraph.

**Attack C, the dangerous one: "folklore, a two-line adversary argument plus textbook rejection sampling."**
- Honest assessment: the proof is short. Lemma 1 is standard query-complexity reasoning, and R's analysis is a geometric race.
- What is new: (1) per-prefix instance optimality with **constant 1, for all price vectors simultaneously**, in the probability-reading prefix oracle, at *sequence* level; (2) the ⋆-free multi-neighbour form; (3) the ⊥/promise subtlety for verifier conditioning; (4) the uncertified-guidance-is-useless corollary.
- Block & Polyanskiy (COLT 2023) is a minimax, approximate, f-divergence sample-complexity result with a known density ratio. It is not instance-wise and not prefix-structured, so it is not a reduction, but it belongs in the "rejection sampling is optimal" related-work paragraph.
- **AC prediction:** "correct, clean, not a corollary of prior work; technically light. Significance depends entirely on the measured magnitude." That matches the 2.67–3.67 band in `ICML_ORAL_STRATEGY`, and the Oral hinges on A1.

---
## 4. What to change and what to do next
1. Restate the theorem as follows.
   - **Power:** a ⋆-free class, with a two-neighbour proof.
   - **Verifier:** a ⊥-closed class.
   - **Drop** "Θ(1/pass rate)" as a universal claim (replace it with the exact sum and spread-failure condition).
   - **Drop** "PRM ⇒ Σ I(h)". Replace it with (a) exact PRM ⇒ trivial, (b) uncertified PRM ⇒ zero gain (a theorem), (c) certified-error PRM is open.
2. Before any GPU work: LP-check the 2ε fixed-budget corollary (add slack variables for the TV constraint), and LP-check the exact-PRM sibling-query cost.
3. The gate is passed, so the next decision point is A1: measuring C* on real models. That is where the Oral is won or lost.
