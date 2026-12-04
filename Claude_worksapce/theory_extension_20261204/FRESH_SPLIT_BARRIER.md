# Discarding the integer proposal transcript imposes a near-integer cost barrier

Fix computable exponents a>b>0 for which the stated proposal exists. Consider a stationary, regenerative label-only class: each attempt obtains Y with mass p_y^b/Z_b, discards all other proposal information, and uses a gate with fresh independent IID full labels and internal randomness. The gate can read arbitrary full labels, use arbitrarily many calibration draws and take an unbounded stopping time. It can only accept Y or restart the attempt. The output sampler must be exact and almost surely terminate on all countable inputs; all draws are charged. Numerical choices based on the proposal trace, or reuse of it in the gate, are excluded.

**Theorem.** Every such algorithm's gate calls alone cost at least ceil(a−b) R in expectation per delivered output, where R=Z_(a−1)/Z_a. In particular, for an upper integer h≥2, a=h−d with 0<d<1 and b=k=h−1, the optimal cost *inside this class* on U_N is Θ_h(N), uniformly in d. Using the prior unrestricted uniform phase theorem, for fixed h the sharp class-to-unrestricted gap is

    Θ_h( 1 / [N^(−1/h)+d] ).

It can grow as N^(1/h), e.g. d=1/N. At fixed d bounded away from zero this does not give a diverging gap; full-label gates can then attain the correct order.

## Proof

Write δ=a−b>0. Let A_y(p) be the acceptance probability of a fresh gate given candidate y, and C(p)>0 its mean success probability under the proposal law. By independent restarts and target exactness,

    (p_y^b/Z_b) A_y / C = p_y^a/Z_a,
    so A_y = c(p) p_y^δ,  c(p)=C Z_b/Z_a.

Since A_z≤1 at every positive label z, c(p)≤p_max^(−δ). Thus if only p_y shrinks and at least one other label retains positive limiting mass, then A_y=O(p_y^δ). Any finite accepted gate transcript with j<δ occurrences of y would contribute Ω(p_y^j) after this change of law, a contradiction. The gate receives only y and not the proposal history, so all other letters on that transcript can be kept positive in the change of law. Positive acceptance in the point-mass case is handled by adding a new support label in the universal model. Integrating over internal coins is legitimate since the label transcript is finite and countable. Every accepting gate thus has at least ceil(δ) fresh y occurrences.

Stopped counting with a predictable next-draw event gives E_p[C_y | proposal y]=p_y E_p[T_gate | proposal y]. The expected count is at least ceil(δ) A_y. Multiply by the proposal masses, sum, and divide by C using the regenerative attempt identity. The result is

    E[total gate draws] ≥ ceil(δ) Σ_y q_a(y)/p_y = ceil(δ)R.

For U_N, R=N, proving the lower bound. With k=h−1, the established order-k Wald gate's cost on U_N is

    kN + (k/μ_k)^β N^β K_k,  β=1−d,

where μ_k and an order-k collision-scale integer sampler K_k are Θ_k(N^(1−1/k)). The added term is O_h(N^(1−1/k+β/k))≤O_h(N), with the constants uniform in β∈(0,1). At k=1 this reads N+N^β. For fixed h, the previously proved unrestricted scale H_h(N)+dN is Θ_h(N^(1−1/h)+dN); divide to get the class gap.

## Why this is a different separation

On the previous rare-head family at fixed exponent, a full-label fresh gate can beat match-only thinning while still discarding the integer proposal history. Here the exponent approaches the next integer and even identically distributed, full-label, fresh-gate attempts cannot close the gap. The matching unrestricted uniform algorithm uses a joint ticket denominator and relaxes the requirement of first producing a standalone integer candidate; it does not evade the lower bound inside its hypothesis.
