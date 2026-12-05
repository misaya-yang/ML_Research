# The price of exactness: global KL versus local Fisher information

Use the compact Bernoulli factory model: unknown p in a known nontrivial
closed interval I inside (0,1); target M independent Bernoulli(f(p))
output bits, with f effectively C² and strictly interior-valued. Private
randomness is free in BOTH alternatives below. Approximate output must
converge in TV for the entire M-bit word uniformly over I, not just match
each marginal. Charge all input draws. Define v(p)=p(1−p).

For always-return approximate conversion the pointwise optimal
high-probability paid input/output ratio is

    L(p) = v(p) f'(p)^2 / v(f(p)).

This result is a direct local-normal comparison, not a priority claim
over [sample amplification and Le Cam comparison](https://arxiv.org/abs/2201.04315).
Its use here is as the sharp reference for the exact factory: the
companion smooth compact theorem, with free private randomness, gives

    G(p) = sup_{r in I, r != p} d(f(p) || f(r)) / d(p || r)

for eventually exact output and high-probability delivery. Exactness
requires the global KL ratio; approximate conversion with whole-word TV
tending to zero only requires the local Fisher ratio. No contradiction
with total-variation data processing: a vanishing TV error need not
preserve an exponentially small event under a fixed distant alternative.
The approximate theorem below uses C²; apply the exact comparison on C³.

## Accessible achievability

Use s=ceil(M^.9) fresh bits, and clip their mean to I, obtaining u.
Except on uniformly vanishing probability, |u−p|≤M^(-.44), by Hoeffding.
Let δ=M^(-.01), n=ceil(M(L(u)+δ)) and take n further bits independently.
Write C for their sum, q=f(u), g=M f'(u)/n, and define the known variance

    V = M v(q) − g² n v(u) = M v(q) [1 − M L(u)/n].

It is uniformly at least c δ M. The always-return sampler generates
a Normal with mean M q+g(C−nu), variance V, rounds to the nearest
integer, and clips to [0,M]. Return a uniform permutation of a word
with that many ones.

For a whole-count TV bound conditional on valid u, replace C by the
rounded continuous Normal X with mean np and variance n v(p).
This costs o(1) uniformly since p is bounded away from endpoints,
n≥δM, and the uniform binomial local CLT gives TV convergence to
rounded Normal. For a self-contained justification of the latter:
restrict to |C−np|≤n^.6 with complementary binomial and Normal tail
o(1); on this window Stirling estimates the ratio of mass to
Gaussian cell integral as 1+O(n^(-.2)) uniformly. Normal X outside
the binomial range affects only a vanishing tail.

Remove the rounding of X before the affine map. The absolute shift is
≤|g|/2, so conditional normal TV costs O(|g|/sqrt(V))=o(1).
The bound |g|=O(δ^-1/2) follows from L(u) being uniformly comparable
to f'(u)^2. The resulting output count before rounding is a Normal of

    mean = M[q + f'(u)(p−u)],
    variance = M v(q) + g²n[v(p)−v(u)].

The mean differs from M f(p) by O(M |p−u|²)=o(sqrt(M)) and the
variance differs from M v(f(p)) by o(M) because g² n≤CM.
Normals with these nearby parameters have TV o(1), uniformly.
Rounding/clipping cannot increase TV, and a second binomial local CLT
identifies the target count. Randomizing a uniform conditional word
preserves count TV exactly. Numerical randomness can be implemented
with additional o(1) TV via controlled randomized rounding precision;
this does not buy source draws. Finally (s+n)/M converges to L(p)
uniformly in probability, and in expectation since the possible ratios
are uniformly bounded. This also covers f'(p)=0 (zero asymptotic ratio).

## Converse with random input budgets

Suppose an approximately valid always-return factory has uniform
whole-word error o(1), and finishes by n=ceil(Mρ) with probability
tending to one at a point p. Pad input to n independent bits and
substitute a fixed output on deadline failure. For any fixed local
alternative p+h/sqrt(M) inside I, its raw likelihood ratio has bounded
second moment under p (one observation contributes 1+O(1/M)),
so failure also vanishes there. Replacing the original output by
the placeholder changes TV by o(1) at both points. The target laws
therefore obey, by data processing, their pairwise TV ≤ pairwise
input TV+o(1). Counts are sufficient and the same local CLT gives
limits:

    input TV  = 2 Φ(|h| sqrt(ρ/v(p))/2) − 1,
    target TV = 2 Φ(|h f'(p)| / (2 sqrt(v(f(p))))) − 1.

For ρ=0, one may pad arbitrary small positive rates and pass to zero.
Monotonicity for nonzero allowed h gives ρ≥L(p).
One-sided alternatives handle endpoints. This lower bound is not a
claim about pointwise, nonuniform approximation at a privileged p
or only marginal error, nor about relative accuracy on rare events.

## Concrete separation, from modest to arbitrary

Nacu–Peres's ordinary square f(p)=p² on I=[.4,.6] has L(.5)=4/3.
At p=.5, the exact ratio is already ≥d(.25||.36)/d(.5||.6)
≈1.361667; the exact square analysis in the companion note gives
equality. The old algorithm short-circuit AND uses 1.5 at p=.5.

A strict zero-to-positive separation can be smooth: take I=[.2,.8]
and f(p)=.4 + 4 max(0,p−.55)^4. It is effectively C³ and interior.
At p=.5, the approximate ratio is 0; the exact global ratio is
positive from the fixed rival p=.8. A stronger O(log M) approximate
cost at this p follows by using a small initial pilot only to certify a
point separated from the flat interval edge; the pilot must have
vanishing error uniformly before using the shortcut (otherwise fall
back to the universal approximate method). This zero-versus-positive
distinction persists when errors are measured on all M outputs jointly.

For the actual α=1.5 normalized binary escort, equality at the fair
point (both 2.25) means a large *finite* exact-versus-approximate gap
cannot be inferred from the asymptotic formula. In particular the
verified 288-logical-row approximate group is a real control at the
same five physical microbatches. Use this theorem to explain global
exactness pricing, not to promise an accelerator advantage.

## Fixed finite categorical alphabets

The same approximate argument is not peculiar to coins. Let the
source alphabet d and target alphabet e be fixed and named, work
in the first d−1/e−1 probability coordinates, and take a known
compact set K in the interior source simplex. Assume F(p) is C²
on a neighborhood of K and target probabilities are bounded away
from zero there. Write V_p=diag(p_{<d})−p_{<d}p_{<d}^T for the
covariance of a single source partial-count vector, V_q analogously,
and J_p=DF(p) in these coordinates. Then the achievable uniform
approximate ratio is
[
 L(p)=\lambda_{\max}\!
 \left(V_{F(p)}^{-1/2}J_p V_p J_p^T V_{F(p)}^{-1/2}\right).
]
It is optimal at each p with all local directions allowed (e.g.
p in the relative interior of K within the full source simplex).
We do not give a corner-optimal converse for arbitrary K, nor an
alphabet-size-uniform TV rate.

The paid pilot can take the empirical source frequencies, clipping
only to an interior neighborhood of K and discarding unlikely pilots
outside that neighborhood; evaluating F and J at these allowed u
does not require an oracle. Use the same s, δ and n based on L(u).
Replace scalar gain by G=M J_u/n, and add an independent Gaussian
with covariance (W=M V_{F(u)}-nG V_uG^T\succeq c\delta M I).
Compactness and the definition of L give
(|G|=O(\delta^{-1/2})) and (n|G|^2=O(M)), so removal
of lattice rounding in the input changes TV by o(1). Use componentwise
rounding for the first e−1 output counts and replace invalid vectors
by any valid count; normal approximation has vanishing probability
of clipping. The same Stirling window argument works for fixed
dimensions, and the transformed mean and covariance have the same
o(sqrt(M)) and o(M) errors in norm. Thus the entire ordered word is
approximately IID in TV. The lower bound applies a fixed local
direction h and the Gaussian TV formula with distances
(sqrt{\rho h^T V_p^{-1}h}) and
(sqrt{h^T J_p^TV_{F(p)}^{-1}J_ph}); maximize their squared ratio.

This certifies the previously conjectured approximate half of the
strong-converse examples in ORAL_RAW_RATE_STRONG_CONVERSE.md:
- Binary escort α=1.5, p=.8, r=.2, every compact interval containing
  both: exact needs at least 35/18, approximate attains 25/18. This
  is a 40% cost ratio even with private bits free on both sides.
- One head of mass .1 and 4096 equal tail labels, α=1.5: in a compact
  chart containing an interior point with sufficiently tiny head,
  exact needs >10× outputs in raw samples (the global comparison
  tends to 10.549 as the rival head tends to zero), whereas whole-word
  approximate attains about 5.217. For each fixed larger support
  there is a separate compact region and theorem; the exact/approx
  ratio can grow without bound across such fixed-support problems.
  This is not a proof when support grows with M nor a finite real
  model wall-time comparison.
