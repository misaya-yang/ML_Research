# PREREG — certifiable Wald + plugin fill-in hybrid (written 2026-12-05 ~10:50 EST, before any panel certified-bound data)
Exploration disclosed: (i) a feasibility probe of the plugin chi^2 ingredients on 2 prefixes (mistral#5, qwen#3; 1e5 pairs, L=256/1024); (ii) the exact toy verification (toy_exact.log). No panel hybrid-bound numbers had been computed.

## Design H2 (modified hybrid with a clean bound)
Budget n, reserve L_min, slack Δ, threshold n_W = n − L_min − Δ. One iid oracle stream.
1. Before starting exact output j+1 (j completed, S_j draws used), start it only if S_j ≤ n_W ("boundary rule": uses past costs only).
2. A started output runs until done or until total draws hit n − L_min ("cut").
3. If all M done: emit them. Otherwise, with m outputs done, take L' = largest value of the fixed grid G_L = {round(64·2^{j/4})} not exceeding the remaining budget n − (draws used), draw L' FRESH draws, and fill the remaining k = M − m outputs iid from the plugin q̂ ∝ c^α of those L' draws. Outputs randomly permuted (free).
Primary design: L_min = 0.3n, Δ = 0.1n. Secondary: best of the grid L_min/n ∈ {0.15,0.2,0.25,0.3,0.4,0.5} × Δ/n ∈ {0.05,0.1,0.15,0.2} (tuned on the panel; labelled as such).

## Proposition 1 (to be proved in PROPOSITION.md)
TV(H2, q^{⊗M}) ≤ P(cut) + E[ 1{boundary stop, m<M} · U_{M−m}(L') ], where U_k(L) is any upper bound on TV(E_c[q̂_c^{⊗k}], q^{⊗k}) for a plugin from L fresh draws. No selection-bias term (the boundary decision depends only on completed costs; the fill pool is fresh).
## Lemma 2 (computable U_k)
For a deterministic token set H, a per-copy event G = {B(c) ≤ b} with B(c) = Σ_{y∈H} q̂_y²/q_y:
U_k ≤ P(G^c) + ½√(E_G[s^k] − 2E_G[q̂(H)^k] + q(H)^k) + ½(1 − E_G[q̂(H)^k]) + ½(1 − q(H)^k), s = Σ_{y∈H} q̂_y q̂'_y/q_y for independent copies; on G×G, s ≤ b.
Fixed choices: H = {y: p_y ≥ 0.5/L}; b_k = 4^{1/k} (so s^k ≤ 4 on G×G).

## Estimation & certification (family-wise 99%)
- U^+_k(L): per prefix, L ∈ G_L (64…4096, 25 values), k = 1..128, 200,000 independent pairs of plugin copies. P(G^c): Clopper–Pearson upper; E_G[s^k]: empirical-Bernstein (Maurer–Pontil) upper with range 4 on pairs with both copies in G; E_G[q̂(H)^k]: empirical-Bernstein lower. δ = 0.005 split by Bonferroni over 192 prefixes × 25 L × 128 k × 3 quantities.
- Design aggregation: per prefix 40,000 uncapped Wald runs with per-output costs (M=32,128); per-run value v = 1{cut} + 1{bstop}·U^+_{M−m}(L') ∈ [0,1]; panel mean over 64 prefixes; empirical-Bernstein upper with δ = 0.005 / (3 fam × 2 M × 25 n × 24 designs).
- n grid per (family, M): E[T_M]·2^{i/8}, i = −8..16.
- Certified H2 equal-TV budget n^+_ε = smallest grid n with certified panel bound ≤ ε.
- Comparators: pure Wald certified LOWER budget n^−_W(ε) = largest integer n with Hoeffding LCB of panel P(T>n) > ε (stage-A T samples, same Hoeffding family as before); best approximate certified lower budget n^−_A(ε) from the previous run (√2 grid, top-1 projection witness LCB).
- Certified savings: n^−_A/n^+_H2 and n^−_W/n^+_H2. ε ∈ {0.5%, 1%, 2%, 5%}.

## Verification
Exact enumeration (toy_exact.py): output-dependent-cost exact sampler (α ∈ {2,3}), V ∈ {2,3}, M ∈ {2,3}, 200 configurations; Prop 1 must hold in every configuration with exact U and with Lemma 2's U; Lemma 2 must hold for every k. Also report that the naive split hybrid (cut mid-output) violates a fill-only bound (selection bias is real).

## Verdict criteria (M=32/128, 6 cells)
- PASS: at ε = 1%, certified n^−_A/n^+_H2 > 1.5 AND n^−_W/n^+_H2 > 1.2 in ≥ 5/6 cells (primary design).
- KILL: certified n^+_H2 ≥ n^−_W (no certified gain over pure Wald) in ≥ 4/6 cells at both 1% and 0.5%.
- FRAGILE: in between, or PASS only with the tuned design.
- INCONCLUSIVE: if U^+ ≈ 1 everywhere because of estimation radii (resolution failure) rather than the bound itself.
