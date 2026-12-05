# Ω(N log M) for fractional joint generation with the exact realized unlabeled spectrum

**Theorem.** Fix a>1 noninteger, fixed δ∈[0,1/2), and a fixed family exponent γ∈(0,1/a]. As M→∞ take d=ceil(M^(1/γ)), N=2d. There exists a deterministic, strictly positive, factor-2 spectrum `S` on the known labelled alphabet {1,...,d}×{0,1}. For any algorithm given the complete realized unlabeled multiset `S` (and even told that each named pair has total mass 1/d), if it returns a word within joint TV δ of q_a(p)^⊗M for each labeling of that spectrum respecting the pair constraint, then on some such labeling it uses Ω_(a,δ,γ)(N log M) expected raw IID source draws. The matched worst-case upper is O_(a,γ)(N log M) for 0<γ≤1/a from the universal exact joint algorithm. This is not a claim about p exactly uniform or an observer told which masses belong to each named pair.

## 1. Concrete coupled priors with identically realized spectra

Let L be the largest odd integer ≤(.05)log M. Draw independent even-parity binomial variables J_i~Bin(L,.5)|even and put x_i=1+J_i/L. In H+ use raw probabilities proportional to (x_i,3−x_i) for named pair i, and in H− use (3−x_i,x_i), both divided by 3d exactly. The two priors have identical *realized* unlabeled spectra under this coupling, not merely equality of marginal laws. The type inventory H, the histogram of even J_i, determines the spectrum S exactly, so reveal the stronger H. Note that revealing the full ordered vector (J_i) instead would be different and is not allowed in this theorem.

Let μ_± be E[(1+J/L)^a] under even/odd binomial parity. Their difference is 2^(1−L) times the signed Lth forward difference of x^a on the grid step 1/L. By the iterated derivative integral and constant-sign Lth derivative on [1,2],
    Δ=|μ_+−μ_−| ≥ c_a(4e)^(-L) L^(−a−1/2).
Indeed p(x)^a's Lth derivative has magnitude ≥|(a)_L|·2^(a−L), and |(a)_L|=Γ(L−a)/|Γ(−a)|≈_a L! L^(−a−1). Thus M Δ²→∞ and d Δ²→∞. Reflection J↦L−J swaps parity and x↦3−x. With H-probability 1−o(1), its realized empirical side-moment contrast, oriented by sign(μ_+−μ_−), is at least Δ/2 by Hoeffding. For any such H, true target side-zero mass Q_± is the same across all assignments of types consistent with H, and satisfies Q_- = 1−Q_+ with |Q_+−1/2|≥c_a Δ. Therefore the M true target output sides have total variation 1−o(1) between H+ and H−, *conditionally on each such H*, by testing their empirical fraction at 1/2 and Hoeffding. Ordered label words can only be more separated.

## 2. Anonymous type inventory leakage for independent finite channels

General lemma. Let `R_i` be IID finite categorical types with fixed law `w`. Given these, draw independent (possibly nonidentical) observations Y_i via channel K_i(y|R_i). Set m_i(y)=Σ_r w_r K_i(y|r) and histogram H=hist(R). Suppose
    χ_i² = Σ_{r,y} w_r K_i(y|r)^2/m_i(y)−1 ≤ u<1.
Then total variation between the joint law of (H,Y) and independent (law H)⊗(∏_i m_i) is at most .5√(u/(1−u)). There is no factor d in this bound.

*Proof.* Replace H by a uniformly randomly scrambled ordered vector R' (H can be recovered from it, and R' adds no information given H). The null law is w^⊗d×∏_i m_i. Relative to that null, the likelihood ratio is
    Z(R',Y)=E_{π uniform S_d} ∏_i L_i(R'_{π(i)},Y_i),    L_i(r,y)=K_i(y|r)/m_i(y),
discarding zero-marginal y. Under the null, expand Z² over independent π,σ and integrate Y_i. Define A_i as the operator on L²(w) with kernel A_i(r,s)=E_{m_i} L_i(r,Y_i)L_i(s,Y_i) (the operator includes the w-weight on s). Integrating R' factors along the cycles of τ=π^{-1}σ, uniform:
    E_null Z² = E_τ ∏_{cycles C} Tr(∏_{i∈C} A_i),
the order in each product is the cyclic order (reversing convention has no effect on the bound). To see this directly after taking π=identity by exchangeability, the integrand is ∏_i A_i(R'_i,R'_{τ(i)}); summation over independent weighted type draws around each cycle is the operator trace.

A_i is symmetric PSD, sends the constant 1 to itself, and has Tr(A_i)=1+χ_i². Write Π for orthogonal projection onto constants and B_i=A_i−Π. Then B_i is centered PSD and Π B_i=B_i Π=0. For a cycle of length ℓ, trace equals 1+Tr(∏ B_i), and
    |Tr(∏ B_i)|≤||B_(first)||_trace ∏_{others}||B_i||_op≤u^ℓ.
Each cycle term with A_i is nonnegative (entrywise nonnegative kernels). Hence E_null Z²≤E_τ∏_C(1+u^|C|). The expected product is exactly Σ_{k=0}^d u^k: expand a subset of cycles as a union of indices S of size k, then use P(τ preserves fixed S)=1/binom(d,k). Consequently χ²≤u/(1−u), giving TV by Cauchy–Schwarz. Mapping R' back to H cannot increase TV. ∎

## 3. Bound the channel leakage for the raw prefix

For any n paid draws, the full ordered pair-ID string is IID uniform over d, independently of all types and under either hypothesis. Conditional on this string, each pair i yields an independent side-bit channel of t_i observed positions (occupancy). Let z_i=(2J_i−L)/(3L), so the side-zero success probability is (1±z_i)/2 under H±. Under the common even type law, E z_i=0, E z_i²=1/(9L) (first two parity moments match since L≥3), |z_i|≤1/3, and
    P(|z_i|>v)≤4 exp(−(9/2)L v²)
by Hoeffding before conditioning, with parity event probability .5.

For a fixed side string y of length t, K_±(y|J)/F(y) is (1±z)^{#0}(1∓z)^{#1} where F(y)=2^(−t) is fair-coin probability. Jensen and log(1+x)≥x−x² for |x|≤1/3 give m_±(y)≥F(y) exp(−t/(9L)). The squared-likelihood sum relative to F is
    Σ_y K_±(y|J)^2/F(y)=(1+z²)^t.
The displayed Hoeffding bound integrated for exp(t z²) gives E(1+z²)^t≤1+4t/[(9/2)L−t]. Consequently, for t≤L,
    χ²_(type;string)≤e^{t/(9L)}[1+4t/((9/2)L−t)]−1≤2t/L.
The unconditional observation laws m_+(y),m_-(y) are identically equal whenever t<L: K(y|J) is a polynomial of degree t in J and the two parity laws match all integer moments of degree <L. Thus the two independent baselines of the previous lemma are the SAME, including the same marginal law of H, conditional on the pair-ID string.

Choose η>0 small (depending only on δ), u=2η<1, such that sqrt(u/(1−u))≤(1−2δ)/16. Choose c>0 small (depending on η,γ), and set n=floor(c d log M). Using d≈M^(1/γ), the pair-count union bound
    P(max_i t_i> floor(η L))≤d (e n/[d(floor(η L)+1)])^(floor(η L)+1)=o(1)
follows by choosing c so that base is a sufficiently small fixed constant. On all other strings t_i≤η L, apply the leakage lemma to the two channels and the common baseline. Therefore, after averaging the common ordered pair-ID strings,
    TV((H, n raw labels)_+, (H, n raw labels)_−)≤sqrt(u/(1−u))+o(1).
This is **not** conditional equality of raw strings given H; the bound allows dependence between raw outcomes and the exact realized spectrum. It is this anonymous-inventory lemma, not the reflection coupling alone, which supplies the statistical guarantee.

## 4. Fix the spectrum, then pass from prefix to arbitrary adaptive stopping

Since H has the same law under the two hypotheses, the last joint TV is exactly the expectation over H of the prefix TV *conditional on H*. By Markov, on an H-set of probability at least 1/2, this conditional raw prefix TV is ≤(1−2δ)/4 for all sufficiently large M. Combine with the probability 1−o(1) good-H set of Step 1. Choose one H from the intersection before considering any algorithm. Its S is a fixed hard spectrum. Conditional on this H the latent type assignment is uniform over reorderings of a fixed multiset. Both hypotheses therefore have exactly S, as do all their component raw distributions. Provide S or H to the algorithm; neither changes between the two conditional worlds.

If the step-n cutoff algorithm emits a dummy when the true algorithm still needs further raw draws, its two conditional output laws have TV≤(1−2δ)/4 by data processing. The true two conditional output mixtures have TV≥1−2δ−o(1) by approximation guarantee, convexity and Step 1. Same-prefix coupling gives
   P_+(T>n | H)+P_−(T>n | H) ≥ (3/4)(1−2δ)−o(1),
so some valid labeling p of the *same* S has P_p(T>n)≥c_δ. Therefore E_p T≥n P_p(T>n)=Ω_(a,δ,γ)(N log M). Revealing S in advance also gives all unlabeled scalar powers/entropies, including λ exactly; this cannot remove the logarithm. The hard instances require label-specific fractional information. The finite inventory and prefix comparison proof are classical statistical machinery; the conclusion concerns joint powered sample simulation, not estimation of scalar Rényi moments.

**Scope.** Given the assignment of the actual p_i to all labels (logits or scored probabilities), the premise is absent; exact sampling from explicit weights can cost zero raw oracle calls. Told the exact unordered pair-multisets indexed by pair, the given proof no longer applies. Constants can deteriorate as a tends to an integer, δ→1/2, or γ→0. At an integer power the high finite difference in Step 1 is zero; this specifically isolates noninteger behavior. The proof leaves primary empirical native latency and deployment questions untouched.
