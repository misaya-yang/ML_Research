# Depth (support-resolution) theory for simple/floor on power-law tails (box, 2026-12-04 ~20:30 EST)
Status labels: [proved] complete argument here; [draft] argument with a step sketched; [heuristic]; [measured].

## 0. Setting
True law p with regularly varying tail: ν(x) := #{i : p_i > x} ~ A x^{−θ}, θ∈(0,1) (equivalently p_(r) ~ (A/r)^{1/θ}).
p̂_n = empirical law of n valid draws (the "target law" of the G4 pipeline). α = 1+b, b∈(0,1), d = 1−b (α∈(1,2), k=1).
Karlin: K(n) ~ A Γ(1−θ) n^θ; f_1/K → θ.
Per output: floor_simple/M = d·Z_b/Z_α (floor_sup equal within <1% on these laws); Mendo/M = (1+Z_b)/Z_α.

## 1. Floor scaling with depth [proved, standard Karlin-type computation]
Z_α(p̂_n) → Z_α(p) (α > 1 > θ). Z_b(p̂_n) = n^{−b} Σ_i c_i^b, and E Σ_i c_i^b = Σ_i E[Pois(np_i)^b].
* θ > b: E Z_b(p̂_n) ~ A θ J(θ,b) n^{θ−b}, J = ∫_0^∞ E[Pois(y)^b] y^{−θ−1} dy < ∞ (y→0: ~y·y^{−θ−1}; y→∞: y^{b−θ−1}).
  So floor per output → ∞ like n^{θ−b}, and the share of the floor carried by labels with count ≤ k (any fixed k) → 1... more precisely
  the share from labels with p ≤ x (x fixed) → 1 as n → ∞.
* θ < b: Z_b(p̂_n) → Z_b(p) < ∞; the floor converges.
CALM-L N6 contexts: θ ≈ 0.72–0.84 from K(2^20)→K(2^23) (phase/K/theta_k.json); so θ > b at α = 1.25 (b=.25) AND α = 1.5 (b=.5).
Prediction of floor growth exponent: α=1.25: n^{≈0.55}; α=1.5: n^{≈0.30}.

## 2. Isolation and the n→∞ limit at fixed M
q-mass of labels with p ≤ x: Q(x) = Σ_{p_i≤x} p_i^α / Z_α ≈ C_q x^{α−θ}. A label with p_i ≪ x*(M), where M·Q(x*) = 1, is *isolated*:
a batch of M outputs contains such a label with probability ≈ M q_i ≪ 1, and then (with probability → 1) only one.
On p̂_n the new labels have p̂ ~ 1/n, so they are isolated iff M ≪ M*(n) := 1/Q(1/n) ≍ n^{α−θ}.
### 2.1 Lemma W limit [draft → full proof needs a dominated-convergence step]
For θ > b and fixed M: liminf_n E[LW(Y)]/floor_sup(p̂_n) ≥ 1.
Sketch: LW(Y) ≥ Σ_{i isolated in Y} d/p̂_i · 1{only one isolated label in Y} ; E of the right side = (isolated part of floor)·(1 − O(M Q(x))),
and the isolated part is a fraction → 1 of the floor (§1). Since also E LW ≤ E Σ_{i∈Y}(d_i+αMq_i)/p̂_i ≤ floor_sup + O(head):
**LW/floor_sup → 1: for every fixed M, NO exact joint algorithm beats the independent floor asymptotically in depth.**
Crossover for any exact algorithm: a beat by a constant factor requires M ≳ c·M*(n) ≍ n^{α−θ}.
### 2.2 Simple gate limit [draft]
In the isolated regime the batch time is the sum of isolated rare-ticket times (at most one per batch w.h.p.). For a rare label of mass p:
prefix tickets of label i ≈ (M/a_c)·p (k=1 candidates are p-draws), a_c = (1−p_I)L^bΓ(d)Z_α; each type-II ticket takes E min(Exp(p),H)
= Γ(d)L^b p^{b−1}(1+o(1)) (Pareto H, P(H>t)=(L/t)^b), split d : b between success and failure (identity G9, equality case).
Type-I tickets resolve within L. Hence expected time for label i = M p_i^b/Z_α, while its floor share is M d p_i^b/Z_α:
**simple/floor_sup → 1/d (=4/3 at α=1.25, =2 at α=1.5), independent of L.** Same limit for Mendo/floor ((1+Z_b)/(dZ_b) → 1/d),
so simple/Mendo → 1. The excess 1/d − 1 = b/d is exactly the failed-ticket drag (G9 lower bound E[σ;F] ≥ b c p^{b−1} is attained).
### 2.3 Approach rate [heuristic]
ratio(n) ≈ [S_core + (1/d)·T(n)] / [F_core + T(n)], T(n) ∝ n^{θ−b} (isolated floor part):
ratio(n) = 1/d − B·n^{−(θ−b)} asymptotically, i.e. the N7 prereg model a − bN^{−c} with a = 1/d, c = θ − b,
but ONLY once M ≪ M*(n). At α=1.25, M=1024, n≈2^24: M·Q(1/n) is O(1) (not yet isolated), so the curve is still in its
pre-asymptotic bend; at α=1.5 the new labels are already isolated (M*(2^24) ≈ 2^{16.8}/C_q ≫ 1024).
## 3. θ < b (light enough tail)
Floor converges; joint cost per batch ~ E max of M i.i.d. (index γ = α−θ > 1) ~ M^{1/γ}, so the clock part of simple/floor ~ M^{1/γ−1} → 0,
and simple/floor → θ(b)/Z_b(p) (candidate term, §A.2) as M → ∞: a beat exists iff Z_b(p) > θ(b), with a finite crossover M*.
## 4. Both infinite on the true law when θ > b
E_q[1/p] = Σ p^b/Z_α = ∞ and the batch max has tail index γ = α−θ < 1: independent AND joint expected costs are infinite on the
untruncated true law. Any "floor beat" at θ > b is a statement about the truncated/resolved law p̂_n (or a vocabulary cap), and it
disappears as resolution grows, at every fixed M.

## 5. Validation on synthetic laws with known θ (phase/K/zipf*.jsonl, lwdepth_zipf.json; jsim2 pipeline = mscale_a, R=64)
**Floor exponent [measured, matches §1 exactly].** Pure Zipf θ=0.8: Z_b(p̂_n) over 2^16→2^24 grows as n^{0.55} (α=1.25; theory θ−b=0.55)
and n^{0.30} (α=1.5; theory 0.30). θ=0.2 < b: Z_b converges (α=1.5: 20.9, 21.6, 22.1, 22.5, 22.7, 22.8 at 2^16..2^26).
**Mendo/floor → 1/d [proved, trivial; measured 1.333 / 2.000].**
**Lemma W/floor → 1 at fixed M, θ=0.8 (Poissonised E LW, low-noise; MC LW agrees where MC is stable):**
| α | M | 2^16 | 2^20 | 2^24 | 2^26 | 2^28 | 2^30 |
|---|---|---|---|---|---|---|---|
| 1.25 | 128 | 0.27 | 0.59 | 0.83 | 0.90 | 0.94 | 0.97 |
| 1.25 | 1024 | 0.035 | 0.12 | 0.36 | 0.53 | 0.68 | 0.80 |
| 1.25 | 8192 | 0.005 | 0.015 | 0.052 | 0.096 | 0.18 | 0.31 |
| 1.5 | 128 | 0.65 | 0.87 | 0.95 | 0.97 | 0.98 | 0.99 |
| 1.5 | 1024 | 0.21 | 0.63 | 0.86 | 0.92 | 0.95 | 0.97 |
| 1.5 | 8192 | 0.028 | 0.19 | 0.60 | 0.76 | 0.85 | 0.91 |
Crossover scaling M*(n) ∝ n^{α−θ}: ×8 in M is compensated by ≈ 6 octaves at α=1.25 (2^{6·0.45}=6.5) and ≈ 4 octaves at α=1.5
(2^{4·0.7}=7.0), e.g. LW/F ≈ 0.36 at (1024, 2^24) vs 0.31 at (8192, 2^30); ≈0.6 at (1024, 2^20) vs (8192, 2^24). [measured, consistent]
**Simple gate, θ=0.8 pure Zipf, M=1024 (R=64, heavy-tail noise):** α=1.5: 1.10, 1.23, 1.18, 1.47±0.35, 2.49±0.70 (2^16..2^24) → consistent
with the 1/d = 2 limit; α=1.25: 0.185, 0.23, 0.38, 0.49, 0.57 (rising toward 4/3, far from it at 2^24).
θ=0.2 (< b at both α), Zipf with offset r0=300: α=1.5, M=1024 simple/F = 0.78, 0.81, 0.92, 0.88, 0.89, 0.80 (2^16..2^26): converged,
beat persists; LW/F ≈ 0.09–0.17 converged. → the θ vs b = α−1 dichotomy is confirmed.

## 6. CALM-L N6 contexts (8): fitted tails and predictions (pre-registered: PRED_N7_v1_20261204_203443.md, PRED_N7_v2_20261204_205537.md)
* Tail exponent from the deepest per-context data available on the box: K(2^20) (N1 histogram) and K(2^23) (PROGRESS 19:47).
  The 2^24 merged histograms live only on the G4 VM (/content/g4calm/nhist6m); I did not access G4 (standing rule).
  θ_K = log(K23/K20)/log 8 = 0.72, 0.82, 0.77, 0.80, 0.83, 0.79, 0.83, 0.84; calibrated tail θ = 0.74–0.86. The pure spectrum fit at 2^20
  (f_1..f_10) gives θ = 0.64–0.81 and under-predicts K(2^23) by 9–24% → the local exponent is still increasing with depth.
* All 8 contexts have θ > b for α=1.25 and α=1.5 ⇒ by §1–2 the floor beat at any fixed M vanishes as depth → ∞ (limit 1/d for simple, 1 for Lemma W).
* Isolation scale (synthetic laws, M=1024): expected number of batch outputs from labels with p<1/n, M·Q(1/n), median over contexts:
  α=1.25: 18 (2^20), 5.6 (2^24), 3.2 (2^26) — not isolated yet, so the α=1.25 beat decays slowly;
  α=1.5: 1.5 (2^20), 0.24 (2^24), 0.10 (2^26) — isolated, so α=1.5 heads toward 2 quickly.
  M*(n) := 1/Q(1/n) (median): α=1.25: 57 (2^20), 181 (2^24), 322 (2^26); α=1.5: 675, 4.3e3, 1.1e4. Scaling exponent ≈ α−θ as predicted.
* Synthetic-law reproduction (calibrated on K only): 2^24 aggregate 0.195 (meas 0.198), 0.722 (meas 0.730); see PRED v2.
