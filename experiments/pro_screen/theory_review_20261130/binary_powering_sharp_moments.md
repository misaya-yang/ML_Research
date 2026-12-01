# Sharp fair-binary powering moments, with IID output and charged reuse

For a supplied binary alphabet, require r jointly IID exact powered
bits. An arbitrary factory may adaptively query, cache, or reuse inputs.
Write d≥2 for the exponent, or total degree Σ_j α_j of a monomial.
At the fair instance, for any positive λ<λ*=log sec(π/(2d)),
  E exp(λT) ≥ sec(d arccos(exp(−λ)))^r.
Every exact factory has infinite exponential moment at λ≥λ*.
Independent restarts of the ±d walk attain the entire lower curve.
This lower only needs exactness on a neighborhood of the common-bias
fair curve. The periodic walk is independently exact on the full
binary domain even for heterogeneous source biases.

## Proof via exact output law on the complex lens

For output word y, the contribution from n input flips is a sum of
nonnegative seed coefficients times z^a(1−z)^(n−a), one term per
stopping path. On max(|z|,|1−z|)≤exp(λ)/2 the sum of magnitudes for all
n,y is at most the fair exp(λT) moment. When this moment is finite,
the series is analytic in the interior and continuous on the
closed lens. Along the common-bias model the adaptively selected
query sequence remains IID Bernoulli(z) when z is real. Exactness
identifies the analytic series with
  z^(ds)(1−z)^(d(r−s)) / [z^d+(1−z)^d]^r
for each word with s ones. To bypass any concern about other poles,
multiply the analytic series by the denominator before applying
the identity theorem. Put φ=arccos(exp(−λ)), z=exp(iφ)/(2cos φ);
1−z is conjugate z. When dφ<π/2 the absolute value of this
probability is 1/[2 cos(dφ)]^r. Sum over all words. If the moment
is infinite, the lower is immediate. Monotonicity and approach
to the pole yield divergence at λ* and beyond.

For the fair walk, the interior substochastic transition matrix
has spectral radius cos(π/(2d)). The finite-moment recurrence with
boundary 1 solves to cos(φ x)/cos(φ d) from position x. At x=0 take
the r-fold product for independent restarts. The tail is
O(n^(r−1)ρ^n) at ρ=cos(π/(2d)), by geometric bounds and convolution.
For any exact factory the limsup of that normalized tail is positive:
if it were zero, the tail-generating identity and
Σ n^(r−1) exp(−δn)=O(δ^(−r)) would give moment o((λ*−λ)^(−r)),
contrary to the lower. For r=1 equality at a nonzero irrational
φ/π forces each terminal word to have signed displacement ±d by the
equality case of the triangle inequality, so it must be first hitting
of ±d a.s. Otherwise its moment strictly exceeds the walk's.

## Weighted adaptive extension (lower bound only)

Let query j cost c_j>0, define φ_j(λ)=arccos(exp(−λ c_j)), and
F(λ)=Σ_j α_j φ_j(λ). Require exactness on an open real box around the
independently varying fair sources. Same triangle argument gives
  E exp(λ C) ≥ sec(F(λ))^r for 0<λ<λ_w,
and divergence at λ≥λ_w, where F(λ_w)=π/2 (d≥2).

For the proof, give each source its own complex coordinate z_j
in the lens max(|z_j|,|1−z_j|)≤exp(λ c_j)/2. The absolute
contribution of any stopping path is dominated by its fair
probability times exp(λ C). At each path the source selection is a
function of the seed and preceding known outcomes, so no random
allocation count is treated as independent. Each finite n sum is
analytic (integrate over seeds); convergence on the product of
closed lenses is uniform by summability at the fair instance.
Multiply by the rth power of the common polynomial denominator
and identify from the real box by the one-variable identity theorem
one coordinate at a time. Evaluate at
z_j=exp(iφ_j)/(2cos φ_j) and its conjugate complement. The sum of
absolute output masses is sec(F)^r. F'(λ_w)>0 and finite, so the
same tail limsup conclusion holds with n^(r−1) exp(−λ_w n)
for integer cutoffs n, even for real-valued costs. No unequal-cost
attaining construction is claimed. If exactness were promised
only on the common-bias diagonal, this weighted proof would not
apply: its complex continuation uses independent biases.

## Pointwise optimality at the very first possible deadline

If validity is global for every common p in (0,1), then on every
finite stopped path with fixed positive seed measure and output of
s ones there must be at least ds heads and d(r−s) tails. Indeed its
positive monomial contribution cannot exceed the target word
probability: let p→0 for the heads and p→1 for the tails. Hence
T≥rd a.s. At n=rd only the monomial p^(ds)(1−p)^(d(r−s)) can occur
for that word. Its coefficient is at most 1 by dividing by the
monomial and letting p→0. This proves
  P_fair(T≤rd)≤2^r 2^(−rd),
with equality for the independent walks: all d increments must
have the same direction in each walk to hit at time d.
This does not prove optimality for every deadline. The endpoint
argument needs global validity, unlike the positive-moment lower.

Precedent: [Nacu–Peres, Fast simulation of new coins from old,
Proposition 20](https://arxiv.org/abs/math/0309222) uses analytic
continuation of stopped-prefix Bernstein polynomials. The exact
walk and its expected-cost analysis are recorded in
[periodic_binary_monomial.md](periodic_binary_monomial.md).
Compare [large-alphabet IID reuse](uniform_powering_iid_reuse_lower.md).
No priority claim.
