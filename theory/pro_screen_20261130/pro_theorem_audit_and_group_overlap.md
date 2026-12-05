# Pro proof audit and a general support-overlap corollary

Source: [Pro general heterogeneous theorem](exact_monomial_instance_optimality_full.md) and [previous single-source and common-input theorem](exact_powering_complete_theorem.md). Scope: sample-only, countable labels, one output, universal exactness on Z>0, total oracle calls.

## Independent audit and paper decision

The main win is a lower bound, not a new claim for the already present leave-out sampler. Across all heterogeneous inputs for every fixed positive integer alpha, the *same deletion envelope* that controls the sampler's upper bound also imposes a lower bound on **all** universally exact adaptive samplers. This gives a pointwise characterization, with constants allowed to depend on total degree d. The older single-source result is also strictly stronger than our uniform-family order result: uniform constants across k and every countable distribution, with different regimes when one powered label dominates. Preserve the earlier leading-constant work as a distinct question (the k/log N → infinity limit, not merely absolute-factor tightness).

I checked the main general proof independently:
1. For a fixed matching position tuple, deletion separates the remaining data from the chosen label. Each tuple contributes z_x E(1/D); successful batches therefore return the same law, including after arbitrary past fresh-batch failures. All queries are charged.
2. For thinning from n to t, fix the maximizing label before thinning, and use every true subindex's hypergeometric retention coefficient. Since at least one factor is missing from each proper subindex, the ratio of maxima normalized by A contracts at least as t/n. This legitimately makes the first passing threshold persistent.
3. In the lower bound, one cannot replace a rare-event expectation by a typical maximum without proof. The offset d² plus delete-one variance bound is what makes that step valid. For tied maxima, choose just one maximizer: deleting other labels changes neither that witness nor the maximum. For the conditional mean vector used in the density plant, apply Jensen to **log** of each positive factor, not to the product.
4. Tilt each source from the same selected event, using the joint mgf and independent tapes. For the proof of diagonal mixture control, if P_j^x=(1-delta_jx)p_j+delta_jx e_x, then E_0 L_x L_y over t samples of each source is the product of (1-delta_jx delta_jy)^t for x≠y. If p_j(x)=0, intermediate delta_jx=0; only the subsequent weak pollution puts mass outside baseline support. Its TV charge must be kept. The separate test of chosen-label *early correctness* plus the transfer of the common late-stop event prevents an illicit adaptive-stopping swap.
5. The degree-dependent comparison constant stated in the report is not a universal competitive ratio. The three-label linear-vs-d log d example separates this specific proportional sampler from globally exact recursive agreement. It does not prove a universal optimizer over all algorithms must have any growing competitive ratio. The degree-uniform constants for common uniform sources are a separate result. The general proof already implies the specialized scalar constants can be omitted from the paper without losing the order-level theorem.

Recommendation: lead with "the cost of sampling the exact product is governed by alternatives on labels that have zero target mass"; then give the full fixed-degree theorem, below's equal-Z/equal-output separation, and the clean single-source all-k phase theorem. Do not center a logarithm saved on one family or label this a new leave-out algorithm. Explicitly credit the original article and related ensemble-rejection and dice-factory methods after full primary-paper novelty comparison. This is a paper-direction recommendation, not an Oral/acceptance promise.

## New result: grouped uniform support overlap for arbitrary fixed alpha

Take m≥2, d=sum_j alpha_j and partition the sources into at least two nonempty groups. Every source is uniform over N labels. Each support consists of the same common core C of size s≥1 and a private petal of size N−s shared with all sources *in its group only*; petals are pairwise disjoint and disjoint from C. Let
    a = max over groups G of sum_{j in G} alpha_j   (1 ≤ a < d),
    L = log(eN),
    H = max{1, L / log(e+s L)}.
Then, uniformly in 1≤s≤N (constants depending on d only),
    OPT_alpha = Theta_d( N s^(-1/d) H^(a/d) ).
The sampler is universally exact; the group/core structure is only an evaluated subfamily and is not advice given to the algorithm. There is no common-support assumption in the theorem against which OPT is compared.

Thus for any fixed s (choose s=3 to avoid a deterministic or binary target), with the same target distribution, normalizer Z=s/N^d, identical marginals up to relabeling and same degree, changing only overlap outside the true intersection changes the optimal order. For three degree-one sources, three disjoint petals give
    Theta( N (log N/loglog N)^(1/3) ),
whereas a petal shared by two sources gives
    Theta( N (log N/loglog N)^(2/3) ).
The ratio diverges even though both exact targets and Z agree. For two groups each containing one of the (2,1) sources, it recovers Pro's full two-source phase diagram.

### Proof

Use the fixed-degree threshold theorem with B(n)=E max_x g_alpha(C_:x), A(n)=product_j choose(alpha_j n,alpha_j), Z=s/N^d. Pro's ratio thinning means that it suffices to prove B(n_*) and A(n_*)Z are comparable up to degree-only factors at n_* = ceil(N s^(-1/d) H^(a/d)). Then enlarge n_* or shrink it by degree-only factors to bracket the threshold: for n≥n_* the ratio B/(AZ) drops by at least n_*/n, and for n≤n_* it is at least its value at n_* times n_*/n. Handle small integer n by the bound tau≥1. Since N s^(-1/d)≥1, rounding is harmless. A(n_*)Z = Theta_d(s lambda^d)=Theta_d(H^a), where lambda=n_*/N.

Work with N large; finite smaller N can be absorbed in degree-dependent constants. An individual count at a supported label is binomial of mean alpha_j lambda. A pooled total in any subset of sources is binomial with mean ≤d lambda because all those draws have success probability 1/N on a label in their shared support. For a subset of S labels and a maximum M of such totals, for any integer u≥1,
    P(M≥u) ≤ min{1, S (e d lambda/u)^u}.
Ignore nonexistent petals.

**Upper for petals.** On a petal shared by G, the coordinates outside G are exactly zero and at least one such source exists. Hence
    g_alpha(C_:x)=product_{j in G} choose(C_jx+alpha_j,alpha_j)
                 ≤ O_d((1+M_G)^a),
where M_G is the largest pooled petal count. At n_*,
    lambda = Theta(H^(a/d) s^(-1/d)),
    log(e+H/lambda) = Theta_d(log(e+sL)).
For the latter comparison, the upper bound follows from H≤L. For s≥sqrt L use log s≥(log L)/2, so s^(1/d) provides the lower bound. For s<sqrt L, H=Theta(L/log(e+L)), and H^(1−a/d) provides it. Thus a sufficiently large u_0=ceil(C_d H) has u_0 log(u_0/(e d lambda)) ≥ 2 log(eN) and u_0/(e d lambda)≥2. The displayed tail decays at least geometrically beyond u_0. Consequently E(1+M_G)^a=O_d(H^a).

**Upper for core.** Each true-subindex monomial of the insertion formula has total degree at most d−1, so the core envelope is at most O_d((1+M_C)^(d−1)). If s≥L^(2a), then lambda ≤2s^(-1/(2d)) since H≤L. With S=s in the displayed tail, moments of any fixed order are bounded independent of N,s (e.g. use u≥4d and enlarge the start of the geometric tail by a d-only factor). If s<L^(2a), log(e+s)=O_d(log(e+L)), and the same tail gives
    ||1+M_C||_(d−1) = O_d(1+lambda+log(e+s)).
Here lambda≤2 H^(a/d), while H≥c_d L/log(e+L). Both displayed contributions to the (d−1)th power are O_d(H^a). There are at most d petals, so altogether B(n_*)=O_d(H^a).

**Matching lower.** If H is bounded by a fixed sufficiently large d-only constant, g_alpha≥1 already supplies Omega_d(H^a). Otherwise s<N/2, so select a largest-exponent petal with at least N/2 labels. Set u=floor(c_d H), at least one. For each j in its group, Poissonize the tape at mean alpha_j n_*/2, independently. Counts on the petal are now independent across labels and sources, of means mu_j=alpha_j lambda/2. For any mean mu, use monotonicity in mu and the exact Poisson mass at u for mean min(mu,u):
    P(Pois(mu)≥u) ≥ [min(mu/u,1)/e]^u.
The negative log of the probability all group-source counts reach u on a fixed label is ≤O_d(u log(e+u/lambda))≤O_d(c_d H log(e+sL)). When H is unbounded this equals O_d(c_d L). Choosing c_d small gives probability ≥N^(-1/2) for large N. The chance at least one petal meets the condition tends to one by independence. Couple the Poisson tapes to ordinary deterministic prefixes; each Poisson total exceeds its original tape length with probability exp(−Omega_d(n_*)), so the same event has probability ≥1/2 in the actual full batches for large N, without using Poissonization in the algorithm. At that label g_alpha≥c'_d u^a, completing B(n_*)=Omega_d(H^a) and the theorem.

## Remaining priorities

This support-overlap separation is a derived corollary, not an assumption of the hard general theorem. An open next theoretical target is degree-uniform competitiveness on heterogeneous inputs, but it is not necessary to finish the fixed-degree paper. If chasing sharper leading constants separately, the earlier high-degree uniform lower and upper coefficients are 2 and 3/2+sqrt(2), not equal. The abbreviated Pro answer supplies no replacement theorem with identical leading constants. No simulation, new experiment, commit or push performed here.

**Strengthening:** [Approximation-robust proof](https://github.com/misaya-yang/ML_Research/blob/2cf0b00/experiments/pro_screen/theory_review_20261130/monomial_approximation_robustness.md)
extends the fixed-degree lower bound and the grouped separation to
algorithms allowed any fixed universal TV error strictly below 1/2.
It also gives a constant-confidence lower bound on every input.
