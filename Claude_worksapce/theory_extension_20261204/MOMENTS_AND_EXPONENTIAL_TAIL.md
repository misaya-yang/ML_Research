# Fractional powering: sharp polynomial moments and the exponential-tail phase transition

This addendum uses the same universal, sample-only model as the main theory: arbitrary unknown countable IID law p, an eventually exact draw from q_i=p_i^α/Z_α, α>1, all source draws counted. For powers t≤0, Z_t sums only over positive-mass labels (possibly infinite). These are hand proofs, not Lean-checked full theorems.

## 1. All polynomial moments of order s≥1, with one algorithm

Fix noninteger α=k+β, 0<β<1, d=1−β. For every real s≥1,

    inf_A E_p[T_A^s] ≍_(α,s) Z_(α−s)(p) / Z_α(p),

where A must be universally exact and the upper bound is simultaneously attained, with constants depending on α,s, by the same order-k Wald gate with a fixed-k collision CFTP integer proposal (raw proposal if k=1). In particular the moment is finite for some universal algorithm iff Z_(α−s) is finite. On infinite positive support the α-th moment is infinite for every algorithm even when the mean is finite. For p_i∝i^(−γ), γ>1, the threshold is s<α−1/γ.

**Lower bound.** A terminal trace returning i contains at least k+1 copies of i, by shrinking p_i and comparing the trace's integer order with α. Tilt its mass by t>1 before renormalization, with D=1+(t−1)p_i. In the trace likelihood the numerator is at least t^(k+1); conditional Jensen applied to D^(−T) and the exact output ratio gives E[T|X=i]≥(d+α q_i)/p_i when t↓1. This bound also holds if the conditional mean is infinite. Jensen for s≥1 gives E T^s≥d^s Σ q_i p_i^(−s)=d^s Z_(α−s)/Z_α. All constants are for fixed α and s.

**Cost of primitive blocks.** Let μ=E[first k-collision], λ=Z_k^(1/k). For fixed k, μ≍_k1/λ, and every s-th norm of this waiting time is O_(k,s)(μ): in an independent block of length ceil(2μ), the chance of at least one k-collision is ≥1/2 by Markov. The same geometric blocking works for the number of CFTP maps, whose uniformly bounded mean at fixed k is the prior collision-map bound. Constancy on an independent group of maps suffices for constancy of the containing composition. Each new map's length is independent of whether that map is requested, even though it can depend on the map it produces. Minkowski over requested maps proves ||K||_s=O_(k,s)(μ) for integer-proposal draw count K. For k=1 both costs equal one.

**Gate moments.** The stopped k-collision coin for label i has bias w=(μ/k)p_i. Mendo's power factory requests its ℓ-th independent coin only with probability

    (1−w)^(ℓ−1) Π_(j=1 to ℓ−1)(1−β/j)
      ≤ exp[−w(ℓ−1)] ℓ^(−β).

By Minkowski over reached blocks and the primitive block norm, ||gate_i||_s≤C_(α,s) μ w^(−1+β/s). No independence between a block's length and its returned coin is assumed. Consequently, with one-round cost C and acceptance A=(μ/k)^β Z_α/Z_k,

    E[C^s]/A ≤ C_(α,s)[ μ^(s−β)Z_k/Z_α + Z_(α−s)/Z_α ]
              ≤ C'_(α,s) Z_(α−s)/Z_α.

For the last step, μ≍1/λ and Z_(α−s)≥λ^(α−s) by monotonicity of positive power norms when the exponent is positive, and by p_max≤λ when it is nonpositive. Here R=Z_(α−1)/Z_α=E_q[1/p_i], so R^s≤Z_(α−s)/Z_α. The established Wald mean gives E[C]/A=O_α(R).

**All retries counted.** Let C be the cost of one round, A its success probability, and F its failure indicator. For the cost truncated to n rounds, write T_n=C+F T'_(n−1), where T'_(n−1) is independent of (C,F), not merely of C conditional on failure. For s>1 set M_n=E[T_n^s]; it suffices to consider the case E C^s<∞. For x,y≥0,

    (x+y)^s ≤ y^s + c_s (x^s + x y^(s−1)),   c_s=s·2^max(s−2,0).

Indeed, integrate s(y+t)^(s−1) from 0 to x and use (y+t)^(s−1)≤2^max(s−2,0)(y^(s−1)+t^(s−1)). Set x=C and y=F T'_(n−1). Keeping coefficient one on the future cost and applying Lyapunov's inequality,

    M_n ≤ (1−A)M_(n−1) + c_s [E C^s + E(CF) M_(n−1)^(1−1/s)].

On a common sequence of rounds T_(n−1)≤T_n, so A M_n≤c_s [E C^s + E C·M_n^(1−1/s)]. If the mixed term on the right exceeds A M_n/2, divide by M_n^(1−1/s); otherwise A M_n≤2c_s E C^s. This yields M_n≤2c_s E C^s/A+(2c_s E C/A)^s uniformly in n. Monotone convergence gives the same bound for E T^s. For s=1 use the renewal mean in place of the inequality. We do not assert the matching upper for 0<s<1.

## 2. Exponential moments: an exact support/exponent classification

For fixed p there exists a universally exact sampler having some finite positive exponential moment of T **iff α is an integer or p has finite positive support**. For noninteger α and infinite positive support the obstruction holds even conditional on any fixed positive-mass output i.

Fix a positive atom j of mass p_j<1 and hold the conditional law r on the other labels fixed while replacing the mass of j by z. Nonnegative endpoint coefficients a_(u,v) sum the internal-randomness weight of output-i terminal traces with u non-j draws and v draws of j, including the products of the r-label masses. Exactness for every z∈(0,1) gives

    q_i(z) = Σ_(u,v) a_(u,v)(1−z)^u z^v.

If E_p[e^(s(T−N_j)) 1{X=i}] were finite for (1−p_j)e^s>1, the coefficients would be summable at ((1−p_j)e^s,p_j). Therefore the series converges absolutely and uniformly on a complex neighborhood of z=0 and is analytic there. But for i≠j, the exact target is r_i^α/[Z_α(r)+(z/(1−z))^α]; for i=j its numerator is (z/(1−z))^α. Both have a nonzero noninteger power at zero. Contradiction. On infinite support take arbitrarily small p_j, giving no positive exponential moment for every positive output. On finite nondegenerate support it also proves the far-tail bound limsup_n Pr(T≥n|X=i)^(1/n)≥1−p_min. This is not an every-budget or fixed percentile bound.

For the converse, at integer α, reject independent α-tuples until all labels agree; the attempt succeeds with positive Z_α and the number of rounds is geometric. On finite support at noninteger α, take raw k-equal attempts followed by the Mendo fractional gate. For a fixed p the gate draw count is dominated by the time to a first match with probability ≥p_min. A round has a local exponential moment and positive success probability; by continuity there is a small positive s with E[e^(sC)1_fail]<1. Independence of restarts gives a finite exponential moment of the total time. This algorithm needs neither p_min nor support size at runtime.

## 3. Nonasymptotic consequence for empirical spectra

Put t>0 and p_i>0. From the stopped-likelihood event bound in UNIFORM_DEADLINE_THEOREM.md, on the region where its right side is positive one can choose the single-atom tilt d/(t p_i). This yields

    Pr_p(T>t) ≥ Σ_i q_i [1−(e t p_i/d)^d]_+.

Integrating via s∫t^(s−1)Pr(T>t)dt gives E T^s≥[d/(s+d)](d/e)^s Z_(α−s)/Z_α for every s>0, also valid when this is infinite. The tilt bound applies to real t by T≤floor(t) and exponent monotonicity. On answer pools this supplies a diagnostic under the empirical law, not a guarantee about the unseen true distribution. It is unrelated to grading accuracy or GPU wall-clock by itself.

At α=2.75, second-moment feasibility depends on Z_0.75/Z_2.75, not just mode mass or ESS. No finite IID answer bank can certify this uniformly over spectra: add total mass ε to unseen labels (rescale the old law by 1−ε). The probability that n draws never see this change is (1−ε)^n, while distributing ε across M new labels adds ε^0.75 M^0.25 to Z_0.75, arbitrarily large. An unseen infinite Zipf tail of exponent in (1,4/3] can make this moment infinite. This is why empirical replay is useful for the measured panel but cannot by itself certify population tail moments.
