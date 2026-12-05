# Hostile calibration audit: exact all-spectrum joint powering

Assumes the existing one-hash, M-row paid packet bound and ordinary exact q_k engine. New checks here concern the independent scale pilot (including nonflat inputs) and how rare scales interact with restarts. No code/GPU performance claim. All symbols below are analysis-only except fully implementable pilot, b, random hash, and ordered packet.

## 1. Uniform in p, not only flat spectra
Fix a=k+β>1, noninteger, and λ=||p||_a, λ_k=||p||_k. For k=1 take τ_1=μ_1=λ_1=1. For k≥2, the first raw k-collision τ_k satisfies uniformly
    P(λ_k τ_k≤x) ≤ x^k/k!,
    P(λ_k τ_k≥x) ≤ C_k exp(−c_k x).
The first bound is the k-subset union. For the second, in n=ceil(C_k/λ_k) deterministic IID draws let S be the number of equal-label k-subsets. E S=choose(n,k)Z_k is bounded above/below by constants. Expanding E S² over two subsets overlapping in ℓ positions bounds the additional terms by C_k Σ_{ℓ=1}^k n^(2k−ℓ) Z_(2k−ℓ)≤C'_k, using ||p||_(2k−ℓ)≤λ_k. Paley–Zygmund gives a collision with constant probability; independent consecutive n-blocks give the tail. Thus μ_k=Eτ_k≈_k1/λ_k. No rare-label or support assumption.

Use r=2m−1 independent τ_k draws, median t̂, U=λ_k t̂. Its upper tail is bounded by the binomial-median bound or uniformly bounded positive moments from median≤2 sample mean. For small u,
    P(U≤u)≤2^r (u^k/k!)^m.
So fixed negative moments too, as long as k m exceeds the desired degree. Good-calibration probability approaches one exponentially in r with fixed endpoint choices.

Independently use exact q_k candidates and the canonical k-collision Wald β gate. Genuine independent attempts have success probability
    s=(μ_k/k)^β Z_a/Z_k = C_a(p) (λ/λ_k)^a,  C_a(p)≈_a1.
Conditional success label is q_a. Observe flags until n successes, with attempt total A_n, V=s A_n/n. This is a rescaled mean of independent geometric(s), uniformly bounded positive moments. Its tiny-value tail obeys
    P(V≤v)=P(Bin(floor(nv/s),s)≥n)≤(ev)^n
by the nth factorial moment/union bound. Thus fixed negative moments as well for n large enough. Standard negative-binomial Chernoff gives a fixed comparable interval with failure exp(−c n); can alternatively get upper moment + lower bound and choose constants. The rule
    b=(n/A_n)^(1/a)/t̂
satisfies **D=(λ/b)^a = C_a(p)^−1 U^a V**. U,V independent. Consequently D, 1/D and log±D have uniformly bounded fixed moments provided n,r chosen for those degrees. In particular the constants do not deteriorate if two different tiers dominate Z_k and Z_a. This is a probability result about flags, not attempt durations. Total paid mean of n accepted calibration outputs is O_a(nR) as proved for Wald, even though the cost of each attempt can correlate with its own flag; do not condition that cost on finding successes by a clock.

W_M=E_{q^M} max 1/p_X≥R≥1/λ. At infinite R the upper is vacuous, but per-gate and per-epoch outputs are a.s. exact/finitely many raw queries. No exponential moment of D is claimed for k≥2.

## 2. Fresh one-epoch calibration removes the log-M pilot and whole-packet cap
Use fixed large constants r,n, depending only on a, *freshly in every epoch*, then one independent hashed M-row production packet at its calibrated b. Include its n pilot successes if desired. They are independent q given all flags, independent median, and later packet count, but need not be independent of their own runtime. Stop after enough ordered accepted labels and trim by count. No duration selection.

Let K_b be the existing large virtual width, polynomial in M+2 and 1/b. Its log satisfies ℓ≤C_a(L+log^+ D), L=1+log((M+2)/λ); indeed b≤1 and log(1/b)=log(1/λ)+(log D)/a. By the checked paid packet bound
    E[packet cost|b]≤C_a[(M+ℓ)/b + ℓ W_M + D W_M + D(M/λ)(1+ℓ)^d], d=max(1,a−1).
Averaging over b uses only fixed polynomial/log moments: replace 1/b by D^(1/a)/λ. This is ≤C_a(L W_M+L^d M/λ). The fixed-size pilot adds O_a(R). Good b≈λ has probability at least a positive constant, and conditional hash power-inflation yields with constant probability bounded total odds; then ρ=D∏(1+(P_j/b)^a)^−1 is bounded below. The fresh epoch's unconditional success count S, including pilot labels if kept, therefore satisfies E S≥c_a M and S≤M+n. Independently repeat whole epochs. For number H reached to supply M labels, the accumulated sum at H∧t is at most 2M+n, so
    E[H∧t] E S = E Σ_{j≤H∧t} S_j ≤2M+n;
take t→∞. Expected total paid = E H × per-epoch paid mean by independence of entry from that epoch. This holds even if the epoch's own expense correlates with its own failures. Expected epochs O_a(1), hence same spectral bound with no cap/fallback and O_a(1) pilot successes in all reached epochs in expectation. If keeping pilot labels, H≤ceil(M/n) deterministically. Exactness conditioned on success indicators (not successful values, timings or oracle costs) follows by ordered product laws per epoch; the chosen b and hash can be disclosed under that conditioning.

The previously proposed *one high-confidence pilot reused for finitely many capped packets plus fresh independent Wald fill* is also sound: for bad b, multiply the fixed packet cap by its weighted polynomial cost and use Cauchy–Schwarz; at cap failure, multiplying independent fallback mean C_a MR by the failure probability is valid. Do not strengthen that to uncapped reuse.

## 3. Concrete counterexample: fixed b + uncapped retry is exponentially expensive even at U_N
Take k≥2 (hence a>2), M polynomial in N, e.g. M=N, and r=O_a(log M). Draw the calibrating median once and reuse b for all packets, possibly rehashing each. Put t=floor(N^(1−1/k+1/a)), which is o(N). The event that every one of the r raw collision pilots sees t distinct draws **before any collision** has probability at least
    ((N)_t/N^t)^r ≥ exp(−C r t²/N) = exp(−o(N)).
Same event trivially prevents a k-collision by t. Independently V≥1/2 with constant probability (E V=1, E V²≤2, Paley–Zygmund). Then D=(λ/b)^a≳N, b≤C/N.

Uniform p_i=1/N means any occupied bucket has P_j≥1/N, hence odds≥D/N. A hash into K_b≳N³ virtual bins has ≥N/2 occupied bins except exp(−Ω(N log N)): fewer require ≥N/2 repeats, whose conditional chance at each insertion is ≤N/K_b, then union over insertion indices. This remains true under each independent rehash as long as b stays fixed. For ≥N/2 occupied bins,
    ρ = D/∏(1+(P_j/b)^a) ≤ D/(1+D/N)^(N/2) ≤ exp(−c_a N)
because D/N≥c_a and the bound decreases beyond a fixed cutoff. Thus expected success probability of any of the M indexed trials is ≤M exp(−c'_a N), including rehash. A production packet spends positive expected raw cost at least one (e.g. there is an empty bucket, whose pure-zero queue requires private Gamma operational time with mean hM/b; all raw marks along that time are charged). Needing at least one more production success therefore costs conditional expected exp(Ω_a(N)) on the bad fixed scale. Multiply by its exp(−o(N)) chance: uncapped reuse has expected exp(Ω_a(N)), contrary to the desired polynomial bound. This disproves the tempting substitution “pilot has polynomial moments ⇒ arbitrary fixed-scale retries cheap.” Capping whole packets/fallback or regenerating the whole epoch is structurally required.

For k=1 this particular trap disappears: U=1, D=V has a uniformly finite exp(cD) moment for n chosen >C c (geometric MGF at argument c s/n). Combined with inverse moments it can even support reuse under an exponential conditional epoch-count bound C D^-1 exp(CD), but fresh epochs avoid subclass arguments.

## 4. Nonflat spectra expose the old birthday-only scale, not the new one
Example a=11/4. Let floor(N^(1/8)) equal heads each have unnormalized weight N^-3/5 while N diffuse atoms share the remaining weight. Head total mass vanishes. Z₂≈N^-1; birthday scale old b=τ₂^(-2(1−1/a))≈N^(-7/11), while true λ=Θ(N^(-3/5+1/22)). Each of the N^(1/8) head odds at the old scale is Θ(N^(1/10)); total D is Θ(N^(9/40)). On hashes keeping those heads distinct, singleton success is at most exp(−Ω(N^(1/8) log N)), not constant even when the birthday pilot is typical. In the new calibration k=2 still estimates this same integer scale; the flags report s≈N^-3/20 and supply the missing corrective power. No theoretical instability from the rare extreme b after whole-epoch resampling.

Reverse example a=3/2. N^(1/10) heads of mass N^-9/20 dominate Z₂≈N^-4/5, while N diffuse atoms dominate Z_a≈N^-1/2. Birthday-only b≈N^-4/15 is too large for λ≈N^-1/3; D≈N^-1/10 and probability of even one positive bit is at most O(D) (absent large alias inflation). Here k=1 has no collision pilot noise, and the accepted flags directly estimate Z_a. A bounded-ratio diffuse theory alone would miss both multiscale examples.

## 5. Fixed nonflat input with infinite mean under sticky calibration
The above exponential counterexample can be strengthened to one legitimate fixed distribution. Let a>2 noninteger, choose 1<γ<1+1/a, and use p_i=c_γ i^(−γ), i=1,2,... . This p is countable, nonflat, λ>0, and R<∞ since a−1>1; W_M≤M R<∞. Fix any M large enough to need at least one production output after the finitely many pilot outputs (r,n are then fixed). A single b is calibrated and reused with uncapped production retries.

For each t, require the first t raw labels in every collision median pilot to be the distinct predetermined names t+1,...,2t, in that order. This costs probability at least exp(−C t log t) since each stipulated label mass≥c_γ(2t)^(-γ), and t̂>t as k≥2. Independently require each of the first t outer Wald attempts to fail; this costs (1−s)^t≥exp(−C' t) since this p is nondegenerate and 0<s<1. Then A_n>t, so x=1/b≥n^(-1/a)t^(1+1/a). At such a b, there are L=Θ(x^(1/γ)) top names with p_i≥b. Independently fresh rehash into K≥x² bins gives ≥L/2 distinct buckets for those names, except probability exp(−Ω(L log L)) by the duplicate-insertion union argument. Every such bucket contributes odds ≥1, so the singleton-corrected success rate is at most (λ x)^a 2^(−L/2) on good hashes and at most one on bad hashes. Hence expected success probability per row over rehash is ≤exp(−c L) for all sufficiently large x. Probability any of the M rows succeeds is ≤M exp(−c L). Each complete production packet has at least one bucket of mass ≤1/K, and must wait for its first local race; its mean time is ≥1/(b+1/K)≥1/(2b), even though there are no literally empty buckets a.s. Optional stopping counts all paid intervening arrivals. Thus conditional on such x the uncapped-reuse mean is at least exp(c' x^(1/γ)) after absorbing constants.

The resulting unconditional mean is bounded below by
    exp(c'' t^((1+1/a)/γ) − C t log t − C't)
for every large t. Because (1+1/a)/γ>1, this diverges. This is an actual infinite-mean failure for fixed p with finite optimal spectral mean, not just a family whose bound constant deteriorates; it is compatible with a.s. eventual outputs when b is fixed. Fresh epoch averaging (§2) avoids all these rare conditional geometric costs. It still visits very bad individual packets, but never multiplies their cost by the inverse of their own success probability.
