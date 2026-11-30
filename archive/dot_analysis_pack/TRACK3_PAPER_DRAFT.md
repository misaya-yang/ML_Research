# In-Context Estimators Must Know n
*Draft v0, 2026-11-27 (EST). Theory complete on paper. Every experimental number is a placeholder `[[...]]` until Kaggle run `track3-dsf-kg1-20261127-d4c1` (version 2) finishes.*

## Abstract
Train-once transformers that read a dataset and return its density or score ("in-context estimators") now beat kernel density estimation (KDE) across dimensions and sample sizes (DiScoFormer, ICML 2026 Oral). Their authors leave open whether such estimators are consistent. We show that the answer depends on a variable these architectures never see: the sample size n.

A permutation-equivariant transformer without positional encodings or count tokens computes a function of the empirical measure alone. With bounded weights it is Lipschitz in W1. We prove that any such W1-Lipschitz score estimator suffers a worst-case asymptotic error floor ≍ R·L^{-(s-1)/(d+2)} over log-Hölder classes, so it is inconsistent. Moreover, reaching the minimax rate requires the Lipschitz constant to grow as L_n ≍ (n/log n)^{(d+2)/(2s+d)}, and this growth is both necessary and sufficient.

A one-line change, rescaling whitened inputs by n^{1/(d+4)}, makes the same fixed-weight architecture contain a consistent estimator. In a pre-registered experiment, measure-only and n-aware variants are trained identically on Gaussian mixtures. The result is [[VERDICT: floor observed / not observed at n ≤ 2^14; n-aware fix effect]].

## 1. Introduction (problem-discovery framing)
**The belief.** In-context estimators are sold as nonparametric estimators "that generalize across distributions and sample sizes without retraining" (DiScoFormer abstract). Their own conclusion, however, concedes: "Unlike KDE with a well-chosen bandwidth, DiScoFormer has no proven asymptotic guarantees; closing this gap is an interesting open question" (p.10).

**The observation (one sentence with a number).** Duplicate every point of the input: a KDE with Scott's rule changes its bandwidth by a factor 4^{-1/(d+4)}. DiScoFormer's output changes by 5×10^{-5} relative, which is floating-point noise. It cannot tell n samples from 4n.

**The hidden degree of freedom.** This is not a training artifact. Three ingredients make the output a function of μ_n = (1/n)Σδ_{x_i}:
- softmax attention, which normalizes over tokens;
- token-wise MLPs and LayerNorm;
- whitening by the empirical mean and covariance.

Every classical consistent estimator, by contrast, ties its resolution to n through a bandwidth h_n, a number of neighbours k_n, or a sieve size. A measure-only map can only infer n from the granularity of μ_n, and a bounded-weight network resolves granularity only down to a fixed scale.

**From concern to theorem.** We make "fixed scale" precise with the W1-Lipschitz constant L of the estimator. Prior work proves exactly this regularity for measure-to-measure transformers (arXiv:2610.07717). That regularity alone gives convergence to the estimator's *own* population limit, T(μ_n) → T(p). It does not give convergence to the truth. Our two-point construction shows that T(p) cannot equal ∇log p across a smoothness class.

**Contributions.**
1. **Theorem 1:** a sharp, n-uniform error floor ≍ L^{-(s-1)/(d+2)} for any W1-Lipschitz in-context score estimator. Bounded-weight, measure-only transformers are therefore not uniformly consistent.
2. **Theorem 2:** the necessary and sufficient Lipschitz growth for minimax-rate estimation is L_n ≍ (n/log n)^{(d+2)/(2s+d)}. For an attention head acting as a kernel, the logit scale must grow as β_n ≍ (n/log n)^{2/(2s+d)}.
3. **Proposition 3:** a one-line fix (Scott-whitening) yields a fixed-weight architecture that contains a consistent estimator.
4. **A pre-registered controlled experiment:** the same model, with and without an n-channel, on fine-structure targets out to n = 2^14.

**Pre-empting the skeptic.** "DiScoFormer's error keeps decreasing up to n = 2^17 (their Table 2)." This is compatible with our results. The floor scales with the target's roughness R and is small for smooth, broad mixtures. Theorem 1 is a worst-case statement over a class. Our experiment tests whether the floor is visible on in-family targets with fine structure.

**Related work.**
- Measure-to-measure transformer stability: 2610.07717.
- DiT in-context minimax rates with resources growing with n: 2610.05333. This is consistent with Theorem 2, which shows that such growth is unavoidable.
- In-context density estimation: ICED, 2608.09348.
- Amortized KDE bandwidth: 2608.20445. Its output is an explicit h(n), so it is n-aware by design.
- Classical KDE and score estimation.

## 2. Setup
- **Domain and class.** Domain 𝕋^d. Class F_{s,R,b} = {p : ‖log p‖_{C^s} ≤ R, p ≥ b}, with s > 1.
- **Estimator.** An in-context score estimator is T: P(𝕋^d) × 𝕋^d → ℝ^d evaluated at μ_n.
- **Assumption (Lip).** sup_y |T(μ,y) − T(ν,y)| ≤ L·W1(μ,ν). A local version, holding on a high-probability event, suffices.
- **Fact (measure-only).** Consider an encoder with no positional encodings and no count or sink tokens, in which every n-dependence enters through softmax-normalized attention, token-wise maps, or moments of μ_n. Then T(X) = T(μ_n). Duplication invariance follows immediately and is checked numerically (G0).
- **Fact (Lip).** With bounded weights on a compact domain, each layer is W1-Lipschitz, so the composition is too (cf. 2610.07717 for the sub-Gaussian, Hölder version).

## 3. Theorem 1 (error floor), with proof
**Theorem 1.** There exist c, L_0 > 0, depending only on (s, d, R), such that for every n and every estimator satisfying (Lip) with L ≥ L_0:
  max_{p∈F} E‖T(μ_n) − ∇log p‖_∞ ≥ c·L^{-(s-1)/(d+2)}.
In particular, the estimator has a positive asymptotic floor uniformly in n.

**Proof.**
1. *Construction.* Fix ψ ∈ C_c^∞(B(0,1/4)) with ∫ψ = 0, ‖ψ‖_∞ ≤ 1 and ∂_1ψ(0) = 1. Let p_0 ≡ 1 and p_1 = 1 + εψ(k(·−x_0)), with ε = c_1 R k^{-s}. For c_1 small and k large, both densities lie in F.
2. *Score gap.* The first coordinate of ∇log p_1(x_0) is εk/(1+εψ(0)) ≥ εk/2, while ∇log p_0 = 0.
3. *Cheap coupling.* p_0 and p_1 have equal mass on B = B(x_0, 1/(4k)) and coincide outside it. By the Dacorogna–Moser construction there is a map Φ with Φ_#p_0 = p_1, Φ = id off B, and |Φ − id| ≤ Cε/k. Its transport cost is ∫|Φ(x) − x| dp_0 ≤ C'εk^{-d-1}.
4. *Coupled samples.* Draw x_i ~ p_0 i.i.d. and set x_i' = Φ(x_i). Then x_i' ~ p_1 i.i.d., and E W1(μ_n, μ_n') ≤ E (1/n)Σ|x_i − Φ(x_i)| ≤ C'εk^{-d-1}.
5. *Triangle inequality at x_0.* With e_j the expected sup-error under p_j:
   εk/2 ≤ e_1 + e_0 + L·C'εk^{-d-1}.
6. *Optimize over k.* Choose k^{d+2} = 4C'L. Then max(e_0, e_1) ≥ εk/8 = (c_1R/8)k^{1-s} = c·L^{-(s-1)/(d+2)}. ∎

**Remark (simpler, weaker version).** A global sinusoid p_ε = 1 + ε sin(kx_1) has W1 ≤ ε/k and score gap εk. This gives the floor R·L^{-(s-1)/2}, which is valid but not sharp for d ≥ 1.

## 4. Theorem 2 (the rate of L_n) and Proposition 3 (the fix)
**Theorem 2.**
- (i) *Necessity.* If T_n satisfies (Lip_n) and achieves sup-norm risk O(r_n) over F, with r_n = (n/log n)^{-(s-1)/(2s+d)} (the minimax rate), then L_n ≳ (n/log n)^{(d+2)/(2s+d)}.
- (ii) *Sufficiency.* KDE with an order-⌈s⌉ kernel and h_n = (n/log n)^{-1/(2s+d)} achieves rate r_n, and with high probability has L_n ≍ h_n^{-(d+2)}.

**Proof.**
- (i) Theorem 1 holds at every n. Set c·L_n^{-(s-1)/(d+2)} ≤ C·r_n and solve for L_n.
- (ii) *Lipschitz constant.* Write T_h = N/D for the numerator and denominator integrals.
  - By Kantorovich–Rubinstein duality, |ΔN| ≤ Ch^{-d-2}W1 and |ΔD| ≤ Ch^{-d-1}W1.
  - Also |N| ≤ Ch^{-1}D.
  - On the event D ≥ b/2 we get |ΔT| ≤ |ΔN|/D + |N||ΔD|/D² ≤ C h^{-d-2} W1 / b.
  - This event holds with probability ≥ 1 − n^{-2} when h ≥ C(log n/n)^{1/d}, by Bernstein's inequality and a union bound over an h-net.
- (ii) *Rate.* Classical KDE theory gives bias O(h^{s-1}) and stochastic error O(√(log n/(nh^{d+2}))). Since p ≥ b, these transfer to ∇log p. ∎

**Corollary (attention).** A Gaussian-kernel head with logits −β‖y−x‖²/2 has h = β^{-1/2}, so L ≍ β^{(d+2)/2}. Minimax rates therefore need β_n ≳ (n/log n)^{2/(2s+d)}. Bounded weights force β = O(1), and hence a floor.

**Proposition 3 (Scott-whitening).** Replace u = Ŝ^{-1/2}(x − μ̂) by x̃ = n^{1/(d+4)}u. DiScoFormer's Prop. A.3 shows that one residual cross-attention block, given the squared-norm feature, computes exactly the Gaussian-KDE score with a fixed bandwidth h_0 in its input coordinates. In the original coordinates this is KDE with bandwidth matrix h_0² n^{-2/(d+4)} Ŝ, i.e. Scott's rule, which is consistent for s ≥ 2. So the modified fixed-weight class contains a consistent estimator, and its effective β grows as n^{2/(d+4)}, exactly the Theorem 2 rate at s = 2.

**Proof.** Substitute x̃ into Prop. A.3. The logit −‖ỹ − x̃‖²/(2h_0²) equals −(y−x)^T Ŝ^{-1}(y−x)/(2h_0² n^{-2/(d+4)}). Consistency of Scott-rule KDE for densities in C² bounded below on 𝕋^d is classical. ∎

**Note on a log n feature (arm M2).** A bounded-weight MLP is Lipschitz in its inputs, so it can turn log n into a logit scale of at most O(log n). That is too slow by Theorem 2. Our prediction, recorded before the results at 22:15 EST, is that M2 does not cure the floor asymptotically.

## 5. CPU check
For the population limit of fixed-h Gaussian KDE on sinusoidal perturbations, the worst-case floor over the class scales as h^{0.986} for s = 2 (theory: 1) and h^{1.88} for s = 3 (theory: 2), for h ∈ [0.0125, 0.2] (track3/theory_check.json). Since L ≍ h^{-(d+2)}, this is consistent with the matching exponent in Theorems 1 and 2.

## 6. Pre-registered experiment (frozen 2026-11-27 19:55 EST; sha256 03e447a7…)
**Arms.** All three share 4 self-attention encoder layers and 2 cross-attention blocks, d_model = 128, 8 heads, with identical seeds, data stream and 40-minute T4 budget.
- M0: DiScoFormer-like, measure-only.
- M1: Scott-whitened.
- M2: log n feature.

**Baselines.** KDE with Scott's rule; KDE with the oracle bandwidth per n.

**Data.**
- Dimensions d ∈ {1,2}.
- Training: GMMs with 1–10 components, per-dimension standard deviations log-uniform in [0.05,1], n ∈ 2^5..2^10.
- Test families (both inside the training support): "paper" (std ∈ [0.447,1]) and "fine" (std ∈ [0.05,0.15]).
- Test sizes: n ∈ 2^6..2^14. Values above 2^10 are 16× extrapolation.
- 64 GMMs × 256 queries per cell.
- Metric: relMSE in whitened coordinates.

**Gates.**
- G0: M0 duplication invariance ≤ 1e-3.
- G1: M0 ≤ Scott-KDE at n = 2^9 on the paper family.
- G2 (floor): ρ_M0 ≥ 0.8 and ρ_oracleKDE ≤ 0.6, where ρ = relMSE(fine, 2^14)/relMSE(fine, 2^10).
- G3 (fix): min(ρ_M1, ρ_M2) ≤ 0.8·ρ_M0, and the best n-aware relMSE at 2^14 ≤ 0.8 × M0's.

**Verdicts.**
- PASS: G0, plus G1–G3 in both d.
- PARTIAL_PASS: G3 fails in at least one d.
- KILL_practical_floor: ρ_M0 ≤ 0.6 in both d.
- INCONCLUSIVE: anything else.

**Why this control decides between the hypotheses.** The arms differ only in whether n enters the input. The two candidate explanations predict different outcomes:
- "M0 adapts through granularity" (H0) predicts ρ_M0 ≈ ρ_KDE.
- "Measure-Lipschitz floor" (H1) predicts ρ_M0 ≈ 1 while oracle-KDE keeps improving.

## 7. Results (KG1 v2, Kaggle 2×T4, 2026-11-27 21:25–23:28 EST; numbers from results.json)
**Pre-registered verdict: INCONCLUSIVE.**

| | d=1 | d=2 |
|---|---|---|
| G0 duplication (M0) | 1.29e-5 PASS | 1.84e-5 PASS |
| G1: M0 vs Scott-KDE (paper, 2^9) | 0.0815 vs 0.1936 PASS | 0.1140 vs 0.3214 PASS |
| ρ_M0 / ρ_oracleKDE (fine, 2^14 vs 2^10) | 1.377 / 0.284 → G2 PASS | 0.7997 / 0.500 → G2 FAIL (by 0.0003) |
| G3: ρ_M1, ρ_M2; relMSE at 2^14 (M0 / M1 / M2) | 4.08, 2.02; 0.114 / 0.204 / 0.147 → FAIL | 1.92, 1.05; 0.095 / 0.198 / 0.106 → FAIL |

**Findings.**
- On fine-structure targets, M0 stalls beyond its training range: in d=1 it stays at 0.10–0.13 for n = 2^11 to 2^14, while oracle-KDE falls from 0.286 to 0.106 and overtakes M0 at 2^14.
- M0's effective bandwidth keeps shrinking with n and tracks the oracle bandwidth. So the stall at these scales is not a frozen resolution.
- Input-level n-channels (M1, M2) extrapolate worse than M0.
- Caveat: each n used a different set of target GMMs, which inflates ρ (the 2^10 set was easier for all arms). The follow-up KG2 uses nested samples.

## 8. Limitations
- The theorems are worst-case over a class. They do not assert a floor on any specific smooth target.
- The Lipschitz assumption is global (or high-probability local). The multi-layer constants of trained models are not estimated.
- The Moser displacement lemma is cited, not reproved.
- The experiment is small: 800K parameters, d ≤ 2, n ≤ 2^14.
