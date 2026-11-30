# Track 3: rate question. How must the W1-Lipschitz constant L grow with n?
Written 2026-11-27 ~22:15 EST. CPU and paper only; nothing below is an experimental number.

## 0. Summary
For score estimation in sup-norm over log-Hölder balls, the necessary growth (Thm R1) and the sufficient growth (Prop R2) coincide:
  **L_n ≍ (n / log n)^{(d+2)/(2s+d)}.**
Necessity: any estimator whose Lipschitz constant grows more slowly than this cannot achieve the minimax rate. If L_n stays bounded, the estimator cannot be consistent at all.
Sufficiency: KDE at the minimax bandwidth has exactly this Lipschitz constant.
For softmax attention used as a kernel (DiScoFormer Prop. A.3), L ≍ β^{(d+2)/2}, where β is the logit scale (‖W_Q W_K‖). So **β_n must grow like (n/log n)^{2/(2s+d)}**. With fixed weights this is impossible. The Scott-whitening fix provides β_n ∝ n^{2/(d+4)}, which is exactly the s = 2 rate.

**Correction to THEORY_T3_20261127.md.** The sinusoid construction there gives the floor R·L^{-(s-1)/2}. That bound is correct, but in d ≥ 1 it is **not sharp**. The localized-bump construction below gives the sharp floor R·L^{-(s-1)/(d+2)}, which matches fixed-h KDE (L ≍ h^{-(d+2)}, bias ≍ h^{s-1}).

## 1. Setting
- Domain: the torus 𝕋^d.
- Class: F = F_{s,R,b} = { p : ‖log p‖_{C^s} ≤ R, p ≥ b }, with s > 1.
- Estimator: T_n(μ_n, ·) : 𝕋^d → ℝ^d, where μ_n is the empirical measure of n i.i.d. samples.
- Error: e_n(p) = E ‖T_n(μ_n) − ∇log p‖_∞.
- **(Lip_n):** |T_n(μ, y) − T_n(ν, y)| ≤ L_n · W1(μ, ν) for all y, and for all empirical measures μ, ν of size n. (A local version is enough: the bound only needs to hold on an event of probability ≥ 1 − n^{-1}.)

## 2. Theorem R1 (lower bound at every finite n, sharp exponent)
**Statement.** There is c = c(s, d, R) > 0 such that, for every n and every estimator satisfying (Lip_n) with L_n ≥ L_0(s, d, R),
  max_{p ∈ F} e_n(p) ≥ c · L_n^{-(s-1)/(d+2)}.
**Consequences.**
- If L_n = O(1), then F admits no uniformly consistent estimator of this type. This includes every fixed-weight, measure-only transformer.
- Combined with the classical minimax lower bound r_n = (n / log n)^{-(s-1)/(2s+d)} (sup-norm estimation of a C^{s-1} function such as ∇log p): achieving rate r_n requires L_n ≳ r_n^{-(d+2)/(s-1)} = (n / log n)^{(d+2)/(2s+d)}.

**Proof.**
1. *Construction.* Let ψ ∈ C^∞_c(B(0, 1/4)) with ∫ψ = 0, ‖ψ‖_∞ ≤ 1 and ∂_1ψ(0) = 1. Set p_0 ≡ 1 and p_1(x) = 1 + ε ψ(k(x − x_0)), with ε = c_1 R k^{-s}. Then ‖log p_1‖_{C^s} ≤ R once c_1 is small, and ε ≤ 1/2 once k is large, so p_0, p_1 ∈ F.
2. *Score gap.* ∇log p_1(x_0) = εk ∇ψ(0) / (1 + εψ(0)), so its first coordinate is ≥ εk/2. The score of p_0 is 0.
3. *Cheap coupling.* p_0 and p_1 differ only on the ball B = B(x_0, 1/(4k)). By Moser's construction, or Dacorogna–Moser for densities on a ball with equal mass, there is a map Φ with Φ_# p_0 = p_1 and Φ = id off B. The displacement satisfies |Φ(x) − x| ≤ C ε/k: a density perturbation of relative size ε on a domain of size 1/k needs displacement ~ ε × size. The cost is therefore ∫|Φ(x) − x| dp_0 ≤ C (ε/k) · |B| = C' ε k^{-d-1}.
4. *Coupled samples.* Draw x_i ~ p_0 i.i.d. and set x_i' = Φ(x_i), so x_i' ~ p_1 i.i.d. Let μ_n and μ_n' be the two empirical measures. Pairing x_i with x_i' gives W1(μ_n, μ_n') ≤ (1/n) Σ|x_i − Φ(x_i)|, whose expectation is ≤ C' ε k^{-d-1}.
5. *Triangle inequality at x_0.* Using (Lip_n):
   εk/2 ≤ |∇log p_1(x_0) − T(μ_n')(x_0)| + |T(μ_n')(x_0) − T(μ_n)(x_0)| + |T(μ_n)(x_0) − 0|.
   Taking expectations: εk/2 ≤ e_n(p_1) + e_n(p_0) + L_n C' ε k^{-d-1}.
6. *Optimize over k.* max(e_n(p_0), e_n(p_1)) ≥ (ε/2)(k/2 − C' L_n k^{-d-1}). Choose k^{d+2} = 4C' L_n. Then max ≥ (ε k)/8 = (c_1 R/8) k^{1-s} = c · L_n^{-(s-1)/(d+2)}. ∎

**Remark.** The proof never uses n. The floor holds uniformly in n, which is why bounded L means no consistency. The exponent (s−1)/(d+2) is sharp; see R2.

## 3. Proposition R2 (upper bound: KDE attains the matching L_n)
**Setting.** The Gaussian-KDE score is T_h(μ)(y) = ∫(x − y) K_h(y − x) dμ(x) / (h² ∫K_h(y − x) dμ(x)), with K_h = h^{-d} φ(·/h). Write N(μ) and D(μ) for the numerator and denominator integrals.
**(a) Lipschitz constant.** On the event that D(μ) ≥ b/2 for all y (on the torus, after periodizing), T_h satisfies (Lip) with L ≤ C h^{-(d+2)} / b. For an empirical measure this event holds with probability ≥ 1 − n^{-2} whenever h ≥ C (log n / n)^{1/d}.
  - *Proof.* The map x ↦ (x − y) K_h(y − x)/h² has Lipschitz constant ≤ C h^{-d-2}, and x ↦ K_h(y − x) has Lipschitz constant ≤ C h^{-d-1}.
  - By Kantorovich–Rubinstein duality, |ΔN| ≤ C h^{-d-2} W1 and |ΔD| ≤ C h^{-d-1} W1.
  - Also |N| ≤ C h^{-1} D. Then |ΔT| ≤ |ΔN|/D + |N| |ΔD| / D² ≤ C h^{-d-2} W1 / b.
  - The event D ≥ b/2 follows from Bernstein's inequality plus a union bound over an h-net. ∎
**(b) Rate.** Take an order-⌈s⌉ kernel (Gaussian when s ≤ 2) and h_n = (n / log n)^{-1/(2s+d)}. Classical KDE theory gives sup-norm bias O(h^{s-1}) and stochastic error O(√(log n / (n h^{d+2}))). Since p ≥ b, these transfer to ∇log p. So the score error is O(r_n), and L_n ≍ h_n^{-(d+2)} = (n / log n)^{(d+2)/(2s+d)}. This matches R1. ∎
**(c) Fixed h.** L = O(h^{-(d+2)}) and the bias floor is ≍ h^{s-1} = L^{-(s-1)/(d+2)}, exactly the R1 floor. In this sense a measure-Lipschitz estimator is no better than a fixed-bandwidth KDE. The CPU check (theory_check.py) found the floor ∝ h^{0.99} for s = 2 and h^{1.88} for s = 3.

## 4. Corollary R3 (what this means for attention)
**Claim.** A softmax head that realizes a Gaussian kernel through the squared-norm feature (DiScoFormer Prop. A.3) has logits −β‖y − x‖²/2, so its effective bandwidth is h = β^{-1/2}. By R2(a), L ≍ β^{(d+2)/2}. By R1, minimax-rate consistency needs β_n ≳ (n / log n)^{2/(2s+d)}.
**Consequences.**
- With bounded weights, β is bounded, so a measure-only DiScoFormer has an asymptotic floor ≍ β^{-(s-1)/2}.
- Scott-whitening multiplies coordinates by c_n = n^{1/(d+4)}, so β_eff = c_n² β_0 = n^{2/(d+4)} β_0. This equals the R1-required rate for s = 2 (2s + d = d + 4), up to the log factor.
- A log n token feature only helps if the network can turn log n into a logit scale that grows polynomially. With bounded weights, an MLP is Lipschitz in its inputs, so its output can grow at most linearly in log n. That gives β_n = O(log n), which is far too slow. **Prediction for M2:** it should not cure the floor asymptotically. This was not pre-registered as a gate; it is recorded here before results are seen (22:15 EST).
- **Caveat (general multi-layer transformers):** the bound applies to any architecture whose overall W1-Lipschitz constant is bounded. Deep networks with bounded weights have L ≤ Π (layer constants) < ∞, so they are covered. The exact constants are not computed.

## 5. Open items (honest)
- **Moser displacement bound** (|Φ − id| ≤ C ε/k with support in B): this is standard for C^1-close densities on a ball with equal mass (Dacorogna–Moser 1990). A written appendix proof is still needed.
- **R1 in L²(p) norm:** the same construction works. The error is then integrated over the bump, so the exponent changes. This has not been derived.
- **Upper bound under general attention:** only the Gaussian-kernel head is analyzed. Learned multi-scale heads (DiScoFormer's head specialization) could have better constants, but by R1 the exponent cannot be better.
