# Uniform exact powering: sharp one-spike threshold and weighted adaptive extension

Status: internal proof, not a novelty or matching exact-sampler upper claim.
Complements B2 of the research packet without changing the delivered packet.

## Finite weighted tail inequality

Consider m independent categorical sources, integer exponents α_s>0,
and query costs c_s>0. At the base all sources are uniform on the same
N labels. Put L=log N. Under alternative J=j (uniform prior on j), source s
has its mass at j multiplied by exp(h_s), h_s≥0, before normalization.
Write Λ(h)=log(1+(exp(h)−1)/N). Per-query log-likelihood increments under
the alternative have mean d_s=h_sΛ'(h_s)−Λ(h_s) and variance v_s=h_s²Λ''(h_s).
Set D=max_s d_s/c_s, V=max_s v_s/c_s, H=Σ_s α_s h_s, and
r=exp(H)/(N−1+exp(H)). For real budget t≥0 and cutoff b>tD, set
β̄=min(1,tV/(b−tD)²). For every universally exact adaptive sampler of the
monomial, its total query cost C at the all-uniform base satisfies

  P_base(C>t) ≥ r − β̄ − exp(b)/N − [β̄ + sqrt(2β̄+exp(b)/N)]/2.

For a uniformly TV-δ approximate sampler on the alternatives, replace
r by r−δ. No finite-E[C] hypothesis is needed. The sampler need not know
N or the tilt; giving it N does not invalidate this finite bound as long
as the admissible alternatives are covered by its exactness contract.

**Proof.** Take all internal random choices as a parameter-independent
seed. Observe the algorithm until it stops naturally or is about to
query an oracle whose price would exceed t; after that append dummy
steps with likelihood increment 1 up to floor(t/min c_s) steps. Stop
decisions and source choices are predictable at each real query given
the seed and past. The law Q_j of this censored transcript relative to
the base Q_0 has density R_j equal to the product of the queried
per-source likelihood ratios, including any censored flag and known
output on natural stop by t. The compensated log R_j under Q_j has
martingale increments with total conditional variance at most tV and
total drift at most tD pathwise. Consequently for each j,
Q_j(log R_j>b)≤β̄ by the second-moment bound.

If j≠ell, conditional on the base history a real query to source s has
cross multiplier expectation 1−ε_s², with
ε_s=(exp(h_s)−1)/(N+exp(h_s)−1); a dummy multiplier is 1.
Thus R_jR_ell is a nonnegative supermartingale and
E_0 R_jR_ell≤1 at the deterministic padded horizon. This is the key
point permitting adaptive allocations and censoring; do not use
product moments of fixed independent streams with random lengths.

Let R̄=N⁻¹ΣR_j, let R̄_b be its termwise truncation at exp(b), and
let β be the average true mass removed (≤β̄). Then
E_0(R̄−R̄_b)=β, E_0R̄_b=1−β and
E_0R̄_b²≤1+exp(b)/N using the diagonal bound R_j² 1{R_j≤exp(b)}≤exp(b)R_j.
It follows that TV(Q_mix,Q_0)≤[β+sqrt(2β+exp(b)/N)]/2.
Under Q_mix the probability of stopping by t and outputting the actual
hidden j is at most β+exp(b)/N since stopping by t reveals at most one
output on each transcript. The unconditional probability of correct
j at natural stop is r by exactness, regardless of cost, so the
uncensored experiment's late-stop probability is ≥r−β−exp(b)/N.
The late-stop event is already measurable in the censored transcript,
so transfer it to Q_0 by TV. Each term is monotone in β.

## Asymptotic and exact scope of the testing barrier

Let A=Σ_s α_s sqrt(c_s), and choose
h_s=(L+sqrt(L))sqrt(c_s)/A. Assume max_s h_s≤3 eventually
(e.g., max_s L√c_s/A≤2 with L growing). Then Λ''(h) is between
positive absolute multiples of 1/N over [0,3]. Via
d_s=∫_0^{h_s} uΛ''(u) du, we have V≤const·D. Put η=L^(-1/4),
t=(1−η)L/D and b=(1−η/2)L, giving β̄=O(L^(-1/2)),
exp(b)/N→0 and r→1. Thus P_base(C>t)=1−o(1).
If also max_s h_s→0, then uniformly d_s/c_s=(1+o(1))
(L+sqrt(L))²/(2N A²), and the threshold is (2−o(1))NA²/L.
With one unit-cost source and k/L→∞ this is
(2−o(1))Nk²/log N, strengthening the mean bound in B2.

For the *fixed-budget detection and hidden-index recovery problem* on
this family there is a matching threshold in terms of D: choose a single
source maximizing d_s/c_s, with n=ceil((1+η)L/d_s) fresh queries.
The cost is at most (1+η)L/D+c_s; rounding is negligible since h≤3
implies d_s=O(1/N). Test max_j R_j against exp((1+η/2)L), and return the
maximizer if above threshold. Under base, a union bound and E_0R_j=1
control false alarm by exp(−ηL/2). Under alternative, log R_j has mean
≥(1+η)L and variance O(L), so the true index exceeds the threshold
with probability 1−o(1). Each incorrect likelihood has expectation
(1−ε_s²)^n≤1 under alternative, so another union bound excludes false
high indices. This test may use N and the alternative tilts, and its
output probabilities need not match the exact-power law. Thus the
reduction of exact powering to this one-spike identification task has
a sharp boundary, but the true exact-powering log gap is still open.
This does not exclude a lower bound using additional exactness
constraints imposed by the same family, beyond successful detection.

## Per-source necessary calls and comparison

To lower-bound calls to source s individually, vary only that source
and treat all other observations as part of the independent seed
(their laws agree in the base and alternatives). Censor just after the
budget of source-s draws. The same finite proof applies to the
source-s transcript; arbitrary cost-free draws can be simulated from
the seed, and a.s. termination under all admissible inputs makes a
thought-experiment censor flag well-defined. For α_s/log N→∞ this
yields C_s≥(2−o(1))Nα_s²/log N with high probability in count units.
Separate source bounds do not add up to the matched joint lower:
A² includes genuine cross-source terms. Even with unequal prices,
adaptively changing which source is queried cannot bypass the joint
near-uniform rate above.

The likelihood truncation is related to sparse-mixture testing
(Cai–Wu, arXiv:1211.2265). Existing B2 uses a weaker planted-label
mean bound. No priority claim, empirical run, or change to the
original proof documents for the published baseline.
