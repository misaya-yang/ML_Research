# Fractional exact powering: the intermediate deadline exponent on uniform inputs

**Status.** New consequence of the exact weighted two-clock construction in the Pro snapshot `b181f44`. This is about the CDF of the completion time of an *eventually exact* sampler, not universal conditional exactness of a bounded rule. It does not resolve arbitrary-spectral expected cost (P5), the pre-collision deadline regime, or the Wald competitive constant (P4).

## Statement

Fix computable noninteger a>1, h=ceil(a)≥2, d=h−a∈(0,1), k=h−1. The sampler sees only IID labels from an unknown countable p, uses independent randomness, and must eventually output q_a(x)∝p_x^a for every p. Count all raw IID draws. Write U_N for the uniform law on N labels and s=N^(1−1/h).

1. For every universally exact sampler, every p, every label x with p_x>0, every bounded w_i≥1, and every integer n≥0,

       Pr_p(T≤n | X=x) ≤ (sum_i p_i w_i)^n / [w_x^d sum_i q_a(i) w_i^a].

   The same inequality without the normalization raised to n bounds the conditional Laplace transform E_p[(sum p_i w_i)^(-T) | X=x]. In particular on U_N, separately for every output label,

       Pr(T≤n | X=x) ≤ min{1, exp(d) d^(-d) (n/N)^d}.

2. There is one universally exact, equality-only sampler, given a but neither N nor n, that for all integers 16 h s≤n≤N satisfies

       Pr_{U_N}(T≤n | X=x) ≥ c_a (n/N)^d

   for every x and a strictly positive constant c_a depending only on a. Thus the best achievable delivery probability is Θ_a((n/N)^d) throughout this window. The window can be empty for small N. This is a raw-query statement, not a GPU wall-clock guarantee.

## Upper bound

A finite terminal path returning x must contain ≥h copies of x. Otherwise multiply p_x by small positive u and renormalize. That path has probability of order u^j where j<h, whereas the target mass of x is O(u^a); since j≤h−1<a this contradicts universal exactness. For p a point mass the same argument introduces one new label, as allowed by the universal countable model.

Let W=sum p_i w_i and p'_i=p_i w_i/W. The exact likelihood ratio on each stopped transcript is W^(-T)prod_i w_i^(C_i), where C_i counts visits. By the witness and w_i≥1, it is at least W^(-T)w_x^h on transcripts returning x. Integrating conditional on x gives

    w_x^h E_p[W^(-T)|X=x] ≤ q'_a(x)/q_a(x)
                          = w_x^a / sum_i q_a(i)w_i^a.

On T≤n, W^(-T)≥W^(-n), proving item 1. For uniform p and 1≤n≤dN set w_x=dN/n and all other weights 1. Then W^n≤exp(n(w_x−1)/N)≤exp(d). For n>dN use the trivial upper bound 1; for n=0 use the witness.

### Which tilts matter for this bound?

Fix W>1 and fix w_x. Let b=sum_{i≠x}p_i(w_i−1). If b>0, write the residual vector as a mixture, with weights p_i(w_i−1)/b, of vectors putting the entire remaining excess on one i≠x. Convexity of t^a and summation give that the target normalizer of a mixed vector is at most the supremum of that of these extreme vectors. Bounded tilts are enough; each extreme tilt is finite individually. At fixed W and w_x, for both the deadline and Jensen mean certificate it suffices to optimize over at most x and one other tilted label. This does not restrict alternative proofs using the distribution of a richer stopped event.

## Lower bound, using the same algorithm for all N and n

Each attempt:
1. Observe until the first h-fold collision, at raw draw τ. Choose the fresh batch size m=τ, choose L=ceil(τ^(h/(h−1))) and c=1/L. The ceiling can be computed as an integer root comparison. All labels use the same positive c.
2. Run one weighted leave-h-out ticket attempt on a *fresh* IID batch of size m. See the construction below. If it rejects, restart with an independent pilot.

Conditional on any pilot, for every p the attempt subprobability of output i is J p_i^a for the same finite J>0. Hence averaging over the pilot and retrying preserves q_a exactly. Every pilot, batch and clock is finite a.s.; the proposal chance is positive on each attempt. In particular this algorithm does not take the runtime budget or an estimate from outside the sample-only model as an input.

### Weighted leave-out attempt (from the Pro construction)

Let (v)_j denote the falling factorial, γ=1/Γ(d), and W(C) be the total weight of two forms of ordered h-tuples:

    W(C)=c^(-d) sum_i (C_i)_h + (m−k) γ c^(1−d) sum_i (C_i)_k.

Type I requires all h positions' labels equal i; type II requires the first k positions equal i, with last position unrestricted. Select a tuple by weight, remove its h positions, and accept the selection with probability W(C)/D(V), where V is the residual and D(V)=max_{|H|=h}W(V+H). This maximum is computable by checking insertions all into one cell (including a new cell): each single-cell summand has nondecreasing increments, and putting all insertions into the cell with maximal total gain attains the maximum. A zero-weight batch rejects.

For a passed type-I tuple, draw the gamma expiry time with shape d and rate c, and accept its label if no occurrence of that label arrives before expiry in a fresh marked unit-rate Poisson process. Its acceptance is A(w)=(1+w)^(-d), w=p_i/c. For a passed type-II tuple, wait until the first mark i, at time t, then accept with probability (1−exp(−ct))(ct)^(d−1). The probability is at most one by 1−exp(−s)≤min(1,s). Integrating the exponential waiting time gives B(w)=wΓ(d)[w^(−d)−(1+w)^(−d)]. The algebraic identity

    c^(-d) p_i^h A(w) + γ c^(1−d) p_i^k B(w) = p_i^a

and the common residual factor J=(m)_h E[1/D(V)] establish the claimed subprobability. All draws between marks count as raw queries.

### A constant-probability good pilot on uniform inputs

Union bounding over h-tuples gives Pr(τ<s/2)≤2^(−h)/h!≤1/8. Also Eτ≤h s. For completeness, Poissonize the independent label streams, with per-label rate 1/N. For gamma(shape h, rate 1), let G(t)=−log Pr(Gamma>t). Its derivative G'(t)/t^(h−1) is decreasing because it is the reciprocal of (h−1)! times the truncated exponential polynomial. Therefore G(t)/t^h is decreasing. Superposition gives the tail for the first label hitting h, exp(−N G(t/N)); this is ≤exp(−G(t/s)), because t/N≤t/s and N(t/N)^h=(t/s)^h. The mean first arrival time is thus ≤h s, equal to the expected raw draw count since interarrival times are independent of the label marks of the Poisson process. Markov gives Pr(τ>4h s)≤1/4. Therefore the good event s/2≤τ≤4h s has probability ≥5/8. On it, m=τ≍_h s and c≍_h 1/N.

### The type-I branch has probability bounded below

On the good event the expected residual sum of (V_i)_j under U_N is (m−h)_j N^(1−j). For j=h this is O_h(1); the j=k term is multiplied by (m−k)γ c=O_a(m/N), so it too contributes O_a(1) on factoring out c^(−d). Inserting h observations adds at most C_h(1+max_i V_i^h) to either unweighted falling-factorial sum. Because max V_i^h≤C'_h[1+sum_i (V_i)_h], its expected contribution is bounded, even after multiplication by (m−k)γ c=O_a(1). Thus E D(V)≤C_a c^(−d). The probability that a type-I ticket passes (before the clock) is

    (m)_h c^(-d) N^(1−h) E[1/D(V)] ≥ c'_a>0,

using Jensen and (m)_h≥(m/h)^h for m≥h, m≥s/2.

### The type-I branch meets the deadline at the stated rate

If n≥16 h s then 2τ≤n/2 on the good event. For its independent gamma clock, restrict its expiry to t≤n/4. Since c≍_h 1/N and n≤N, integrating the gamma density on that interval yields probability at least c''_a(n/N)^d. Conditional on such t, the marked process has independent candidate and noncandidate subprocesses. The former has zero arrivals with probability at least exp(−1/4), and the latter has at most n/2 arrivals with probability at least 1/2 by Markov (for integer rounding, use the real threshold n/2; the count is integral). The result is thus an accepted output by n raw draws. All selection rules are invariant to relabeling; hence at U_N the event T≤n has equal joint mass with each label, giving the same conditional probability per label. Multiply the three lower bounds to conclude.

## Interpretation and audit boundary

- Following an exact sampler until completion and filtering by a wall-clock or query cutoff are different operations. On uniform inputs the equality-only construction's deadline event is label-symmetric, but universal conditional exactness at a fixed hard cap remains impossible for noninteger exponents on arbitrary p. No conflict.
- At a=2.75 the exponent is d=0.25. Beyond the collision scale and before N, relative delivery decays as the fourth root of the relative query budget; it is not enough to report only a mean or the label distribution of successful jobs.
- This reuses the known two-clock exactness tool. The new target is a matched deadline *rate* with one N- and n-oblivious sampler across the uniform regime. Literature priority has not been checked.

## Joint outputs: fixed M, arbitrary reuse does not improve the early-delivery exponent

Require an ordered output word of M independent target draws on every input. On U_N and for every fixed M, even allowing the sampler to reuse every source draw across coordinates, the sharp completion probability throughout 32h M s≤n≤N is Θ_(a,M)((n/N)^(M d)). Constants need not be uniform in M.

For a word y, let l be its number of distinct labels and m_1,…,m_l their multiplicities. Shrinking one label now shows that any accepted transcript returning y contains at least ceil(a m_i) copies of that label (the target word probability has small-mass order a m_i). Tilt all l labels by the same w≥1. Exactness and the stopped likelihood yield, on U_N,

    Pr(T≤n|y) ≤ w^(−δ(y)) exp(n l(w−1)/N),
    δ(y)=Σ_i[ceil(a m_i)−a m_i] = M d−Σ_i floor(d m_i).

The omitted target normalizer factor is ≤1 after inversion. Choosing w=max(1,δ(y)N/(n l)) proves an upper bound C_(a,M)(n/N)^δ, also valid at δ=0. Under the uniform target the probability of any fixed equality pattern with l distinct labels is (N)_l/N^M≤N^(−(M−l)); there are finitely many patterns. Since Σ_i floor(d m_i)≤M−l, and n≥1, the contribution of this pattern to the CDF is at most C_(a,M)(n/N)^(M d). For the lower bound run the single-output construction M times on independent fresh samples and use the event that each copy consumes at most floor(n/M) queries. This is one universal algorithm, needing neither N nor n, with exact independent outputs. The result concerns fixed M and eventual exactness in the same sense as the single-output theorem.

A refinement removes the unspecified combinatorial constant from the upper bound for general M. For 1≤n≤dN, take w=dN/n and let x=n/(dN)≤1. The contribution of a word equality pattern with l blocks is bounded by

    exp(Md) x^(Md) (d/n)^(M−l),

because its multiplicity correction Σ floor(d m_i)≤M−l. The sum of the last factor over all partitions of M positions is at most ∏_{j=0}^{M−1}(1+j d/n): on adding the next position, either begin a new block (weight one) or append to one of at most j earlier blocks (factor d/n). Thus for all M the universal upper bound is

    Pr(T≤n) ≤ min{1, (e n/(dN))^(Md) exp[d M(M−1)/(2n)]}.

The matching lower bound above remains a fixed-M result.
