# Information in the accept/reject stage determines the cost of exact probability powering

## Model and claims

We observe only IID labels of an unknown probability law p on a countably infinite alphabet; the support is not supplied. A universal sampler almost surely stops under every p and outputs the escort law q_a(x)=p_x^a/Z_a, where Z_s=sum_x p_x^s. Cost is the total number of draws, including every rejected attempt and pilot. Fix computable a=k+b>1, integer k≥1, 0<b<1. The implementation takes rational exponents. Constants below may depend on a. Put R=Z_(a−1)/Z_a and λ=Z_k^(1/k).

Compare two *stationary regenerative* classes. Every round calls a universal exact q_k sampler, retaining only x, and independently starts a fresh gate that accepts x or rejects and restarts. The gate gets no proposal transcript or side information on p. In the **match-only** class the gate sees only fresh bits 1[Y=x], possibly with x and internal randomness. In the **full-label** class the gate sees the actual fresh labels Y. An independently drawn calibration pilot inside a round is permitted here and charged. Neither class assumes the labels or their masses known. No assertion is made about algorithms given a mass bound, a restricted promise family, free pilots, proposal transcripts, or biased/correlated q_k proposals.

**Theorem.** The optimal universal full-label cost, even restricted to the full-label class above, is Θ_a(R). The exact match-only infimum on p is
$$
  C_\mathrm{match}^*(p) =
  R + (Z_k/Z_a)\inf_{A:\,A\text{ universal exact }q_k}\mathbf E_p[T_A]
  = R+\Theta_k(\lambda^{k-1}/Z_a).
$$
For fixed k≥2, their ratio is Θ_a(1+Γ), Γ=λ^(k−1)/Z_(a−1), and Γ≤λ^(−b). This bound is sharp on a non-uniform two-rare-label family with target odds 2^a:1. In particular the blanket claim “all independent two-stage factorizations are suboptimal” is false.

## 1. Universal lower bound

For any x with 0<p_x<1 fix the conditional law on labels other than x, and vary p_x=u. An output x on a finite transcript with j occurrences of x occurs with probability proportional to u^j(1−u)^(length−j), after integrating the sampler's randomization. Each finite transcript with positive coefficient would contribute to q_a(x)=O(u^a) as u→0. Hence it must have j≥h=ceil(a). This argument applies to each transcript because labels are countable. At a point mass on x the same property follows by adding one other label and applying the same argument to all-x transcripts. If p_x=0 the sampler cannot output x by exactness.

For t>1 multiply p_x by t and renormalize with D=1+(t−1)p_x. The stopped likelihood ratio on finite transcripts is t^j D^(−T). The exact output probability ratio is t^a/[1+(t^a−1)q_a(x)]. Condition on output x at p, apply Jensen to D^(−T), then take t↓1:
$$
 \mathbf E_p[T\mid X=x]\ \ge\ (h-a+a q_a(x))/p_x.
$$
If the conditional mean is infinite the inequality is automatic. Summing against q_a yields E[T]≥(h−a)R. If R diverges this is an infinite mean lower bound, not failure to stop almost surely.

## 2. Match-only optimum

Write f_x(u) for the acceptance probability of a gate fed Bernoulli(u). At p, exactness of iid restarts says f_x(p_x)/p_x^b is the same for every positive-mass label. Choose any two labels with arbitrary u,v>0 and u+v<1, and use the remaining mass on a third. Connecting any two masses (or two masses for one label) by a common sufficiently small third mass shows f_x(u)=c u^b throughout (0,1), with a single c, 0<c≤1. The u=1 endpoint follows by continuity of the probability of each finite all-head transcript and almost-sure halting at u=1: Fatou for acceptance and rejection forces continuity. (Only an upper bound of 1 at point masses would suffice for the asymptotic separation.)

An accepting finite transcript must see a match, as an all-failure accepting transcript would give nonzero liminf when u↓0. Thus by the stopped sum identity E[T_gate]≥Pr(accept)/u = c u^(b−1). The denominator is E[accept]=c Z_a/Z_k. The renewal identity for cost (attempt cost / attempt success) holds without independence *within* an attempt between cost and decision. Hence cost ≥ C_k Z_k/(c Z_a)+R. Set c=1 and use the Mendo gate: on its j-th bit, stop with success on a match, otherwise stop with failure with probability b/j. Its survival after j bits is (1−u)^j(1−b)_j/j!, so its mean number of bits is u^(b−1); it succeeds at the first match, with probability u^b. This attains the gate lower bound for every x. Optimizing the integer proposal yields the displayed identity.

Integer scale: a universal q_k sampler must see output x at least k times by the finite-transcript argument (if k=1 cost one). The chance by n of any k-fold collision is ≤binom(n,k) Z_k, so E[T_k]≥c_k/λ. The integer upper bound C_k≤C_k'/λ is Collision-map CFTP, Theorem 1 of the cited paper. Its scale also follows using a self-contained block sampler: k independent blocks of n draws (n fixed by an independent pilot, below), weight equal-label position tuples equally, remove the chosen k positions, and accept with W/D where W counts equal-label tuples and D is maximum W over matched replacements. Then mass of output x before restarting equals n^k E[1/D] p_x^k. Writing U_x for total residual count, D≤residual W+C_k(1+max_x U_x^k); E[D]≤C_k(1+(nλ)^k), since max U^k≤C_k[1+sum_x(U_x)_k]. This gives conditional query cost ≤C_k/λ times r+r^(1−k), r=nλ. Pilot moment bounds below complete the integer upper bound.

## 3. A full-label gate that repairs the factorization

In each attempt, generate x with any scale-optimal universal q_k proposal. Independently draw an IID pilot up to the first k-fold collision; let its length n (any fixed integer multiple works). Then draw n fresh labels Y. Let c_-i be their count table after deleting position i; define D_i=2+max_y c_-i(y), with max(empty)=0. Run a Bernoulli coin with known gate probability
$$
 H_x(Y)=\sum_{i=1}^n \frac{1/n+\mathbf 1[Y_i=x]}{D_i}.
$$
This is valid: if M=max c, then D_i≥1+M and sum of numerators=1+c_x≤1+M. For each fixed i, D_i is independent of Y_i, hence E[H_x|n]=b_n(p)(1+n p_x), with b_n=E[1/(2+max counts over n−1 labels)]. Removing an occurrence *before* taking expectation is essential; simply using the full histogram maximum in the denominator does not give this identity.

If the coin passes, simulate two independent Mendo gates of powers b and 1−b, on complementary coins of mean q=n p_x/(1+n p_x) and 1−q. An equal-probability race between a fresh p_x coin (one source draw) and 1/n (known) returns q, using on average n/(1+n p_x) source draws. Given n, the whole gate thus accepts with probability b_n(p)n^b p_x^b; the proposal x is independent of n. Intentionally learn *only a common probability multiplier*, not p_x or a normalizer by a plug-in estimator. Conditional on any n, accepted mass is proportional to p_x^a. On rejection restart. Since acceptance probability is strictly positive and attempts independent, the algorithm is a.s. exact. This construction uses x, fresh labels, and no other information from proposal stage. It implements the wider class ruled out by the original hypothesis.

**Pilot moments.** For Λ=nλ (integer multiplier absorbed in constants), P(Λ≤u)≤C_k u^k by union bound. For L≥2k/λ the tuple count of collisions in L draws has mean binom(L,k)Z_k bounded below by a k-dependent constant, taking L=ceil(2k/λ). Its second moment has disjoint term O_k(L^(2k)Z_k²) and overlapping j=1..k terms O_k(L^(2k−j)Z_(2k−j)). They are bounded because Z_s≤λ^s for s≥k. Paley–Zygmund in independent blocks gives P(Λ≥u)≤C_k exp(−c_k u) at large u. Consequently E[Λ^r] is O_(k,r)(1) for every real r>−k, and Λ is in a fixed compact interval bounded away from zero with probability bounded below. Also E[max counts after n−1]≤C_k(1+nλ) by the falling-factorial bound and Jensen. So b_n≥c_k/(1+nλ).

**Cost when pilot is redrawn per attempt.** Conditional on n the total acceptance mass is b_n n^b Z_a/Z_k, so averaged over n it is ≥c_a λ^(−b)Z_a/Z_k. The expected query cost before Mendo gates is O_k(λ^−1). Conditional on n and x, the expected source calls for the first Mendo stage (including failures of H) are b_n n (1+1/(np_x))^(1−b); for the second, H and first success included, exactly b_n n (np_x)^b. Average x∼q_k, then n using E[n^r]≤C_(k,r)λ^−r for r=b,1+b, and b_n≤1. The per-attempt cost is
$$
 O_a(\lambda^{-1}+\lambda^{-b}Z_{a-1}/Z_k+\lambda^{-(1+b)}Z_a/Z_k).
$$
Divide by the acceptance lower bound to obtain O_a(λ^(b−1) Z_k/Z_a+R+λ^−1)=O_a(R), since Z_(a−1)≥λ^(a−1) and R≥1/p_max≥1/λ. The lower bound in §1 matches. For k=1 (1<a<2), a direct p proposal and Mendo gate already cost (1+Z_b)/Z_a≤2R because Z_b≥1. Neither scale selection nor exact sampling needs p_max.

**If n is fixed by a fresh pilot once per output:** for that alternative implementation, the conditional expected cost of the q_k proposal, batch and repeated attempts divided by R is ≤C_a(1+r)^2 r^(−b), r=nλ, by b_n bound; the two factory costs after dividing by acceptance are [sum p_x^(a−1)(1+n p_x)^(1−b)]/Z_a and n. Integrating the pilot moments gives the same upper bound. Exact per n, but this variant shares the pilot across attempts, so use the redraw version for the strictly regenerative class.

## 4. Sharp nonuniform separation and branches

Take p=(2/m,1/m, and remaining 1−3/m uniformly over ceil(m^d) labels) with d>(a−1)/(a−2). For s∈{a−1,k,a}, the diffuse contribution is asymptotically negligible, Z_s~(2^s+1)m^−s. Hence λ=Θ(m^−1), R=Θ(m), and Γ=Θ(m^b). Norm monotonicity gives Γ≤λ^−b on every p, so the exponent is sharp in collision scale. The powered heads retain limiting odds 2^a:1; label discovery is not a point-mass task. Ω(m) also follows directly: the sampler must observe a head to output it, and by the stopped sum identity Pr(observe a head before stopping)≤3 E[T]/m, while target head mass tends to 1. On uniform N, Γ=N^(b−1/k); that is a different scaling family. Any claim about unknown p requires the universal class, not an oracle told that a specific family or exact distribution applies.

**Exact router.** Inspect ≤12 fresh draws, route to standard match-only CFTP on the first third occurrence, otherwise to the calibrated algorithm. Restart all source streams after routing; conditional on pilot outcomes either selected branch is eventual-exact. The fallback probability w≤binom(12,3) Z_3≤binom(12,3) p_max². Since C_match/R≤1+C_k λ^−b≤1+C_k p_max^−b, the extra fallback cost divided by R is bounded uniformly, and tends to zero as p_max→0. Thus the router is O_a(R) on every law, within an a-dependent constant of the best match-only OR any universal full-label decomposition, including concentration and Zipf, and Θ(m) on the rare-label family. This is asymptotic constant-competitiveness, not a guarantee of a small constant or of empirically beating every baseline. Racing for first completed label instead is not an exact substitute.

**Fixed deadlines.** On the binary subdomain, all output masses by deterministic query cap B are polynomials of degree at most B in p, obtained by padding to B and integrating internal randomness. If a nonzero capped procedure were conditionally exact on all p, its two nonzero output polynomials would have ratio (p/(1−p))^a. At p→0 the ratio of polynomials has integer order, contradiction. Consequently GPU completion curves are measurements of eventual-exact algorithms under truncation, not guarantees that retained outputs alone have exact law.

## Priority boundary and references

The gate uses the Mendo factory, the integer core uses CFTP; neither is claimed new. The new claims are the information-class boundary, exact optimal full-label factorization, and matching global noninteger query rate. A fixed-family promise or likelihood-oracle method is a different comparison. Bibliography search is preliminary; no claim of exhaustive priority clearance or Lean formal verification.

- [Exact Probability Powering from Samples Alone at the Collision Scale, OpenReview](https://openreview.net/forum?id=KegWkHURAG), authors' revised discussion of the fractional extension, also [available in the author-response mirror](https://acceptodds.com/papers/iclr2027-31517).
- [Continuous Autoregressive Language Models, §5](https://arxiv.org/html/2510.27688v1#S5), exact fresh rejection then one-coin thinning.
- [Mendo, An asymptotically optimal Bernoulli factory](https://arxiv.org/abs/1612.08923).
- [Morina et al., From the Bernoulli Factory to a Dice Enterprise](https://arxiv.org/abs/1912.09229).

**Regenerative attempt mixture.** With fixed probability θ use one calibrated attempt (one q_k proposal and its calibrated gate), otherwise one direct early-rejection attempt (k labels matched, then Mendo). After rejection restart the mixture. Both attempts have an unconditional accepted law proportional to p_x^a, so the mixture is exact. Let (N_i,A_i) be each attempt's expected draws and probability of acceptance. For k≥2, N_direct≤k+Z_(a−1)≤k+1; N_cal≥1. Thus
$$
  \frac{\theta N_\mathrm{cal}+(1-\theta)N_\mathrm{direct}}
       {\theta A_\mathrm{cal}+(1-\theta)A_\mathrm{direct}}
       \le [1+(k+1)(1-\theta)/\theta]\,C_\mathrm{cal}.
$$
It is Θ_a(R) (θ fixed), and hence uniformly constant-competitive with every universal exact algorithm. On the rare-head family N_cal=Ω(m) and A_cal=Θ(1), so its ratio to the unmixed calibrated cost tends to 1. Choosing θ=1/16 recovers some concentrated cases empirically while preserving the rate. It is not a claimed near-1 all-law oracle inequality.
