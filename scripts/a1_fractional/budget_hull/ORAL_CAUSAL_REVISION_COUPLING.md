# Minimize visible provisional revisions without new source draws

In the α=2.75 binary service, a first response may be provisional.
The 6j holdout returned 270/288 words already final; all 18 other
words changed both ordered labels and original-position marks at
finalization. This does not contradict a small first-output TV:
TV is marginal, while visible edits depend on the coupling. The
timed policy used separate provisional and final randomness.

## Sharp causal coupling within a repair fiber

An unfinished binary request first emits a word of length M with
count B from an exactly known rational table row F (indexed by its
initial count). It continues collecting opaque source draws. The
paid continuation, indexed by its resolved fiber H, does not use
the first-response coin. At that point the original exact final
count is sampled from another known rational row G_H. Neither
probability row is the unknown source probability p.

For each fixed H, among couplings that preserve both count laws
F and G_H within that fiber, a single online coupling attains both

    P[first count != final count | H] = TV(F,G_H),
    E[ordered label Hamming distance | H] = W_1(F,G_H).

Use cost |b−b'| in W_1. It is not necessary to estimate p, take
extra raw draws, or delay the first response until the fiber is known.

**Construction and proof.** Sample B~F and publish its word. Upon
resolving H, let L_i=min(F_i,G_i) and A=F−L, D=G−L. Retain B=i
with probability L_i/F_i (only positive F_i occur). Otherwise use
a conditionally uniform quantile within the i-th A mass interval
and map its rank to D by inverse CDF. The unmatched mass is
transported monotonically, with the same total on both sides. The
retained mass is maximal since all diagonal coupling masses are
at most L_i, and disjoint residual supports cannot add a diagonal.
In one dimension, monotone residual transport attains the integral
of absolute CDF difference. Removing the same diagonal mass from
each distribution leaves that difference unchanged, so the
construction also attains W_1 for the original distributions.

For word order, choose an independently uniform ordering of its M
positions before publication. Mark positions with the first B ranks
as ones and the rest as zeros; use the same ranking at final count
B'. Both orderings are uniform conditional on the respective
count, and exactly |B−B'| label positions can change. No coupling
can do better on any realized count pair. This construction
preserves the eventual exact ordered-word law and the existing
first-word marginal law. If the final mark-selection rule ignores
provisional coins and takes a deterministic list for each label on
the paid tape, the final marked *marginal* conditional on each
fiber also remains unchanged. It need not match the old marked
sample pointwise for fixed PRNG seed, or retain the same marks in
positions whose label does not change.

The conditional independence requirement is essential: the original
continuation determines H without reading B or its ordering
seed. In the existing code this is the prefix c and repair count
index computed before the final count coin in
`rational_275_first_then_final.py`. A policy that adapts future
draws after looking at the first payload cannot invoke this proof
without reestablishing the relevant conditional laws. The lower
bound is among fiber-law-preserving couplings, not all possible
exact repair-first algorithms; the unconditional general lower
bound is the TV between first and final marginal laws.

## Empirical interpretation

Causal recoupling should be compared by label-change probability,
Hamming edits, marked changes, and unchanged source bill. CPU
replay can decide whether the fallback and exact repair rows have
enough overlap to justify a native follow-up. Compare both policies
on the same completed fibers, not a new set of easier prompts.
Nothing here turns the old 6j result into a claim about successful
downstream workflows.

The implementation is `fiber_revision.py`; its exact integer
tests cover 676 nonzero three-count row pairs, conditional uniform
marked-word marginals on small examples, and paid-path parity on
240 matched IID fixture requests. The original 6j logs retain
changed-position totals, not the per-request replay fiber, so
these tests are not a reanalysis of its individual revisions.

The [directed-integer 48-source receipt](ORAL_CAUSAL_REVISION_DEV48_RECEIPT.json)
integrates the original and new coupling on the **same 48 old CALM
development source laws**. Evaluated at the independently estimated
frequencies, word-label revisions fall from 6.9408% to 2.3484%, and
average label positions edited per request from .44062 to .06425.
When the population laws vary over their simultaneous 95% source
intervals, the probability reduction is enclosed by 3.0155 to
6.6623 percentage points and the mean edit reduction by .31397 to
.45730. This is uncertainty over the original fixed panel's source
laws, not sampling confidence for new prompts. The two endpoint
marginal laws and paid source paths remain unchanged by construction.
No mark-identity stability or native overhead claim is made.

## Deterministic evaluation over every pinned repair fiber

For offline evaluation at a specified p, integrate over failed raw
count c at 256, exact powered count v, and fourth-root count u.
The mass of each (c,v,u) is the binomial raw-count probability times
the certified prefix-miss mass in that row, multiplied by independent
binomial masses for v and u. The repair selects row indexed by
k=4c+11v+u. No sampled empirical T or Q, regression, or simulated
latency enters this numerical finite sum.

| Source p (symmetric) | Requests needing repair | Old → coupled probability of word edit, among repairs | Old → coupled average label positions edited, among repairs |
|---|---:|---:|---:|
| .33 / .67 | 7.94% | 99.84% → 40.81% | 6.53 → 1.04 |
| .35 / .65 | 4.74% | 99.97% → 52.31% | 8.05 → 1.29 |
| .40 / .60 | 3.16% | 100.00% → 71.52% | 11.58 → 2.28 |
| .45 / .55 | 1.71% | 100.00% → 76.38% | 14.50 → 2.25 |
| .50 | 1.52% | 100.00% → 72.08% | 15.64 → 2.02 |

At fair p, it leaves the word completely unchanged on roughly
28% of previously provisional requests and reduces visible edits
by about 87%. These are deterministic calculations on the audited
binary algorithm under IID input, not CALM-L observations,
bootstrap estimates, or guarantees on arbitrary payload markers.
Recompute with `python3 -B oral_revision_fiber_integration.py`.
The provisional TV certificate and source cost are unchanged;
CPU coupling overhead is a separate implementation question.

## A lower bound even when first and final TV vanish at the source law

Consider any p-blind binary service stopped after N oracle calls,
with provisional word Y and final word Z. Write r=P_p(Y≠Z). For
any fixed event A let δ(p)=P_p(Y∈A)−P_p(Z∈A). At a full-support
p with a derivative δ' and 0<E_pN<∞,

    r >= max{|δ(p)|, δ(p)^2 + p(1-p) δ'(p)^2 / E_pN}.

Indeed, the stopped transcript KL from p to p+h equals
E_pN times the KL of one draw. Contract to
D=1{Y∈A}−1{Z∈A}. Its support is invariant in the interior because
each finite transcript's positive probability transfers. Its
finite probability vector changes by O(h) by Pinsker. Expand the
contracted KL to second order and apply Cauchy–Schwarz with the
centered D under p, obtaining
δ'(p)^2 ≤ E_pN Var_p(D)/(p(1-p)).
Use Var(D) ≤ r−δ². Zero variance forces zero derivative; the
marginal |δ| inequality is immediate. In the categorical case the
same proof replaces 1/[p(1−p)] with Σ_i v_i²/p_i for a directional
tangent v, i.e. sum_i v_i=0.

For a one-bit provisional raw draw and a final powered draw, the
marginals agree at p=1/2 but have derivative difference 1−α.
Therefore revision times expected raw cost is at least
(α−1)²/4 even there. Vanishing marginal error at a single law
does not imply a low-revision finite-cost correction. This is a
bound for any causal service, unlike fiber-optimality above.

## Sharp minimax constant for raw-to-square powering

In the following separate binary problem, the first output must be
a raw Bernoulli(p) bit and the final output an exact Bernoulli(q₂).
Let R(C) be the smallest worst-law excess revision over marginal
TV, among p-blind services with uniform expected total sample
budget C. Then

    R(C) = 1/(4C) + O(C^-2)  as C→∞.

The lower bound from the preceding section at p=1/2 is 1/(4C).
It allows any first sampler with the specified Bernoulli(p) law,
rather than just an algorithm constructed below.

**Constructive upper bound.** Return the first raw coin Y.
Independently draw V from q₂ by rejecting pairs that disagree.
On agreement, keep Y. Given a mismatch, start a p-biased walk
at +1 if (Y,V)=(0,1), and at −1 otherwise. Stop when it returns
to zero or reaches either boundary ±L, where L≥1 is an integer.
Keep Y on a return to zero, otherwise revise to V.

Let s=p²+(1−p)² and w=p(1−p)/s. The mismatch orientation has
masses p w and (1−p) w. Let A be p times the probability of
reaching +L before 0 from +1, and B be (1−p) times the
probability of reaching −L before 0 from −1. These are also the
±L hitting masses for a walk that takes an initial p-biased
step from zero, then stops at its first return or boundary.
Gambler's ruin gives

    A−B = 2p−1,
    A+B = d coth(L arctanh d),   d=|2p−1|,

with A+B=1/L when d=0. Consequently the final one mass is
p+w(A−B)=q₂ exactly, and revision is w(A+B). The TV between
the raw and powered laws is wd. Using coth(x)−1≤1/x and
d≤arctanh d gives excess revision at most w/L≤1/(2L), with
equality at fair p.

The complete expected length of this walk, including its
initial orientation, is L. At nonzero drift this follows from
Wald's identity: the expected exit location is L(A−B),
which is L times the drift. At zero drift use the martingale
S_t²−t and Pr(exit at ±L)=1/L. The finite absorbing chain has
finite mean, and p=0,1 have immediate agreement. Only the
increments after initial orientation consume further draws.
Thus expected total raw cost is 1+2/s+w(L−1), maximized
at fair p as L/2+4.5. Taking the largest L with L/2+4.5≤C
gives the matching leading constant. This is a construction,
not a lower-bound-only claim; it does not say that its additive
cost is optimal or that it solves arbitrary exponents.

### Fixed real exponents: uniform 1/C rate

The excursion also gives the sharp *rate* for any fixed α>1 in
the binary raw-to-power problem, though not a sharp leading
constant except α=2. Put θ=q_α(p), and let w=p(1−θ)+(1−p)θ
be the mismatch probability of independent Y~p and V~θ. On a
mismatch, the chance of a positive orientation is
(1−p)θ/w = q_{α−1}(p), since the two orientation masses have
odds (p/(1−p))^{α−1}. Drive the same excursion with independent
q_{α−1} coins, with first orientation already provided by the
mismatch. The boundary balance preserves the exact final law,
and the extra revision over TV is again at most w/L≤1/(2L).
The expected raw cost is
1+C_α(p)+w(p)(L−1)C_{α−1}(p), where C_s denotes the mean
raw cost of a powered coin. The call-count identity extends to
raw cost by Wald for IID coin/cost pairs, since whether a future
coin is requested is known before that coin is drawn.

For α>1, C_α can be uniformly bounded on binary laws by
a uniform label proposal and exact power-gated rejection.
For β=α−1∈(0,1), the same proposal followed by a fractional
gate costs O(p_min^{β−1}) in the interior, even though it
need not have bounded mean at the endpoints. Here w≤2p_min
so w C_β is bounded. At deterministic sources Y and V agree
and the excursion is never run. For β≥1 the powered coin can
itself have bounded mean. Thus overall cost is uniformly O(L).
Together with the stopped-likelihood lower bound at fair p,
the minimax excess revision is Θ_α(1/C) for each fixed α>1.
This does not establish the exact leading constant for α≠2.

## Sharp leading constant at every rational exponent

For a rational α>1, the minimax excess revision in the same
binary raw-first contract is
`(α−1)^2/(4C)+O_α(C^-2)`.
The stopped-score bound supplies the leading lower bound at fair
p. A bounded fractional bridge allows the expensive part of the
excursion to use ordinary raw coins, rather than a costly powered
coin at every step.

Write β=α−1=c/d, K=ceil(β), and L≥K an integer. Generate Y and
V as above. On mismatch, begin the signed bridge at ±c on the
integer lattice, oriented positively for (Y,V)=(0,1). Run a
walk with up-step probability q_{1/d}(p) until it reaches 0
(return Y) or ±Kd. Upon hitting ±Kd, start an ordinary raw
p-biased walk at the corresponding signed ±K and stop at 0
(return Y) or ±L (revise to V).

For p≠1/2 put ρ=(1−p)/p. The positive/negative initial mismatch
masses a=(1−p)q_α and b=p(1−q_α) satisfy b/a=ρ^β and
a−b=q_α−p. The positive bridge survival factor is
(1−ρ^β)/(1−ρ^K). The negative factor is this same factor
times ρ^{K−β}. Thus the surviving masses have ratio ρ^K
and retain signed difference q_α−p. The ordinary segment
applies the same argument from K to L. The exit ratio is ρ^L
and the signed difference is again q_α−p, proving exactness.
All formulas at p=1/2 follow by the unbiased ruin probabilities.
At p=0 or p=1, there is no mismatch.

Set g(p)=(q_α(p)−p)/(2p−1), with g(1/2)=β/2.
The resulting total revision is
g(p)|2p−1| coth(L arctanh |2p−1|); excess over TV is at
most g(p)/L. Since tanh(αx)≤α tanh(x) for x≥0,
g(p)≤β/2, and equality in the excess bound holds at fair p.
On the long raw-coin segment Wald's identity gives expected
unconditional cost (L−K)g(p): the weighted exit and initial
signed locations are L(q_α−p) and K(q_α−p). At fair p the
square martingale yields the same formula: the weighted
squared exit and initial locations are Lg and Kg.

Initial exact proposal and bridge have uniformly bounded mean
cost for each fixed α. The bridge has fixed width Kd and a
uniformly bounded expected step count (a run of Kd consecutive
steps in the more likely direction must absorb it). For d>1
a q_{1/d} coin at p in the open interval costs
O_α(p_min^{1/d−1}) by the fractional gate, and the bridge is
entered with mass at most 2p_min, canceling the endpoint cost.
For d=1 it uses the raw coin. Thus the supremum budget is
at most (β/2)L+O_α(1). Taking L proportional to 2C/β
matches the all-service leading constant β²/4.

### Extension to IID groups at fair p: factor two, not m

Let I and J be independent counts of m raw and m powered bits.
For each unordered pair i<j, the two mismatch orientations have
odds

    P(I=i,J=j) / P(I=j,J=i) = (p/(1−p))^[(α−1)(j−i)].

Use the fractional bridge and raw excursion with that height.
Their signed flux equals the original pair's signed flux, so
the final count marginal is exactly Bin(m,q_α). Identical counts
need no revision. A single independent order seed lifts both
counts to uniformly ordered words and preserves both target
marginals. This is a single-request construction, not an
exchange of physical marks across different clients.

At fair p let I,J now be independent Bin(m,1/2), and
`G=(α−1) E|I−J|`. Choose a common large integer L for
all long-run boundaries. The revision probability is
G/L and total expected raw cost is G L+O_{α,m}(1).
Consequently the work-times-revision limit is G². The
all-service lower bound, at the same fair law, applies the
stopped-score inequality to the event "strict majority of ones."
The derivative gap equals (α−1)E|2I−m|, yielding
work times revision at least
(α−1)²(E|2I−m|)²/4. The ratio of the two constants tends to
two as m grows by the binomial CLT with uniform integrability.
For m=1 it is exactly one. This is a finite-group comparison
at the fair law, not a sharp uniform excess-over-TV claim:
away from fair, pairwise fluxes can cancel in the marginals,
so their absolute sum can exceed the marginal TV.

### A bounded-cost bridge for all fixed real exponents

The leading constant does not need a rational exponent. To replace
the radical walk, pick an integer K>β and set
Δ_s(p)=[p^s−(1−p)^s]/(2p−1), with its continuous extension
at fair p. Define two positive weights for the positive orientation:
(p^{K−β}Δ_β(p)) for proceeding to +K, and
((1−p)^βΔ_{K−β}(p)) for returning the provisional result.
They sum to Δ_K. Reflect p for the negative orientation.
Their normalized success probability is exactly the positive
bridge survival factor (1−ρ^β)/(1−ρ^K), so the downstream
raw excursion and its analysis do not change.

Each Δ_s can be implemented up to a known common constant.
For s≥1 use
`Δ_s=s∫_0^1 [t p+(1−t)(1−p)]^(s−1) dt`.
A known private random t selects between p and its complement
to generate the affine-mixture coin; integer matching and a
fractional Bernoulli gate implement its power. The expected cost
integrates (u^{r−1}) when the power r∈(0,1), which is bounded
uniformly when u traverses the interval between p and 1−p.
For 0<s<1 use the identity
`Δ_s=2Δ_(s+1)−[p^s+(1−p)^s]`.
The two terms are simulatable after a common normalization,
and Δ_s≥s by the mean-value theorem. The difference-coin
construction in [finite-prefix repair](ORAL_FINITE_DEADLINE_TRANSPORT.md)
then has a fixed gap in its linear factory, even without extra
thinning. Its required mean in the open interval is
O_s(1+p_min^(s−1)). Each remaining explicit probability factor
admits the same power-gate bound if its exponent is below one.
Use a common known deterministic scale for both weights so the
race preserves their ratio. All positive exponents are fixed, so each weighted coin has
cost O_α(1+p_min^(-r)) for some r<1. Race the two weight coins
after the same constant scaling; their sum Δ_K is bounded
below by a positive constant. The mismatch entrance probability
≤2p_min again yields uniformly bounded mean bridge cost.
Deterministic sources never need the bridge. With computable
exponents these are exact probability coins; the rational bridge
has a simpler finite-state outer walk (its fractional coins still
use variable-length raw sampling).

The statement generalizes further to provisional q_γ with
1≤γ<α: replace β by α−γ and start with independent Y~q_γ,
V~q_α. Their mismatch orientation odds are still ρ^(-β);
the final correction preserves its signed flux. With
z=arctanh(|2p−1|), the sharper gain envelope follows from
tanh(αz)−tanh(γz)≤(α−γ)z sech²(γz)≤(α−γ)tanh z.
The same lower/upper leading constant is (α−γ)²/4.
For example, a square-power provisional response followed by
α=2.75 has constant 9/64 instead of 49/64 from a raw response.
This is a tradeoff in expected sample cost and actual revisions,
not a claim that the square-power first response is free.


Related work: [Corenflos and Särkkä, *The Coupled Rejection Sampler*](https://arxiv.org/pdf/2201.09585#page=4)
also couples exact marginals but evaluates density ratios and does not
require a first result to have already been published. The claim here
is the sample-only causal excess-revision constant, not a first result
on near-maximal coupling in general.


## Sharp whole-word rate at balance

The factor-two construction above can be sharpened to the exact
leading constant at a fair source, while remaining marginally
exact on all sources. For m-count powered words under exponents
γ<α, the fair optimal work times revision is
`(α−γ)^2(E|2I−m|)^2/4`, I~Bin(m,1/2), as the allowable
expected cost at fair grows. The majority-event information
bound gives the lower constant; the construction below matches
it. This is local budget optimality, not an all-source supremum.
At α=2.75,m=32 the constant is 15.3554115 from raw and 2.8203817
from square-powered provisional samples. No GPU or model
quality claim follows from these constants.

### Whole-word algorithm: a second-order orbit correction

Issue an ordered word of m labels with count I~Bin(m,q_g) and uniformly
random ordering given I. Let D=|2I-m| be its unsigned distance from
balance, and call the orientation positive if I>m/2. Conditional on
distance D, the orientation has odds x^{g D}; use an independent fair
dummy sign at D=0. Write Aexp=a for the target exponent and Gexp=g
for the initial exponent. The eventual target has count
J~Bin(m,q_Aexp). Denote two unsigned distances by u<v.

1. Independently draw a target count J using m exact scalar powered
   samples. For identical unsigned distances, keep D. Otherwise try
   to transfer the initial unsigned distance to |2J-m|. The following
   thinning preserves every unordered pair's net flow, hence is an
   exactly target-marginal transition on unsigned distances.
2. Generate *fresh independent* auxiliary orientations s1,s2 for the
   current initial and proposed target distance (odds x^{Gexp D}
   and x^{Aexp |2J-m|}). They are independent of the actual original
   displayed orientation given its unsigned distance. A zero distance
   uses a private fair coin. For t=s1*s2 put

       Hf=Aexp*v+t Gexp*u,    Hb=Gexp*v+t Aexp*u,
       h1=(Hf+Hb)/2,         h2=(Hf-Hb)/2.

   Both heights are positive since v>u and Aexp>Gexp. For forward
   u->v define two auxiliary signs S=T=s2. For reverse v->u set
   S=s1, T=-s1. Conditional on {u,v} and t, the four state weights,
   up to one common positive factor, are exp(z(h1 S+h2 T)), z=log(x)/2.
   To see the common factor, collect the binomial multiplicities of
   the two symmetric counts and the source/target partition functions
   for m labels. Their product is unchanged under exchange of u,v;
   if an unsigned distance is zero its dummy sign doubles and halves
   the weights on both sides identically. Forward sign patterns weigh
   exp(+/- z Hf), reverse ones exp(+/- z Hb). Consequently S,T are
   independent with orientation odds x^{h1} and x^{h2}.
3. Run independent signed filters on S,T to integer height H2. Transfer
   orbit iff both are retained. Since S*T identifies forward versus
   reverse, its retained signed expectation equals its original
   expectation in every unordered-pair/parity block. Hence the final
   unsigned-distance law is exactly the target law.
4. On transferred orbit, sample a new independent sign of odds
   x^{Aexp Dnew}. On unchanged orbit of distance D, the actual
   original sign still has odds x^{Gexp D} because all orbit draws
   used independent auxiliary signs. Compare it with a fresh exact
   sign of odds x^{Aexp D}; on disagreement preserve its signed
   net flow using the ordinary signed filter of height kD and cap
   H. On agreement keep it. This gives the correct target sign
   conditional on either provenance of the final orbit. A zero
   distance has no orientation and needs no correction.
5. Reuse a uniform per-request ordering seed independent of all count
   computations to map the final count to an IID ordered word. When
   counts coincide the entire ordered word coincides. This proof
   handles label identity, not a guarantee of the same terminal RNG
   trace as another implementation.

For fixed m and exponents, choose H2 about H^(2/3), eventually larger
than all finite latent heights. At balance, the conditional transfer
rate in each orbit/parity block is h1*h2/H2², hence total is O(H2^-2).
All startup and fractional-grid costs are O(1) at balance. Each
signed filter costs O(H2) in expectation there, so the total orbit
overhead is O(H2). A remaining same-orbit request of diameter D has
fair orientation change probability kD/(2H) and ordinary-walk cost
(H-ceil(kD)) kD/2; taking expectation yields

    R = k E|2I-m|/(2H) + o(1/H),
    E_{1/2} N = H k E|2I-m|/2 + o(H).

The first display uses O(H2^-2)=o(1/H). Taking H to approach the
charged C-budget from below (e.g., subtract a sufficiently large
multiple of C^(2/3)) establishes the upper bound. This proves the
whole-word fair coefficient matches the general information lower
bound. It does not assert a practical speedup or an all-p uniform
rate for this multivariate score.


Run `python3 -B test_revision_whole_word_orbits.py` for 48 exact
enumerations of its event branches. They use rational odds
presentations and do not replace the proof. The signed filter is
the preceding rational bridge; for computable real heights replace
that bridge by the two-weight difference-coin construction.

## Multicategory scope: uniform-centre bracket, not a sharp constant

For a K-label source, let one initial label have law q_γ and one
final label law q_α, with fixed computable α>γ≥1. Require exact
marginals for every p, and charge expected cost C at the uniform
law p*=1/K. The optimal revision probability at p* has the
first-order bracket

    (α−γ)^2 (K−1)/(2 K C)
       ≤ inf Pr(Y≠Z)
       ≤ (α−γ)^2 (K−1)^2/(2 K C) + O_{α,γ,K}(C^-2).

For the lower bound, write the finite observable
U=e_Y−e_Z, the signed vector of label indicators. At p* its
mean is zero and the derivative of its mean along the simplex
tangent is −(α−γ) times the identity. For any unit tangent
u, use the event-score argument with the bounded scalar uᵀU
and perturb p in the direction u. The source's per-query
Fisher information in that direction is K. Therefore
Var(uᵀU)≥(α−γ)²/(KC). Sum over K−1 orthonormal tangent
vectors and use E||U||²=2Pr(Y≠Z). This does not assume a
specified pairwise coupling or a known probability vector.

For the upper bound, independently obtain Y~q_γ and V~q_α.
On agreement keep Y. On disagreement, order the unordered
pair {i,j} and view the direction from Y to V as an orientation.
The ratio of the orientation masses is (p_j/p_i)^(α−γ).
Generate the pair-conditioned input character by rejecting
labels outside that pair, then apply the already proved signed
filter of height β=α−γ and boundary L. Change to V only if
the filter retains the orientation. Each pair's signed net
transfer remains exactly that of the independent proposal;
summing the pair contributions gives the target law globally.
Pairs involving a zero-probability label never occur. At p*
every mismatch pair uses a fair conditional source costing
K/2 raw labels per conditional draw, so the aggregate revision
probability is β(K−1)/(K L) and long-walk mean raw cost is
β(K−1)L/2+O_{α,γ,K}(1). Eliminate L. When K=2 the bracket
closes; for K>2 there is a factor K−1 gap. No claim of sharp
multicategory uniform minimax optimality follows.
