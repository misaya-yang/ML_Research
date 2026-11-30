# ICML 2027: what the project must become to reach a solid accept or an Oral

Prepared 2026-11-25 (America/New_York). Local working file; not to be posted, pushed or uploaded.

Inputs: `ICML_OUR_WORK_20261125.md` (our record) and `DECODING_LANDSCAPE_20261125.md` (field map, ICLR'27 scores on the 1–4 scale). I also read the proof files on the M4 (`theory/proofs/{one_sided_first_hit,lazy_power_mh,certified_thinning,prefix_sampling}.md`), the E1-P run folder and the box PowerMH pilot logs. All of that access was read-only. The only new files are this document and two checking scripts on the box under `/workspace/icml_audit/checks/`.

Citations below come only from the landscape file, or from links already inside our proof files (marked "cited in our proofs"). I did not search the web for this analysis.

---

## 0. Bottom line

1. **Recommended framing: "The exact price of power sampling".** The paper has one new headline theorem and absorbs our earlier lines as instances of it.
   - **The theorem.** In the standard prefix-oracle model, cached uniform-first rejection sampling is *instance-optimal* for exact sampling from the sequence-level power distribution p^α. The probability that it pays for any prefix h equals a closed-form counterfactual-influence quantity, and no exact algorithm can pay less, for any additive prices.
   - **The robust version.** It gives a computable lower bound on the infidelity of any power sampler that runs on a fixed budget.
   - **Why this is the target.** It fills the gap the landscape ranks first: no one has a matching query lower bound for exact sequence-level p^α sampling. Papers with that shape (exact algorithm plus matching bound, or a short general dominance theorem) are the ones at 3.67 on ICLR'27.
2. **It builds on what we have rather than discarding it.**
   - Lazy PowerMH's Theorem 2, certified thinning and the one-sided first-hit bound become the trajectory-contract and first-passage instances of the same "read probability = counterfactual influence" principle.
   - The weak empirical numbers (1.10× over prefetch, QW15's 14.9%, the coin cap's 0.08%) become *predicted ceilings*, not failures.
3. **I checked the new theorem's core identity in exact rational arithmetic before recommending it.**
   - The read probability of cached rejection equals the exact TV between the target and its single-subtree perturbation, on every prefix of 4 random models × α∈{2,4}.
   - Monte Carlo agrees to within 0.007.
   - Script: `checks/check_exact_power_readprob.py`.
   - This is a check, not a proof review. A line-by-line proof and an independent attack are action 1.
4. **The current main line (E1-P, line H) is the runner-up framing.** It should keep running on the M4 with one protocol change: add a recursive *re-stratification* arm.
   - I verified a no-harm theorem for that arm: pass@k ≥ IID pass@k for every tree, every success set and every k, with exact per-lane marginals. It held in 120 exact cases (`checks/check_restratify_noharm.py`).
   - The arithmetic lattice E1-P currently tests can be *worse* than IID; our own counterexample gives 1/2 vs 3/4.
   - It is a credible solid-accept paper only if gains appear on math reasoning, which is exactly where the ICLR'27 coupled samplers failed.
5. **Main risk.** The lower-bound proof is a short coupling, and rejection sampling is classical. Reviewers may call it folklore unless (a) a literature check confirms no one states it, and (b) the paper turns it into a measured, surprising quantitative statement about real models. Week 1 decides both.

---

## 1. What I verified, and new facts since the audit

- **One-sided first hit** (`one_sided_first_hit.md`).
  - What the file establishes: the last-mark law, the uniqueness argument, the exact saving identity Σ_i R_i E[1_{L_i}1_{A_i∉D_i}W_i], and the matching minimax bound Σ_i a_i[1−∏_{j≥i}(1−c_j)].
  - The minimax is over an explicit hard subfamily (private bits θ_i that switch delivery on) under the one-sided interface. It is not instance-optimal for real policies.
  - The file itself concludes that with constant c the guaranteed saving is only about (1−c)/c calls. As written, it is correct and self-limiting.
- **Lazy PowerMH** (`lazy_power_mh.md`).
  - Proposition 1 (pathwise identity) is Solonen et al. 2012's early rejection.
  - Theorem 2 is the real asset: in the token-reveal model with cached prefixes and additive prices, lazy's read probability for prefix h equals TV(L_p(x^{(0:K)}), L_{p^{h⋆}}(x^{(0:K)})). So lazy is instance-optimal for the *trajectory* contract.
  - It is stated with the fixed-horizon/pad convention (PPT), which is the right defence against the truncation-bias critique.
  - Human line-by-line check still pending.
- **Certified thinning** (`certified_thinning.md`). It generalises the read rule R* with an attainability condition (Theorem 2: every exact simulator pays for u with probability at least Pr(E_u)). This is the abstract principle the recommended paper needs.
- **Prefix sampling** (`prefix_sampling.md`).
  - Three results: the capped-branch identity; the lattice non-identifiability counterexample; and the two-lane re-stratification identity P(S1=S2=1) − P(S1=1)² = −Σ_x c(x)(m0−m1)²/4.
  - The note states that the identity does *not* prove anything about the arithmetic lattice, which is what E1-P actually runs.
- **E1-P status at 08:47 EST (new since the audit).**
  - `iid_F2.jsonl` is complete: 2,048 rows, 64 problems × 32.
  - IID pass@1 61.6%, pass@4 73.8%, pass@8 76.5%. 21.4% of samples hit the cap; the mean is 589 new tokens.
  - 36/64 problems are mixed (0<p<1), 13 are all-fail and 15 all-correct. So only 36 problems carry pass@k signal.
  - No E1-P or finisher process is running. The handoff log's last line (12:19Z, which is 07:19 EST) says it is "waiting for IID collector PID 62004". I changed nothing.
- **PowerMH pilot logs (box).**
  - The pilot's `config.json` says `"dtype": "bfloat16"`. The audit and earlier reports said fp32. That is a candidate explanation for the Kaggle (2–3/20) vs M4 (9–10/20) accuracy gap, together with the different scorer. It is unresolved.
  - The per-token log Z along each initial q_α path is logged. At α=4, T=512, log10 ∏Z along a path has a median of −51 (range −152 to −25). At α=2 the median is −17; at α=8 it is −89.
  - This only says the normaliser 𝒵_α is tiny and heavy-tailed. It does *not* yet give the exact-sampling cost (see §3.1, experiment A1).

---

## 2. Honest positioning of each asset

| Asset | Closest prior work (must cite) | What is new | What is subsumed | Use in the recommended paper |
|---|---|---|---|---|
| Cold-start IMH auditor: Pro's moment frontier p^{1−r}q^r ≍ Mε^{−2}log(1/δ), fixed-overlap frontier, cold-risk lemmas | Smith–Tierney; Hesterberg/Veach; Meng–Wong; Brown 2026; Deligiannidis et al.; Micaletto 2026; Block & Polyanskiy (COLT 2023). The first six are listed in our repo's literature review and were not re-verified | Executable finite-sample certificate at unknown scale, with a matching frontier; the "revealing a common scale changes the frontier" message | The IMH kernel facts | Not in this paper. It is a separate theory paper (stats/learning-theory venue). It does not connect to decoding reviewers |
| One-sided first hit (last-mark law, uniqueness, saving identity, minimax Σa_i[1−∏(1−c_j)]) | Bounded-rate thinning and Markov kernel splitting (cited in our proofs); Yin et al. (NeurIPS 2024) for the "optimal among unbiased" style; collision-scale powering (ICLR'27 3.67) as the bar | Finite-budget first passage with one amplified terminal step; forced horizon law; matching bound on an explicit hard family | The thinning principle itself | Instance 3 of the main theorem. Its bound *explains* why first-hit acceleration can save at most ~(1−c)/c calls |
| First-passage core lower bound Θ(w_R/α + w_E/γ + min(w_R,w_E)/(αγ)) | Golowich–Moitra–Rohatgi; Botta et al. | Two-resource lower bound in a hidden fast/sticky family | — | Appendix at most; too narrow for the main text |
| QW15 carrier jump: 14.90% [9.63, 20.20] fewer rows, 60/60 identical ledgers | — | A clean exactness demonstration | Task value (a source-text rule solves the dev items); C2 gate missed by 0.1 pt | Instance illustration only: "measured saving matches the cost identity". Never a headline |
| Lazy PowerMH Prop. 1 (early rejection under log Z ≤ 0) | **Solonen et al. 2012**; **RSPS** (ICLR'27 2.33) states tokenwise early rejection with one uniform; delayed acceptance (Banterle et al.; Christen & Fox 2005, cited in our proofs) | Nothing. The Rényi-entropy reading is cosmetic | Fully subsumed | Cite and use as the algorithm, without claiming it |
| Lazy PowerMH Theorem 2 (read prob = trajectory TV; instance-optimal) | Yin et al. (SD optimality); certified thinning's own Theorem 2 | Instance-wise lower bound under the trajectory contract; contract distinction (output-only bound strictly smaller on 270/270 units, up to 63.7%) | — | Instance 2 of the main theorem |
| Certified thinning (read rule R*, attainability ⇒ necessity) | Clock Monte Carlo; Firefly MC; Lazy ABC; "Truncation Samplers Are Nested" (ICLR'27 2.00) | The necessity half and the threshold-race unification | Exactness half (classical thinning) | The general principle section |
| Wall clock: prefetch+lazy over prefetch 1.097× [1.048, 1.163], 0 mismatches, 12/40 problems | **Banterle, Grazian & Robert 2014** (DA + prefetching); Brockwell 2006; Angelino et al. 2014; **PreSTO** (ICLR'27 2.33) | An honest measurement on a stronger-than-published prefetch baseline that matches its pre-registered bound | Mechanism | Evidence that the theory predicts the ceiling. Must be finished to 40/40 and reported as a ceiling, not a speedup claim |
| Speculative first passage, coin-conditioned cap (−0.08% rows) | Brockwell; Angelino; PreSTO (Lemma 2 not yet checked against them) | "Only certificates make work skippable" (Thm 2) | Most of the mechanism | One paragraph plus the negative number; supports the "certificate tightness sets the ceiling" message |
| MBPP56 Power-SMC: −15.43% positions; four-probe 27.62% witness | Power-SMC; ASMC | A contract-boundary witness for normalisation-coupled SMC | — | Boundary example in the theory section |
| Lines E/F/G (fork steering, P-GCD, cached decoding, single pass) | Min-p, top-nσ, CodeT and others | — | Negative | Not used |
| Line H theory: capped-branch identity, retry exponent, sibling penalty, tail dominance | Bulut 2609.03436 (named in our record as the prior-art boundary); Where to Recompute; ReTrail | Elementary but useful accounting identities | — | Framing B |
| Line H: non-identifiability counterexample (lattice pass@2 1/2 vs 1, IID 3/4) | Arithmetic sampling (ICML 2023); Amballa et al.; QuasiMoTTo | Shows depth profiles cannot predict the sign of a lattice gain | — | Framing B. Also shows lattices can hurt |
| Line H: two-lane re-stratification identity, and my k-lane no-harm extension | Classical stratified sampling (reviewers will raise it); QuasiMoTTo's upper bound; "Designing Coupled Samplers" (2.67) | Recursive, marginal-exact, precision-free coupling with a no-harm guarantee for every k and an exact gain formula | The one-level AM–GM fact is classical | Framing B headline |
| Line H evidence: BRUMO +5.13 pp [0.69, 10.68]; Countdown lattice +2.97 pp [+0.05, +7.55]; fixed-cutoff restart +0.000 in 7 cells; midpoint restart 0.75×/0.54× | Prefix Consistency; Thought Anchors; Stochastic Backtracking (3.00) | Mixed | — | Framing B. Currently too weak for a headline |

**Must-cite list for any framing touching power sampling:** Karan & Du; Power-SMC; Scalable Power Sampling (Ji et al.); PreSTO; RSPS; PPT; Irony; Critical Look; Closer Look; Tomihari & Sato; Solonen 2012; Banterle 2014/2019; Brockwell 2006; Angelino 2014; collision-scale powering; MH dominates SIR; Yin et al.; Speed-of-Light SD; Block & Polyanskiy; Golowich–Moitra–Rohatgi.

---

## 3. Candidate framings

### 3.1 Framing A (recommended): "The exact price of power sampling"

**Thesis.** For the sequence-level power distribution p^α there is an explicit, instance-optimal cost of exact sampling, attained by cached uniform-first rejection. The same counterfactual-influence principle prices every exact accelerator of likelihood-tempered decoding and lower-bounds the infidelity of any budgeted sampler. Measured on real models, this tells the field which "exact" power-sampling claims are affordable.

**Model.**
- A base model p over a vocabulary.
- A fixed horizon T, with deterministic pads after EOS (the PPT convention, already used in `lazy_power_mh.md`).
- Target π_α(x) ∝ ∏_{s<T} p(x_s|x_{<s})^α with α ≥ 1.
- Z(h) = Σ_v p(v|h)^α ≤ 1 and q_α(v|h) = p(v|h)^α/Z(h).
- Write p(h)^α for the product of powered token probabilities along prefix h, 𝒵_α for the total normaliser, and 𝒵_α(h) for the normalised powered mass of h's subtree.
- **Access.** Paying a(h) ≥ 0 reveals p(·|h) at an uncached prefix h. Revealing anything in h's subtree requires h to have been paid; this is how an autoregressive forward pass works. Cached prefixes are free.
- **Exactness.** An algorithm is exact if its output law is π_α for every model in the class. The vocabulary is extended by one fresh token ⋆, as in our Theorem 2.

**Algorithm R (classical, cite RSPS and Solonen).** Repeat until acceptance:
1. Draw U ~ Unif(0,1).
2. Walk from the root, sampling from q_α and multiplying the Z's.
3. Reject the attempt as soon as the product falls below U.
4. Accept on reaching depth T.

All prefixes are cached across attempts.

**Headline theorems.**

| # | Statement | Status |
|---|---|---|
| A1 (exactness) | R outputs exactly π_α | Classical |
| A2 (read probability) | Pr(R pays for h) = ρ_h := p(h)^α / (𝒵_α − p(h)^α 𝒵_α(h) + p(h)^α). Per attempt, the read probability is p(h)^α, acceptance is 𝒵_α, and both together is p(h)^α𝒵_α(h). Then take the first-event probability | **Derived here; exact rational check on all prefixes of 4 random models × 2 α, MC within 0.007. Needs a written proof** |
| A3 (instance optimality) | Let p^{h⋆} agree with p off h's subtree and emit ⋆ forever from h. Then TV(π_α^p, π_α^{p^{h⋆}}) = ρ_h exactly, and every exact algorithm pays for h under p with probability ≥ ρ_h. So R minimises E[Σ_h a(h)1{paid h}] for every nonnegative price vector, instance by instance. This includes adaptive-envelope samplers such as RSPS, which can save repeat work but not paid positions | **TV = ρ_h verified exactly (same script). The coupling argument is the one in our Theorem 2. Plausible to near-certain; needs a proof write-up and an independent check** |
| A4 (2× sandwich) | ½ min(1, p(h)^α/𝒵_α) ≤ ρ_h ≤ min(1, p(h)^α/𝒵_α). So the exact cost C* = Σ_h ρ_h ≍ Σ_h min(1, p(h)^α/𝒵_α), i.e. the number of prefixes whose powered mass exceeds the normaliser. It has an unbiased-given-𝒵 estimator from q_α paths: Σ_{h at depth d} min(1, p(h)^α/𝒵_α) = E_{h∼q_α}[min(1/q_α(h), ∏_{s<d}Z(h_s)/𝒵_α)] | Elementary from A2; **needs writing** |
| A5 (budget ⇒ infidelity) | If an algorithm is within TV ε of π_α for every model in the class, it pays for h with probability ≥ ρ_h − 2ε. So any sampler with expected paid positions C has worst-case infidelity ε ≥ ε*(C), where Σ_h (ρ_h − 2ε*)_+ = C | **Plausible.** The same coupling plus the triangle inequality. Needs a write-up |
| A6 (trajectory contract) | Lazy PowerMH is instance-optimal for the K-step trajectory law | **Have** (`lazy_power_mh.md` Thm 2; checked on 33 models/270 units; human check pending) |
| A7 (general principle) | For any threshold-race decoder with attainable certificates, read rule R* is necessary and sufficient (certified thinning Thm 2). First-hit instance: minimax Σa_i[1−∏(1−c_j)] | **Have** (drafts; human check pending) |
| A8 (contract gap) | Under the final-state contract the lower bound is strictly smaller (270/270 units, up to 63.7%) | **Have** (numerical). Whether a cheaper output-only algorithm exists is **open** |
| O1 | A ⋆-free version: replace ⋆ by EOS or a deterministic completion. The bound holds up to the inf_z term in our Theorem 2 | Open; likely provable |
| O2 | Parallel depth / batched pricing: lower bound on sequential rounds when w prefixes can be paid per round (Speed-of-Light style) | **Open**. This is the honest-wall-clock bridge and the strongest optional extension |
| O3 | Separation: K-step MH or N-particle SMC at cost C vs ε*(C) on real models | Open; measured in A3 below |

**Why this can be an Oral.**
- It answers the question the hottest sub-area keeps asking ("is it really p^α, and what would that cost?") with an exact formula and a matching lower bound.
- It reframes the Irony / Critical Look / PPT debate quantitatively: either exact p^α is unaffordable at practical horizons, so every deployed power sampler is approximate and A5 says by how much at minimum; or it is affordable, so cached rejection is the right algorithm.
- Both outcomes are publishable. The magnitude makes the headline.

**Experiments and gates** (configs frozen with sha256 before each run; no tuning to pass).

| ID | What | Setup | Gate |
|---|---|---|---|
| A0 | Zero-compute signal | Existing pilot logs (per-token log Z on q_α paths; 20+30 MATH-500 rows) | Already shows ∏Z ≈ 10^−51 median at α=4. Use only to set the A1 T-grid |
| A1 | **Exact-floor measurement** C*(T, α) | Qwen2.5-Math-1.5B (M4 bf16 or Kaggle T4), plus one other family (Qwen3-1.7B MLX). 50 MATH-500 problems; α ∈ {2, 4, 8}; T ∈ {16, 32, 64, 128, 256, 512}. 𝒵_α estimated by Power-SMC (unbiased); the A4 estimator from ≥256 q_α paths per problem | Pre-registered headline rule at α=4, T=512: if the median log10 C* ≥ log10(cost of MH16) + 3, the headline is "exact is infeasible; here is the floor". If it is ≤ +1, the headline is "exact is affordable; use R". In between, the headline is the T at which the floor crosses practical budgets. Kill if the CI of log10 C* is wider than ±3 orders at every T ≥ 128 |
| A2 | **Theorem validation where exact is feasible** | Short horizons (T ≤ 24) on the real model with top-k-truncated proposals (still Z ≤ 1), and enumerable toy LMs | Measured paid positions of R equal the predicted Σρ_h within the 95% CI. Exactness passes (χ² on the enumerable support; first-token marginals on the real model). An adaptive-envelope (RSPS-style) implementation pays ≥ R in positions. Any violation means a bug or a wrong theorem; stop |
| A3 | **Infidelity floor of practical samplers** | Truncated-power targets at T ≤ 6, top-k=5, where π is enumerable (5^6 = 15,625 sequences). MH-K (K = 4, 16, 64), Power-SMC-N, Scalable Power Sampling at matched paid positions | Report actual TV next to ε*(C). The claim is useful if ε*(C) is non-vacuous (> 0.05) for at least one practical budget |
| A4 | **Trajectory instance and ceiling** | Fix the `build_cache` empty-list bug; resume the wall-clock run to 40/40 on Kaggle 2×T4 (same frozen config) | 0 decision mismatches. The measured lazy saving equals the cost-identity prediction from eager logs within the CI. Report wall clock honestly (1.10× expected) as the predicted ceiling, together with batch size and Power-SMC wall clock. No speedup claim |
| A5 | First-passage instance | Reuse QW15 holdout30 and MBPP56 data (no new compute) | Measured saving matches the identity; show the (1−c)/c cap |
| A6 | Scorer reconciliation | Re-score the pilot with Math-Verify 0.9.0; check bf16 vs fp32 | Resolve the 2–3/20 vs 9–10/20 discrepancy before any accuracy number appears anywhere |

**Reviewer attack surface and planned answers.**
1. *"Rejection sampling is classical and the lower bound is a two-line coupling."* MH-dominates-SIR was praised for exactly a short coupling proof (3.67). Our answer adds an explicit formula, a 2× sandwich, a robust version, an estimator and real-model measurements.
   - This must be backed by a week-1 literature check (titles only) for instance-optimal rejection sampling, Block & Polyanskiy, and collision powering's lower-bound technique.
2. *"The ⋆ neighbour is unrealistic."* Prove O1 with EOS or a deterministic completion, and state the class explicitly (black-box next-token oracle, the same as Yin et al.).
3. *"Position prices ignore batching and parallel depth."* State it up front. Report A4's wall clock honestly. Attempt O2; if it fails, it is listed as open.
4. *"A uniform-over-models guarantee is too strong."* This is the standard query-complexity contract. A5 is phrased as: "on this model or on one of its single-subtree neighbours".
5. *"So what for accuracy?"* We do not claim accuracy. We settle what "exact" can mean, which is the unresolved point in six ICLR'27 skeptic papers.
6. *Novelty vs RSPS.* RSPS is the algorithm family. Our contribution is optimality and its price, plus the corollary that adaptive envelopes cannot reduce paid positions.
7. *Variable length and EOS.* Use the fixed-horizon pad convention throughout. The within-response n/n′ variant is already handled in `lazy_power_mh.md`.

**Estimated score band: 2.67–3.67, central 3.0–3.33.**
- Upper analogues: collision-scale powering 3.67 (exact + matching bound, modest LLM empirics); MH dominates SIR 3.67 (short dominance theorem, tiny downstream gains); dLLM separations 3.67 (theory only).
- Lower analogues: Irony 3.00 (theory plus a fidelity point); RSPS 2.33 (same algorithm family, without optimality); PreSTO 2.33.
- Oral odds are roughly 10–20% if A2–A3 hold and A1 gives a striking number. This is a judgement from the analogues, not a computed probability.

**Effort and compute.**
- Theory: about 2 weeks for A2–A5 and O1, with an independent check.
- Experiments: A1 is a few M4 nights or about 6–10 Kaggle T4 hours. A2 and A3 are small (hours on the M4). A4 is about 6 T4 hours.
- It fits comfortably inside 30 T4-hours per week.

### 3.2 Framing B (runner-up, current main line): "Re-stratified parallel decoding never loses to IID"

**Thesis.** Recursive re-stratification of k parallel samples at shared prefixes keeps every sample's marginal exact, never lowers pass@k relative to IID for any task, and gains exactly a measurable sibling-variance statistic. Arithmetic/QMC lattices can lose.

**Theorems.**

| # | Statement | Status |
|---|---|---|
| B1 (no-harm, every k) | At a shared node with n lanes, assign the lanes to the n equal quantile strata of the next-token CDF in random order. Lanes landing on the same child are re-stratified there; lanes that diverge continue independently. Then each lane's law is p, and P(all k fail) ≤ (1 − P(success))^k. *Proof sketch:* induction on depth; across strata the lanes are independent, so E∏_i(1−M(Y_i)) = ∏_i(1−m_i) ≤ (1−m̄)^k by AM–GM | **Plausible, sketch by me; exact check holds in 120 random (tree, k ∈ {2,3,4}) cases; marginals exact.** Needs a write-up |
| B2 (gain formula) | For k = 2: gain = Σ_x c(x)(m0−m1)²/4 | **Have** (`prefix_sampling.md`). The k-lane AM–GM-gap form is open but routine |
| B3 (lattices can hurt) | The U, U+½ lattice gives pass@2 = 1/2 < IID 3/4 (tree A); B1's scheme gives 3/4 there | **Have** (counterexample) + checked |
| B4 (non-identifiability) | Depth profiles cannot determine the sign of a lattice gain | **Have** |
| B5 (precision) | B1 uses fresh uniforms per node, so there is no arithmetic-code precision exhaustion, unlike Let the Model Choose (44–79 tokens) | Trivial |
| B6 (cost) | Lanes that coincide share their generated tokens, so the token budget is never higher than IID | Trivial; needs accounting with prefill |
| B7 | Capped-branch identity, retry exponent, sibling penalty, tail dominance | **Have** |

**Experiments and gates.**
- Amend the E1-P protocol *before any lattice row is collected*: add a B1 arm alongside IID and the lattice. Use the same 64 problems, Qwen3-1.7B 4-bit MLX, T = 0.6, top-p 0.95. The frozen IID predictor stays frozen.
- F2 gate: B1 pass@8 − IID pass@8 > 0 with a paired 95% CI excluding 0 on the 36 informative problems, at equal generated tokens including prefill.
- F3 thinking (8,192 tokens) only if F2 passes. Also Countdown (the lattice gave +2.97) and BRUMO/HMMT via the restart-live harness.
- Baseline: QuasiMoTTo, reimplemented from the paper. Its 25–47% sample saving is the bar.
- Kill: F2 point gain < +1 pp pass@8 or a CI including 0; or B1 does not beat the lattice on Countdown.

**Attack surface.**
- Stratified sampling and the AM–GM fact are textbook.
- Arithmetic sampling, Amballa and QuasiMoTTo novelty.
- On long chains-of-thought the lanes diverge in the first tokens. Our own Prefix Consistency evidence shows ≈0 early variance and +0.000 fixed-cutoff gains, so the gains may vanish.
- F2 IID is already at 76.5% pass@8, and only 36/64 problems are informative.

**Score band: 2.33–3.33, central 2.67–3.0.**
- Analogues: Designing Coupled Samplers 2.67; Coupled AR Decoding 2.33; Let the Model Choose 3.00; Attaining and Surpassing the IID Ceiling 3.33 (theory valued despite a 1.0092× gain).
- An Oral needs consistent math-reasoning gains that no coupled sampler has shown. I put it below 5%.

**Effort and compute.** About 3–5 weeks. Mostly M4 (F2 took about one night per arm; F3 is several nights). Kaggle is usable for an HF port.

### 3.3 Framing C (not recommended as a headline): "Law-preserving exact acceleration with honest wall clock"

**Thesis.** Certified thinning gives one read rule that is exact and instance-optimal for every threshold-race decoder. Combined with prefetching, it gives the fastest exact PowerMH, plus a contract test suite for deployed exactness (EOS, caches, batching).

**Theorems.** A6–A8 above (have), Theorem 1 of speculative first passage (have), and a contract-test suite (engineering).

**Experiments.**
- A4 at 40/40, plus α=2 (predicted ~1.19×).
- Batched serving at realistic batch sizes against Power-SMC and Scalable Power Sampling at matched wall clock.
- Gate: ≥ 1.3× over prefetch at a realistic batch size. The pre-registered bound already says this fails at α=4.

**Attack surface.**
- The mechanism is classical (Solonen, Banterle 2014).
- MH remains about 10× slower than Power-SMC and Scalable Power Sampling.
- No H100s for batched serving.

**Score band: 2.0–2.67.** Analogues: PreSTO 2.33, RSPS 2.33, SPEAR 2.33, Execution Contract for Row Eviction 2.00. D-cut reached 3.67 only with realistic batched GPU evaluation we cannot run.

**Effort.** 2–3 weeks. This material is best used as Framing A's instance section.

---

## 4. Recommendation and plan

**Choose Framing A.** Keep Framing B alive as a gated background track on the M4. Park line A (cold-start IMH) for a separate theory venue. Framing C becomes A's instance section.

Why A rather than the current main line B:
- (i) It fills the landscape's top-ranked open gap with the template that scored 3.67.
- (ii) Its core identity already checks out exactly.
- (iii) Its compute is small and its outcome is informative in both directions.
- (iv) It gives every earlier line a role, which the user asked for.

B's theorem is good but its paper lives or dies on math-reasoning gains that our own restart evidence makes doubtful.

Assumed deadline: ICML 2027 full papers in late January 2027 (ICML 2026's was late January). Confirm on icml.cc; I did not verify it.

| Week | Dates | Theory | Experiments | Decision |
|---|---|---|---|---|
| 0 | Nov 25–29 | Write A2–A5 proofs; literature check (titles only) | A0 done; start A6 re-score; fix `build_cache` | — |
| 1 | Nov 30–Dec 6 | Independent attack on A2–A5 by Pro and Claude; prove O1 (⋆-free) | A1 pilot: 10 problems, α=4, T ≤ 256; A2 on toy LMs | **Dec 6: theorem and novelty go/no-go (K1)** |
| 2 | Dec 7–13 | Unified "counterfactual influence" theorem covering A3, A6, A7; attempt O2 | A1 full; A2 on the real model; A4 resume on Kaggle | **Dec 13: headline go/no-go (K2–K4)** |
| 3 | Dec 14–20 | O2 or state it open; A5 corollaries for MH/SMC | A3 enumerable fidelity study; A5 reuse | Freeze figures list |
| 4 | Dec 21–27 | Optional: Lean 4 formalisation of A2/A3, as collision powering did | Fill gaps; reproducibility package | Full draft |
| 5 | Dec 28–Jan 3 | Red-team review (Pro, Claude, Codex) against the attack list in §3.1 | Re-runs only for reviewer-style gaps | — |
| 6 | Jan 4–10 | Polish; appendix proofs and checkers | — | Submission-ready, about 2 weeks before the assumed deadline |

**First three actions this week.**
1. **Write and attack the theorem.** Draft `exact_power_sampling_floor.md` covering A2 (read probability), A3 (instance optimality, with the subtree-reveal access model stated), A4 (sandwich and estimator) and A5 (robust version).
   - Port my two box scripts into exact-rational repo checkers.
   - Hand the draft to Pro and Claude with the brief "find a counterexample or a prior statement".
   - In parallel, run a titles-only literature check for prior instance-optimality statements for rejection sampling.
   - Write locally. Given the public repo, do not commit or push this until the user decides; see risks.
2. **Measure the exact floor cheaply.**
   - Compute the A4 estimator's ingredients from the existing pilot logs.
   - Then run the A1 pilot: Qwen2.5-Math-1.5B, 10 MATH-500 problems, α=4, T ∈ {16, …, 256}, ≥256 q_α paths per problem, 𝒵_α by Power-SMC. Run it on the M4 if E1-P is idle, otherwise on Kaggle T4 submitted from the box.
   - Freeze the config with sha256 first.
3. **Close the open accounting holes.**
   - Fix `build_cache`'s empty-list case and resume the wall-clock run to 40/40 with the same frozen config.
   - Re-score the pilot with Math-Verify, and settle bf16 vs fp32, so no unreconciled accuracy number survives.
   - Separately, ask the user whether to add the B1 re-stratification arm to E1-P before its lattice stage starts. The finisher is not running now.

**Kill criteria.**
- **K1 (Dec 6).** If A3 fails, or the literature check finds instance-optimal cached rejection for p^α already stated, drop A as the headline. Fall back to B (if its F2 gate has passed) or to a theory-instances paper aimed at a solid poster. No Oral pursuit.
- **K2 (Dec 13).** If A2 fails (measured vs predicted paid positions outside the CI, or an exactness test fails), stop and debug. No paper on a broken theorem.
- **K3 (Dec 13).** If the A1 log10 C* CI is wider than ±3 orders for all T ≥ 128, restrict the headline to T ≤ 64 and present the long-horizon result only as a lower bound.
- **K4 (Dec 13).** If A1 shows neither a ≥10³ gap to MH16 nor affordability within 10× MH16, the headline loses its punch. Downgrade the target to a solid accept and stop spending on Oral-only extras (O2, Lean).
- **B track.** Kill if the F2 B1 gain is < +1 pp pass@8 or its CI includes 0, or if B1 does not beat the lattice on Countdown.

---

## 5. Risks and housekeeping

- **Novelty of A3 is the single largest risk.** The proof is short. It survives review only if no prior statement exists and the measured floor is striking.
- **The repo is public.** All commits since `fe40af4`, including the oral plans and result tables, are visible under an identifiable author email. Pushing A2–A5 before submission creates scooping and prior-disclosure exposure, and may weaken anonymity.
  - I recommend keeping A's theory off the public repo until the user makes it private.
  - That is the user's call; nothing was changed.
- **E1-P finisher is idle.** IID F2 is complete. The handoff waits on a PID that is not running. Whoever owns E1-P should restart the finisher after deciding on the B1 arm.
- **Old M4 processes.** The Goedel / Power-SMC dispatch processes from 11-23 are still alive at near-zero CPU. They compete for MLX/MPS memory if A1 runs on the M4. That is the user's decision.
- **Documentation drift** (from the audit §10). Once A is chosen, RESEARCH_QUESTION.md, the oral plan and EXPERIMENTS_README disagree again. One index update should follow the user's decision, not precede it.
- **Score estimates** are judgements from ICLR'27 analogues on acceptodds snapshots that may still move. They are not predictions of ICML outcomes.

## Appendix: checks run for this document

- `checks/check_exact_power_readprob.py`: V=3, T=3, 4 random rational models, α ∈ {2,4}.
  - For every prefix h: ρ_h (closed form) equals TV(π_p, π_{p^{h⋆}}) computed by full enumeration, in exact Fractions.
  - Cached uniform-first rejection, simulated 20,000 times per model and α, has per-prefix pay frequency within 0.007 of ρ_h.
  - Runtime about 3 minutes.
- `checks/check_restratify_noharm.py`: 40 random trees (V, T) ∈ {(2,3), (3,3), (3,2), (4,2)} with random success sets, k ∈ {2,3,4}.
  - Recursive re-stratification satisfies P(all fail) ≤ (1−q)^k in all 120 cases, in exact Fractions, and every lane marginal equals p.
  - On tree A it gives 3/4 = IID, while the U, U+½ lattice gives 1/2.
- E1-P F2 IID summary computed read-only on the M4 from `results/local_runs/e1p-20261125/iid_F2.jsonl`.
