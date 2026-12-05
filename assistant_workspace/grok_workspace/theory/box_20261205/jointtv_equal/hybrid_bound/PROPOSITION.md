# Certified joint-TV bound for an anytime exact-sampler + plugin fill-in hybrid

## Setting
- Oracle: i.i.d. draws X_1, X_2, … ~ p on a countable alphabet; target q = q_α ∝ p^α; we want M outputs whose joint law is close to q^{⊗M}.
- Exact sequential sampler 𝒜 (e.g. Image-Wald): run on the stream (plus private randomness), it stops at a stopping time and outputs Y ~ q exactly. Running it again on the continuing stream gives i.i.d. pairs (Y_j, τ_j)_{j≥1}, where τ_j is the number of draws used by output j. This follows from the strong Markov property of an i.i.d. stream: after a stopping time, the stream is again i.i.d. p and independent of the past. Y_j and τ_j may be dependent; for Image-Wald they are. Write S_j = τ_1 + … + τ_j and S_0 = 0.
- Plugin fill: from L fresh draws with counts c ~ Mult(L, p), set q̂_c(y) = c_y^α / Σ_z c_z^α. The k-output fill law is the mixture Π_k^{(L)} = E_c[ q̂_c^{⊗k} ].

## Design H2 (budget n, reserve L_min, slack Δ, threshold n_W = n − L_min − Δ, pool grid G_L)
1. **Boundary rule.** When j outputs are complete (S_j draws used) and j < M, start output j+1 iff S_j ≤ n_W.
2. **Cut.** A started output runs until it completes or the total reaches n − L_min. If it reaches n − L_min first, that is a cut (event C).
3. **Stop and fill.** If all M outputs complete, emit them. Otherwise m < M outputs are complete and the stop happened at a boundary (event B). Let L' = max{ℓ ∈ G_L : ℓ ≤ n − S_m}; L' ≥ L_min when L_min ∈ G_L. Take the next L' fresh draws and fill the remaining k = M − m outputs i.i.d. from q̂ built on those draws only. On C, fill the same way from L_min fresh draws.
4. Optionally apply a uniform random permutation to the M outputs.

The total draw count never exceeds n.

## Proposition 1 (no selection-bias term)
Let U_k(L) be any upper bound on TV(Π_k^{(L)}, q^{⊗k}). Then
  TV( Law(H2 output), q^{⊗M} ) ≤ P(C) + E[ 1_B · U_{M−m}(L') ].
The same bound holds after the random permutation.

**Proof.**
1. **Stopping time.** Let F_t be the σ-field of the stream and the private randomness up to draw t. The boundary decisions depend only on S_1, S_2, …, so the stopping index m and the events B and C are determined by (τ_1, …, τ_{m+1}). On B, they are determined by τ_{1:m}, and S_m is a stopping time. On B, L' is F_{S_m}-measurable.
2. **Coupling space.** Run the uncapped sampler on the stream; it yields (Y_j, τ_j)_{j≤M} with (Y_1, …, Y_M) ~ q^{⊗M}. On B, the H2 output is (Y_1, …, Y_m, Z_1, …, Z_k). Here Z is drawn from q̂ built on the draws X_{S_m+1}, …, X_{S_m+L'}. By the strong Markov property these draws are i.i.d. p and independent of F_{S_m}. So conditionally on F_{S_m}, Z ~ Π_k^{(L')}.
3. **The uncapped tail is unbiased.** The uncapped tail (Y_{m+1}, …, Y_M) is produced by running 𝒜 on the stream after S_m with fresh private randomness. Since B ∈ F_{S_m}, conditionally on F_{S_m} on B this tail is distributed as q^{⊗k}. This is where the boundary rule matters: the decision to stop never looks inside an unfinished output.
4. **Maximal coupling.** Enlarge the space and replace the uncapped tail by W, maximally coupled with Z conditionally on F_{S_m}, so that P(Z ≠ W | F_{S_m}) = TV(Π_k^{(L')}, q^{⊗k}). Replacing the tail by W keeps the reference output distributed as q^{⊗M}, because its conditional law given F_{S_m} is unchanged.
5. **Counting disagreements.** On the event of M completions with no cut, H2 and the reference agree exactly. On B they differ only if Z ≠ W. On C we bound the disagreement probability by 1. Hence
   TV ≤ P(H2 ≠ ref) ≤ P(C) + E[1_B · TV(Π_{M−m}^{(L')}, q^{⊗(M−m)})] ≤ P(C) + E[1_B · U_{M−m}(L')].
6. **Permutation.** Apply the same permutation to both sides. TV is non-increasing under a common Markov kernel, and q^{⊗M} is permutation invariant. ∎

**Remark (why the naive hybrid is not covered).** If the budget is allowed to cut an output in the middle (the naive hybrid H1), then on failure the reference's next output has the conditional law Law(Y | τ > r), where r = n − S_m. This differs from q whenever τ depends on Y. A correct bound for H1 needs the extra term E[1_fail · TV(q, Law(Y | τ > r))]. In exact enumeration, the fill-only bound fails for H1 in 66 of 200 configurations, while Proposition 1 holds in all 200 for H2 (toy_exact.json).

## Lemma 2 (computable bound on the plugin-mixture TV)
Notation:
- Fix a deterministic set H with q(H) > 0. Let Q(c) = q̂_c(H), B(c) = Σ_{y∈H} q̂_c(y)²/q(y), and, for two independent copies c and c′, s(c, c′) = Σ_{y∈H} q̂_c(y) q̂_{c′}(y)/q(y).
- For b ≥ 1, let G = {c : B(c) ≤ b}. Write E_G for expectation under c, c′ i.i.d. conditioned on G.

Then
  TV(Π_k, q^{⊗k}) ≤ P(G^c) + ½ √( E_G[s^k] − 2 E_G[Q^k] + q(H)^k ) + ½(1 − E_G[Q^k]) + ½(1 − q(H)^k),
and on G × G we have 0 ≤ s ≤ b, so s^k ≤ b^k.

**Proof.**
1. **Conditioning on G.** Π_k = P(G) Π^G + P(G^c) Π^{G^c}, where Π^G = E[q̂_c^{⊗k} | c ∈ G]. So TV(Π_k, Π^G) ≤ P(G^c).
2. **Splitting off H.** Let E be the event that some output lies outside H. Write μ = Π^G restricted to H^k and ν = q^{⊗k} restricted to H^k; both are sub-probability measures. Then
   2 TV(Π^G, q^{⊗k}) ≤ ‖μ − ν‖₁ + Π^G(E) + q^{⊗k}(E),
   with Π^G(E) = 1 − E_G[Q^k] and q^{⊗k}(E) = 1 − q(H)^k.
3. **Cauchy–Schwarz.** ‖μ − ν‖₁ ≤ √(∫(μ−ν)²/ν) · √(ν(H^k)) ≤ √(∫ μ²/ν − 2 μ(H^k) + ν(H^k)).
4. **The quadratic term.** Since μ(x) = E_G[∏_i q̂(x_i)] is a mixture, ∫ μ²/ν = E_G[ ∏_{i=1}^k Σ_{y∈H} q̂_c(y) q̂_{c′}(y)/q(y) ] = E_G[s^k], with c and c′ independent. Also μ(H^k) = E_G[Q^k] and ν(H^k) = q(H)^k.
5. **Range of s.** By Cauchy–Schwarz, s ≤ √(B(c) B(c′)) ≤ b on G × G. ∎

**Choices used.** H = {y : p_y ≥ 0.5/L} and b = 4^{1/k}, so s^k ≤ 4 on G × G. The bound is free of the vocabulary-tail blow-up of an unrestricted χ²: tokens with p ≪ 1/L, where q̂/q is astronomically large, are moved into the term ½(1 − ·), which costs only about k·q(H^c).

## Statistical certification (what is estimated and how)
- **Ingredients of U_k(L), per prefix.** P(G^c) uses a Clopper–Pearson upper bound. E_G[s^k] uses a Maurer–Pontil empirical-Bernstein upper bound with range b^k on independent pairs with both copies in G; conditionally on the number of such pairs they are i.i.d. from G × G. E_G[Q^k] uses an empirical-Bernstein lower bound with range 1. All are Bonferroni-corrected.
- **Design term.** P(C) + E[1_B U^+_{M−m}(L')] is the mean of a [0,1]-valued per-run variable, computed from uncapped Image-Wald runs that record per-output costs. The panel mean is certified with an empirical-Bernstein upper bound.
- **Joint validity.** The two families each use δ = 0.005, so the whole bound holds with probability ≥ 0.99.
