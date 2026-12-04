# P5: a matching all-order theorem on bounded normalized-moment spectra

Fix constants 1<t<2 and C≥1. Consider **all** countable laws p with maximum mass m and ∑_i(p_i/m)^t≤C. There need not be a unique maximum, a finite support, a lower bound on positive masses, a geometric spectrum, or a separation between adjacent masses. For every noninteger a>2 simultaneously, one sample-only universal exact algorithm with a **fixed order-two gate even at arbitrarily large a** obeys

    E_p T ≤ A_(t,C) [F_a(p)+(ceil(a)−a)R(p)],

where R=Z_(a−1)/Z_a and F_a is the real-order version of the known integer functional. The prior universal lower bound is (log 2/24)[F_a+dR]. Constants in the new upper bound are independent of p and a. The algorithm does not need t or C. This gives a matched analytic characterization on the entire spectrum class, not the unresolved all-law statement.

Example: the class includes every Zipf law of index u>1 and every truncation of it, uniformly through u↓1, since ∑_i(p_i/m)^t≤ζ(t). It includes non-Zipf spectra with multiple maxima, irregular small masses, and arbitrary support. Indeed, bounded normalized moment implies an envelope p_(j)/m≤(C/j)^(1/t) but does not require approximate shape.

## Proof

Let k=floor a≥2, β=a−k, d=1−β, and M_s=Z_s/m^s. Take the prior universal integer batch proposal of expected cost K_k≤265 F_k and attach the independent order-two stopped Wald gate. This is universally exact. Its exact expected cost is

    U = 2R + (2/μ_2)^β (Z_k/Z_a) K_k,

where μ_2 is the first two-collision mean. By the prior collision lower bound μ_2≥2/(e||p||_2),

    (2/μ_2)^β (Z_k/Z_a)
        ≤ (e m M_2^(1/2))^β m^(−β) (M_k/M_a)
        ≤ e C^(3/2).

Here 1≤M_a≤M_k≤C, k≥2. If a−1≥t then 2R≤2C/m≤C F_a, where F_a≥a/m when the target top mass exceeds 1/2. For the diffuse branch F_a=a/[m(M_a^(1/a)−1)]≥a/[m·max(1,C^(1/2)−1)], so in this branch also 2R≤A_C F_a. If a−1<t then a<3, k=2, and d=3−a>2−t, so 2R≤2 dR/(2−t).

It remains to compare F_k and F_a. For point masses F_k=k/m and F_a=a/m. Otherwise remove any one largest atom, put S_s=M_s−1>0 and b_s=−log S_s. Log-convexity between t,k,a yields

    b_a ≤ (1+(a−k)/(k−t)) b_k + ((a−k)/(k−t)) log C.

Let L=1/(2−t). The coefficient (a−k)/(k−t) is ≤L uniformly in k,a. In the majority branch S_s<1, F_s=m^(−1) max(s,s²/(1+b_s)). In the diffuse branch S_s≥1, F_s=s/[m(exp(log M_s/s)−1)].

- If k and a both have a majority then b_k≥0, so 1+b_a≤(1+L+L log C)(1+b_k) and monotonicity of k≤a gives F_k≤(1+L+L log C) F_a.
- If k is diffuse and a has a majority then b_k≤0, so b_a≤L log C and F_a≥a²/[m(1+L log C)] whereas F_k≤k²/(m log 2).
- If a is diffuse then k is diffuse. Here log 2≤log M_a≤log C and, by exp(u)−1≤u exp(u), F_a≥a²/[m sqrt(C) log C]; F_k≤k²/(m log 2). This case requires C≥2.
- The remaining ordering is impossible since S_s decreases in s.

Thus U≤A_(t,C)(F_a+dR) on this class. The matching prior bound follows by combining the finite-transcript fractional lower bound dR with the stopped real-power instance lower bound (log 2/12)F_a. No density value, support, or moment bound is supplied to the sampler.

## Order two is the smallest fixed order that works on this class

For every C>1, take a sequence of one head of mass m→0 and M=ceil(m^(−L)) equally weighted tails, where L is large enough that L(t−1)>t and L(a−2)>a−1 for a=11/4. Then M_t→1, M_(a−1)→1, M_k→1 and M_a→1. Hence these laws eventually belong to the claimed class, F_a+dR=Θ(1/m), and the upper bound just proved achieves Θ(1/m).

The order-one Wald gate is the match-only gate, and its exact cost is R+(Z_k/Z_a)K_k. Every universal integer proposal must spend Ω(1/m) here by the k-sighting witness, while Z_k/Z_a=Θ(m^(−β)). Therefore its cost is Ω(m^(−1−β)), and its ratio to OPT diverges. This minimality is specific to the order-r Wald gate, not an impossibility theorem for all possible algorithms.

## Limits

This is genuinely an all-order result on a wider class, not a proof for arbitrary spectra (the normalized moment can diverge along a hard input sequence). It treats a>2; the uniform-in-a claim on (1,2) near its right endpoint is not made. It also does not make the fixed-exponent competitive factor smaller than ten. On a single point mass the upper is no substitute for the known exact optimum ceil(a).
