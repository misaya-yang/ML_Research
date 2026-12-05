# Reviewer path: joint exact fractional powering, one-log optimality, unknown support

**Main theorem.** For fixed computable noninteger a=k+β>1 and arbitrary unknown IID p on a countable ambient alphabet with at least two legal label names, let λ=||p||_a, q_i=p_i^a/λ^a, R=Z_(a−1)/λ^a, W_M=E_{q^⊗M} max_j(1/p_(X_j)), and L=1+log((M+2)/λ). An exact ordered M-output algorithm using **only a and M** has

    c_a (M/λ+W_M) ≤ optimal E T ≤ C_a (M/λ+L W_M).

Review status: the [independent internal audit](FINAL_ONE_LOG_abe9529_INDEPENDENT_AUDIT.md) reconstructs the complete proof for source blob abe9529 and identifies the scope and conditioning clarifications incorporated here. This is not a formal or external review; it does not validate numerical implementation or speed. The algorithm returns exact product and is a.s. finite even for R=∞; there the mean lower is infinite. This is neither a wall-clock nor a hard-deadline assertion. Latest proof uses a constant-size pilot, not the optional two-bank scale scan.

**1. Algorithm, one cycle.** On disjoint fresh tapes: (i) find the first k-collision at raw index t; (ii) run Wald until one successful q_a output, recording only its number A of outer Wald attempts (not the internal retries of the integer candidate routine); (iii) keep that output and set b=1/(t A^(1/a)); (iv) run one fresh M-row hashed logistic packet at b and keep its accepted rows in prescribed index order. Repeat independent complete cycles, keep first M outputs. For M=1 simply return the Wald draw. Choose an integer J strictly exceeding 4a, a/min(1,a−1), and, only for a>2, (a−1)/min(1,a−2). Set K=(M+2)^J (t A)^J. The strict inequalities can be certified by interval refinement given fixed computable noninteger a. Since b^-1≤t A≤b^-a, this gives K≥max(M²,b^-2), K^-min(1,a−1)≤b^a, and when a>2 K^-min(1,a−2)≤b^(a−1). In particular log K=O_a(log(M+2)+log(1/b)). Unknown labels are lazily uniformly hashed; no support cap or inferred p enters K.

**2. Why the constant pilot works.** Let λ_k=Z_k^(1/k) and μ_k=E t. Union bound gives P(t≤n)≤binom(n,k)Z_k. At Poisson time 1/λ_k each mean x_i≤1, and Σ Pr(count_i≥k)≥e^-1 Σx_i^k/k!=e^-1/k!; independent counts and Markov on total marks give collision with constant probability within C_k/λ_k raw queries. Fresh deterministic blocks give exponential tail for λ_k t; thus μ_k≈_k1/λ_k, λ_k t falls in a fixed positive compact interval with constant high probability, and has uniform positive moments. For k=1 take t=1. A Wald attempt takes an exact q_k candidate (mean O_k(1/λ_k)), then applies the Mendo/Sibuya β power test to the Wald coin P(heads|candidate=i)=μ_k p_i/k (stop at τ_k, return count_i/k, use Wald's counting identity). Hence attempt acceptance s=(μ_k/k)^β Z_a/Z_k≈_a(λ/λ_k)^a. Conditional accepted label is q_a, and the usual Sibuya mean v^(β−1) gives expected raw per accepted sample kR+O_a(λ_k^(a−1)/Z_a)≤C_aR. In particular pilot bill is O_a(R), with every rejection counted. A~Geom(s), whose normalized sA has uniform positive moments and a fixed positive compact interval with constant high probability. The two pilots are independent. Therefore D=(λ/b)^a≈_a(λ_k t)^a(sA) has uniform positive moments, and b≈_aλ with constant probability. The retained Wald label is independent of t,A (accepted label conditional on each success flag is q_a), so using the count does not bias that output.

**3. Exact row and batching.** Bucket probability P_j receives a logistic bit with odds (P_j/b)^a, from shared rate-one marked raw tape plus independent local clocks. At each attempt, the first race bit chooses the candidate side, followed by k−1 confirmations of that side and its β-Sibuya gate. At race probability r, the true success masses are r^a and (1−r)^a. This convention uses exactly k+1 bits per all-zero output, as required by the lazy clock. The pinned audit also considers an equivalent-output fair-side construction; its conservative success lower and gate moment bounds apply to the first-bit construction without the factor 1/2. Thinning gives independent bucket streams, FIFO uses fresh increments, rows indexed in advance. Singleton j has probability U(P_j/b)^a, U=∏_l(1+(P_l/b)^a)^(-1). On a fresh shared tape draw one conditional candidate x from j and accept with (p_x/P_j)^(a−1) using integer matches and Sibuya; discard failed row, not repeat-in-bucket. Accepted mass U(p_x/b)^a on every fixed hash, even with aliases. All accepted labels are ordered IID q conditional on success flags and prior design. Keep all successes until count M; never choose fastest finishers.

**4. Packet cost, including arbitrary aliases.** Let u=1/t0 with t0 a 1/(2M)-upper-tail quantile of 1/p_X under q. Then u≤λ, t0≤C W_M, and M λ^-a Σ_{p_i<u}p_i^(a−1)≤C W_M by integrating survival of the max. These are proof thresholds only. Hash moment bound for any subprobability weights and v>1: E Σ_j P_j^v≤C_v(Σ_i p_i^v+K^-min(1,v−1)); expand by size bias, Jensen for exponent v−1≤1, otherwise the independent-positive moment bound. In phase I, accounting-only clipping weak-bucket rare-side Sibuya waits makes maximum cost O_a(M/b+log K/min(u,b)); removed mean ≤C M b^-a Σ_{P_j<min(u,b)}P_j^(a−1). Let U be the MGF of one accounted attempt and V its failure-flag sub-MGF, preserving the true flag under the accounting clip. The MGF of an entire accounted bit minus one is (U−1)/(1−V), not a product factoring the flag from duration. The pinned audit derives the resulting uniform per-bit bound. For a≤2 use subadditivity; for a>2 every constituent p_i<u and the subprobability hash moment of that weak set bounds the extra by C K^-min(1,a−2), paid by O(M/b). No runtime cutoff occurs.

In phase II keep all leading waits on bins P_j≥u and only strong (p_x≥u) fractional waits in accounted work. Removed weak fractional work is at most M b^-a Σ_{p_x<u} p_x^(a−1) because singleton odds, candidate draw, integer matches, and local wait cancel bucket mass: π_j·r_x·r_x^(k−1)·r_x^(β−1)/P_j≤b^-a p_x^(a−1), r_x=p_x/P_j. Leading weak-bin waits are bounded by the same hash-tail argument as phase I. At θ≈_a u, kept strong queue log-MGF is ≤C θ M b^-a(P_j^(a−1)+Σ_{x∈j, p_x≥u}p_x^(a−1)). Taking max costs log K/u plus the max loading coefficient. **No log in throughput:** weights ≤w, total H, K≥s0²: set B=w+H/s0, θ0=(log K)/2. For each bucket E exp(θ0 load/B)≤exp((√K−1)H/(KB))≤e. Union gives E max(load)^v≤C_v B^v for any fixed v>0. Apply to p weights with s0=1/b, then p^(a−1) weights with s0=M, yielding E max P_j^(a−1)≤C_a(λ^(a−1)+b^(a−1)) and E max Σ_{x∈j}p_x^(a−1)≤C_a(λ^(a−1)+Z_(a−1)/M). Therefore expected billed raw per packet conditional on the full design (b,K) is

    O_a((M+log K)/b + log K W_M + D W_M + D M/λ).

Rate-one optional stopping converts the actual stopping time to billed marks. In the filtration enlarged by raw-independent private randomness, the source counting process minus elapsed time is a martingale. Apply it after truncation at a deterministic time, then use monotone convergence. Raw marks through the actual stop count, including marks irrelevant to active buckets, and accounting-only clipping is not an algorithmic deadline. Since log K=O_a(L+log^+D), averaging b costs O_a(M/λ+L W_M), even on bad scales. On good b≈λ, hash moment bound gives constant probability total bucket odds O_a(1); then singleton-corrected success rate U(λ/b)^a is Ω_a(1). Each cycle contributes ≥c_a M successes with constant probability by binomial/Paley–Zygmund. Hence O_a(1) expected cycles; reaching a cycle depends only on previous cycles, so multiply full unconditional bill by expected cycles. No two-bank replay, no high-confidence scale step, no fallback. Pilot outputs guaranteed one per cycle also give at most M cycles a.s.

**5. Lower and priority boundary.** Boost one label of q-mass ≤1/2 to 3/4 by changing raw weight O_a(λ): stopped KL gives Ω_a(M/λ). For word multiplicities, witness #observed i≥ceil(a m_i), tilt only i; conditional mean ≥max_i(ceil(a m_i)−a m_i+aM q_i)/p_i over output labels. A high-reciprocal set with an atom q_i>1/(2M) sees it with constant probability; otherwise exactly-one occurrences in the set have probability Ω(min(1,Mq(set))) by second moment, each contributes the positive h−a. Integrate to get Ω_a(W_M).

[Dice Enterprise Theorem 3.1](https://arxiv.org/html/1912.09229v2#S3.SS1) assumes rational target coordinates. On binary input, rational escort g_a(x) implies rational odds g/(1−g); substitute x=t/(1+t) to obtain rational t^a, impossible since a nonzero rational function has integer valuation at zero. Even if M a is integer, rationality of all product coordinates would make the one-coordinate marginal rational by summation. This excludes a direct invocation, not all factory-based approaches. [Huber's Poisson logistic coin](https://arxiv.org/pdf/1507.00843#page=7), [Mendo's power factory](https://arxiv.org/abs/1612.08923), and the [Nacu–Peres analytic interior result](https://arxiv.org/abs/math/0309222) are prior building blocks, not novelty. Independent composition of exact per-output factories is separately Ω_a(MN) on U_N by the singleton witness, so cannot imply this shared spectral bound. This is not a blanket impossibility for new shared designs.

**Integer engine if needed.** Pilot m=t=first k-collision, then fresh size-m batch. Choose uniformly an ordered equal-label k-tuple, remove it and pass with W(C)/max_{|H|=k}W(V+H) for W(C)=Σ(C_i)_k, residual V. Success mass proportional to p_i^k for any m. On m≈1/λ_k the denominator mean is O_k(1): E W(V)≤m^k Z_k and insertion adds O_k(1+max V_i^k)≤C_k(1+W(V)); Jensen and (m)_k Z_k≈1 give constant pass rate. Iterate fresh tries, cost O_k(1/λ_k). For k=1 take one raw label. This is an ingredient, not part of the novelty claim.

A simple optional finite-M guard, [checked separately](RESTART_SAFE_ONE_LOG_SPECTRAL.md), adds the independent-restart envelope: this unknown-source, fixed-order policy has expected cost at most a constant times min{M R, M/lambda + L W_M}. It chooses only from pilot attempt indices, then fills remaining outputs with fresh exact Wald samples if the integer cutoff says not to share. The sharing theory above does not rely on this guard. See [the hostile calibration audit](HOSTILE_CALIBRATION_AUDIT.md) for why blindly reusing a bad scale indefinitely can instead yield infinite mean.

## Sharp worst-case polynomial demand on diffuse inputs

Fix α noninteger, γ>0, and request M proportional to N^γ (rounded).
For even N, among factor-two diffuse distributions on N labels, with the **sampler
required to be exact for all input laws** and given no side information,
the worst-case expected cost is

    Θ_(α,γ)(N log(M+1) + M N^(1−1/α)).

Indeed λ is uniformly of order N^(1/α−1), W_M of order N, and
the theorem's L of order log N, proving the upper. For 0<γ≤1/α,
the fixed-spectrum lower (KNOWN_REALIZED_SPECTRUM_LOG_LOWER.md)
forces Ω(N log M) on factor-two diffuse inputs, even with named equal-total
pairs and one exactly known unlabeled multiset. Set d=N/2 in its proof:
the estimates use only M≈d^γ, not the direction of rounding. For γ>1/α the pointwise throughput lower Ω(M/λ)
dominates, but this step relies on exactness against unrestricted
alternative laws, not solely within one known spectrum or a flatness
promise. This does not assert matching on every diffuse instance or for
subpolynomial M. The low-demand logarithm **cannot be deleted uniformly**
from the all-p theorem; it is not just a symptom of the hash packet.

## The log is also an actual bottleneck of the literal packet at a uniform law

On U_N take M=floor(N^(1/(2a))), so M/lambda=o(N), W_M=N, and log K is
order log N on a typical pilot b≈lambda. The chosen sufficiently large
polynomial width gives a constant probability (in fact tending to one
on those scales) of no aliases. Then total bucket odds are Θ_a(1),
and each independent row nominates any given bin with probability Θ_a(1/N).
With constant probability, order M different bins get a phase-II ticket:
the nominated count is binomial with constant mean fraction, while
expected duplicate pairs are O(M²/N)=o(1). The full-packet phase needs
at least one fresh arrival from each of those bins. By Poisson thinning,
first waits on those bins are independent Exp(1/N); their maximum has
mean N H_{Θ(M)} = Ω(N log M). Charging at the actual completion stopping
time gives the same lower in paid raw draws. This applies to completing
the whole described packet and shows a tighter analysis alone cannot
remove its tail logarithm in this regime. It does not rule out a different
architecture attaining the universal lower without a logarithm.
