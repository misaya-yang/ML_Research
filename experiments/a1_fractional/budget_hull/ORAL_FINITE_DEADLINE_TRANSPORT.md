# Exact finite-budget deadlines reduce to one robust transport problem

We get only IID categorical labels from an unknown law p. Fix a finite
label alphabet with at least two labels, exponent alpha>1, word length m and raw deadline n.
The eventual output must have product law q_alpha^m, where
q_i=p_i^alpha/Z and Z=sum_i p_i^alpha. An early delivery is defined by
stopping by n, not by a conditional fidelity requirement at n.

For raw count c (total n) and target count b (total m), choose an early
subkernel w(c,b). Define P_p(c)=Multinomial(n,p)[c] and
Q_p(b)=Multinomial(m,q_alpha)[b]. The feasible region is

    w(c,b) >= 0;             sum_b w(c,b) <= 1 for every c;
    w(c,b) = 0 if some c_i < ceil(alpha b_i);
    sum_c P_p(c) w(c,b) <= Q_p(b) for every b and every p.

For **every** such table and every 0<eta<1, the table (1−eta)w is the
actual early count subkernel of an eventually exact algorithm.
Conversely, every eventually exact algorithm gives a table satisfying
these constraints. Consequently the supremum of exact on-time
probability equals the linear objective over this compact robust LP.
This holds pointwise, for a fixed mixture of sources, or for worst-law
delivery over any designated evaluation subset by adding a single
minimum-delivery variable. The *constraints* still span all allowed
laws: optimizing an objective at one p does not grant its value
to the runtime. The same table approximates its predicted delivery
curve uniformly on all sources.

## Necessity

Pad any stopped run to n raw labels without charging these fictional
padding draws. The conditional ordering given the count c is uniformly
random and independent of p, and the original algorithm need never
use the padded suffix. Its probability of stopping by n with count b
conditional on this c is precisely w(c,b). An unrestricted exact
algorithm must witness at least ceil(alpha b_i) occurrences of each
output label i on the stopped raw tape: otherwise decreasing p_i to
epsilon would give a finite stopped transcript with probability of too
small an exponent to be a sub-event of the returned word. Padding
does not remove those occurrences. Its early output is a sub-event
of its exact eventual product law, giving the column constraints.

## Sufficiency up to arbitrarily small slack

At runtime read n and run the thinned count table. On an early success,
select distinct original positions of the required labels and uniformly
shuffle. The occupancy restriction guarantees enough observed marks.
Otherwise, continue strictly past the deadline (insert one
fresh raw draw if necessary), and independently propose a complete
exact product word from fresh q draws, and reject a proposal of count b with probability

    r_b(p)
      = (1−eta) Z^m * sum_c [MultinomialCoefficient(n,c) w(c,b)
                    / MultinomialCoefficient(m,b)]
                    * product_i p_i^(c_i−alpha*b_i).

All exponents are nonnegative. On laws with Q_p(b)>0, this is exactly
the early count mass divided by Q_p(b); for Q_p(b)=0 the displayed
continuous factorization still defines a valid bounded probability
and such a proposal is never queried. The column inequalities imply
r_b≤1−eta on the whole simplex by continuity. For rational alpha and
weights every primitive here is available from labels: each Z coin is
a raw label followed by p_i^(alpha−1) acceptance, each nonnegative
power is an integer match followed by a fractional power coin, and a
finite weighted mixture realizes the sum divided by a fixed envelope.
If the envelope exceeds one, apply a known linear Bernoulli factory
wholly in its slack domain; see [Huber's linear construction](https://www.cambridge.org/core/journals/combinatorics-probability-and-computing/article/abs/nearly-optimal-bernoulli-factories-for-linear-functions/0F64C4F2A654F3E899794ABE0A06A270).
A whole proposal is accepted with probability equal to the original
miss probability, at least eta, and its conditional distribution
is the missing exact sublaw. This repairs the unconditional full
word law. Repair need not have good expected or tail cost as eta
shrinks; it proves a deadline supremum, not mean optimality. For a
real-valued mathematical LP optimizer, floor entries downward to
rational values before thinning; the finite table approximates its
delivery arbitrarily closely, preserving the constraints. The same
argument with exact computable-real coins applies to computable real
exponents.

There is a further necessary condition for **attainment without
slack**. If the exact early mass for some count b exhausts Q_p(b) at
a fully supported interior law, but not at another fully supported
law, then the table is not exactly implementable: late output b is
impossible at the first, while any finite late transcript and its
positive private event that outputs b at the second would also occur
at the first. This explains why a linear optimum may be a strict
supremum instead of an attainable optimum. No use is made of
conditioning the timely subset to be exact.

For n=alpha*m, the support is one raw count per eligible b; the
robust LP collapses to the sharp closed form and exact attainable
constructor in [the earliest deadline theorem](ORAL_UNIVERSAL_UNANIMOUS_POWER.md).
For longer budgets, finitely many adversarial p constraints can be
kept in a dual to certify rigorous upper bounds even when finding
a robustly valid primal table is harder.

## It also characterizes a full sequence of paid checkpoints

Fix increasing paid raw budgets n_j and write W_j(c,b) for the
*unconditional* probability of first delivering at j with output count
b given raw count c at j. If c has size n_j, let Hyp(a | c; n_h,n_j)
be its prefix-count law at h<=j. Every stage must respect

    sum_{h<=j} sum_{a,b} W_h(a,b) Hyp(a | c; n_h,n_j) <= 1

for each possible c at that stage, with its own occupancy constraints
on W_h. The target constraint is now
sum_{h,c} P_{p,n_h}(c) W_h(c,b) <= Q_p(b) for every p,b. All
these conditions are linear. Necessity follows by padding and the
exchangeability of raw orders; these first-delivery events are disjoint.
For construction, at stage j conditional on all previous misses and
current total count c, divide W_j(c,b) by the remaining mass
1−sum_{h<j,a,b} W_h(a,b) Hyp(a | c; n_h,n_j).
If this denominator is zero the branch is never needed. This realizes
the desired unconditional W_j. After the final miss use the summed
residual construction above. A common slack factor gives closure, so
this also characterizes weighted deadline curves and restricted expected
paid cost, not just the maximum probability at one cap.

**Independent checkpoint optima can be incompatible.** Take binary,
alpha=1.5, m=1 with deadlines 2 then 3. At deadline 2 the unique
optimum at fair p accepts both unanimous pairs on every occurrence.
Any extension therefore sets v=w(3,1)=1 in its deadline-3 cumulative
table. For output one at deadline 3, the only other possibly nonzero
entry is u=w(2,1), which yields early submass
(3u p^2(1-p)+v p^3). With u=v=1 that submass is majority-of-three,
less than q(p) below .5 and greater above .5: put
(t=\sqrt{p/(1-p)}) and its log-odds comparison reduces to the sign
of ((t-1)^3). Thus any best u with v=1 is strictly smaller than 1,
and its constraint has strict normalized slack on a neighborhood
from p=0 to just above .5. Set v'=1−delta and u'=u+s delta for an
s>1/3 sufficiently close to 1/3. The submass change is
(delta p^2[3s(1-p)-p]), nonpositive past a cutoff just above .5.
Before the cutoff, a small delta fits the strict normalized slack.
The fair-p objective rises by (delta(3s-1)/8>0), without changing
the other output column. So a scheme respecting the best deadline-2
table cannot also attain the deadline-3 optimum. This is a concrete
reason to optimize lifted stage tables jointly.

## Sharpness across the exponent and a finite exact optimization form

Even above the first feasible deadline, timely probability can jump
at an integer exponent. At alpha=2, m=1, n=4 and fair p, two
independent ordered pair attempts attain timely probability 3/4
and can be continued on miss. For every 2<alpha<=3, the same n=4
cannot legally deliver on a balanced raw 2/2 tape: either output
needs three matching occurrences. Hence an unrestricted exact
algorithm delivers at most 10/16=5/8 there. These are uniform-model
exactness statements, not just a polynomial or a specific router.

For rational alpha=a/d, substituting p=t^d/(1+t^d) in the binary
column constraints and clearing positive denominators produces a
finite set of univariate polynomial inequalities on t>=0. Each such
polynomial is nonnegative precisely when it can be written as
s_0(t)+t s_1(t) for sums of squares s_0,s_1 (with degree bounds).
One way to see this is to write the nonnegative even polynomial
E(x²) as a sum of squares of real polynomials, average the squares
under x→−x, and separate the even and odd components. Dividing out
the positive denominators preserves all target constraints, while
the coefficient identities are linear in the kernel weights.
Thus the exact robust problem has a finite semidefinite form; a
numerical SDP is not itself a certified optimum. Early-cutoff
dual certificates can instead use arbitrarily chosen exact rational
root-odds witnesses without relying on any solver's tolerances.

For fixed alphabet and fixed n,m,alpha, slack can moreover give
finite *uniform* expected raw cost O(1/eta) for this construction.
A fractional p_i^r test costs O(1+1/p_i); any noninteger exponent
of a correction factor for label i occurs only when b_i>0, so its
unconditional cost in a q proposal is multiplied by an
O(p_i^(alpha*b_i)) probability. This remains uniformly bounded.
Z trials have the same bounded property because their raw proposal
already has factor p_i. For one proposed count, the linear factory
uses O(1/eta) elementary mixture flips; their expected sample costs
factor from whether each flip has been requested. The chance of
needing any repair is the same as each proposal's acceptance chance,
so the expected renewal multiplier cancels and introduces no extra
1/eta factor. This is an existence-rate bound at fixed problem size;
it does not claim an economical repair relative to the compiled
finite-table schemes.

## Complete exact attainment criterion for binary, and the exponent phase diagram

For a computable feasible binary table, the unscaled table is
completable if and only if each residual column is either identically
zero or strictly positive on the full-support interior. Necessity is
the shared-transcript-support argument above. For sufficiency, the
residual-acceptance coin A_b=1−r_b (unscaled) extends by the
nonnegative-exponent expression. Handle constant columns directly.
Every other column has 0<A_b<1 in the interior. At each endpoint its
two tails, A_b and 1−A_b, are finite sums of a nonnegative real power
times functions analytic in the endpoint distance; group exponents
modulo integers. Any nonzero such sum has a first nonzero finite
power term. Thus both tails are lower-bounded by a positive
multiple of a fixed endpoint-distance power. Apply the Keane–O'Brien Bernoulli factory criterion on the
**closed** input interval, with private coins (the polynomial lower
bound vanishes at the two endpoints). The same runtime is used at
deterministic inputs, not an oracle test for p=0 or p=1. If the early
route is certain there, no residual is requested; otherwise its sole
supported proposal has strictly positive residual acceptance.
See [Jacob and Thiery, §3](https://arxiv.org/pdf/1309.6473#page=12)
for the closed-domain formulation. This is existence, not a
uniform mean bound at zero slack.

In particular the supremum need not be attained even above the
first feasible time. For alpha in (1,2), m=1 and n=3, output-one
early mass is 3u p²(1−p)+v p³. If there is no interior binding
and v<1, normalized endpoint limits 0 and v leave room to increase
v. If there is no interior binding and v=1, then u<1 (full
majority fails close to p=1), and the endpoint expansion
1−3(1−u)(1−p)+o(1−p) for the normalized column leaves room to
increase u modestly. Thus a maximizing column must have a
nonconstant interior saturation. This forbids unscaled completion.

The bounded-resource optimum is left-continuous as a function of
alpha. Its right limit at alpha_0 is exactly the same robust LP at
alpha_0 but with all occupancy edges that disappear immediately to
the right deleted: (c_i=\alpha_0 b_i) for an i with (b_i>0).
For a left perturbation, the smaller exponent only decreases the
nonnegative input-power terms in the normalized correction factor;
a uniform scale for the ratio of the two Z powers preserves
feasibility and tends to one. For a right perturbation, all changing
exponents in the surviving edges stay bounded away from zero,
so the normalized factors are jointly uniformly continuous over
the closed simplex and again a vanishing scale is enough. Compactness
and the original unnormalized continuous column inequalities give
the matching upper limits. The argument also permits any fixed
linear objective on multi-stage delivery. Potential discontinuities
are therefore only at the finite rational list c_i/b_i, not
exclusively where the first attainable budget changes.

For the fair binary n=4,m=1 example, alpha=2 actually has exact
optimum 3/4: the raw 2/2 count can accept each label with probability
at most 1/6 (decrease that label's mass to zero), and the two-pair
algorithm saturates all allowed entries. Deleting these two 2/2
entries is itself feasible at alpha=2, so the right limit is
exactly 5/8. Neither side is at its first possible deadline.

## Exact early delivery and always-return approximation share one frontier

At deadline n add W(c,b) for results that already finalize exactly
and G(c,b) for a **provisional** result returned on all other paths.
Keep the exact constraints on W. Impose nonnegative G and the
row equality sum_b [W(c,b)+G(c,b)]=1. If provisional payloads
must be original marks, also forbid G(c,b) when c_i<b_i;
there is no alpha-times occupancy requirement for a provisional word.
Define T_p(b)=sum_c P_p(c)[W(c,b)+G(c,b)]. Require

    sum_{b in S} [T_p(b) - Q_p(b)] <= delta

for every output-count subset S and every admissible p. These are
linear, and exactly encode count TV≤delta. For ordered words,
summarize both candidate and target by count (contraction), then
uniformly shuffle conditionally on each count. The resulting
ordered laws have exactly the same TV as their count laws.
Ultimately the repair returns an exact final word, not an edit
promised to be small in any chosen sequence metric.

This yields sharp closure for the *joint* performance of a
deadline-provisional response and an exactly finalizing early route.
In particular, slack to ensure eventual exact repair does **not**
cost any extra deadline TV or delivery: replace
(W\) by ((1-\eta)W) and (G\) by (G+\eta W). The total
deadline law T_p is literally unchanged, while the fraction tagged
as already final loses at most eta. The expected recovery multiplier
is the one in the slack construction above. The p-blind binary
skew approximation and exact early factories are instances of
the two margins of this framework; a practical mixed implementation
must also demonstrate useful timing under the same budget.

The guarantee concerns finalizing all calls on the provisional
branch, or an independent sampling of calls with the same law.
It does not guarantee an exact population after a user observes
the provisional words and selectively requests fixes.

## Prior art: what is old and what the finite result adds

[Nacu and Peres, Proposition 3 and §§2–3](https://arxiv.org/pdf/math/0309222)
already use Bernstein stopping envelopes and their hypergeometric
compatibility. We do not claim the prefix-count projection or
degree elevation as new. Their problem is existence of a coin
simulation and tail control from compatible approximations. The
finite result here specifies all admissible timely **group-count**
subkernels for powering, proves the necessary occupancy from rare-label
transcripts, and completes any feasible thinned finite prefix with
an independent rejection repair. This supplies exact finite optimum
values/phase changes and joint provisional-versus-final budgets,
without asserting the repair optimizes its asymptotic tail.

[Taylor, Theorem 1.1](https://arxiv.org/html/2610.38964v1)
relates uniform asymptotic tail rates to polynomial approximation for
a bounded-interior scalar output. Our claim is finite, vector-valued,
and allows the powered probabilities to hit faces; it should not be
presented as a new generic equivalence between Bernoulli factories
and polynomial approximation. [CALM §5.1](https://arxiv.org/abs/2510.27688)
already gives exact temperature sampling with label-only inputs.
Novelty relative to these works should be assessed on the full
finite operational frontier and the certified paired real results,
not on having a fractional power primitive.

## Zero-slack attainment on a finite categorical alphabet

For rational α and algebraic table entries, unscaled completion is
possible if and only if each residual column
D_b(p)=Q_p(b)−Σ_{h,c}P_{p,n_h}(c)W_h(c,b)
has a zero set which is a union of closed coordinate faces of the
simplex (the empty union is permitted). In other words, if D_b is
positive at one law supported on S, it must be positive at every law
whose support contains S, including the rest of the relative
interior of S itself. This sharpens the binary criterion. It applies to
one or multiple checkpoints and does not claim finite expected
repair cost at zero slack.

Necessity: D_b is the probability of a finite late path with output
count b. If this probability is positive at a source supported on
S, there is a finite raw tape using only labels from S on which a
positive set of private outcomes yields a late b. That same raw
tape and private event have positive probability at any law whose
support contains S.

Sufficiency: D_b is continuous semialgebraic on the compact simplex
for rational α. When D_b is positive on a face with support S,
g_S(p)=∏_{i∈S} p_i vanishes on {D_b=0}. The compact
[semialgebraic Łojasiewicz inequality](https://www.mat.ucm.es/~josefer/otros/conm1.pdf)
gives D_b(p)≥c_S g_S(p)^L for some integer L and c_S>0. For
each open cube face intersecting such simplex support S, its
face-indicator monomial in Paes Leme and Schneider is at most g_S:
it includes p_i for every i∈S, and all extra factors are ≤1.
Take the largest exponent and smallest positive constant across
the finitely many faces. Apply
[Paes Leme and Schneider, Theorem 5.2](https://arxiv.org/pdf/2202.07216#page=13)
to D_b/2 on the simplex; its complement is at least 1/2.
Each independent coordinate coin is generated by a fresh
categorical draw and an equality check. After a miss, race these
coins by choosing output count b uniformly and testing its coin
until one succeeds. Freshness gives conditional law D_b/ΣD_b,
and multiplying by the original miss probability ΣD_b gives
exactly the missing mass. If ΣD_b=0, a miss is impossible. For
marked outputs, fetch distinct fresh occurrences after choosing
b, then uniformly permute; this terminates almost surely because
D_b>0 implies Q_p(b)>0 and hence positive probability for every
required label. For rational α and algebraic weights this is effective, not merely
an existence assertion. In the factory proof, each approximating
coin uses an empirical grid, a subset defining the rejection
condition, and an accepting subset. Its probability is a rational
function of the coordinates on the compact domain. Enumerate those
finite grids and subsets; require a positive conditioning
denominator and verify the uniform recursive lower bounds for the
coin and its complement by real-closed-field quantifier elimination.
The cited existence proof ensures the search succeeds at every
stage. Semialgebraicity is preserved by the update. This is a
computable algorithm, not an efficient solver or a mean bound.

The same support criterion holds as mathematical existence for fixed
real α and real weights in the idealized factory model.
[The real field with all power functions](https://www.sciencedirect.com/science/article/pii/0168007294900485)
is polynomially bounded. For each active S, define h(t) as the
minimum of D_b over g_S≥t. It is positive for small t>0, and
definable in that expansion, so 1/h(1/x) is bounded by a power
for large x. This gives the same face inequality and the same
existence argument. It does not give a uniform compiler from
arbitrary computable-real descriptions, where exact saturation
comparisons may be undecidable.

**Why checking only the full simplex interior is insufficient.**
Take α=17/10, m=3, n=6 on three labels, with b=(1,2,0) and
c=(2,4,0). Allow just w(c,b)=1/(5 max H), where
H(p)=(Σ p_i^α)^3 p_1^.3 p_2^.6. The ratio of delivered to target
mass in this column is H/max H; occupancy holds and at p=(.1,.9,0),
H≥.9^{5.7}·.1^{.3}>.2, so w<1. Whenever p_1p_2p_3>0, moving
p_3 to the first coordinate strictly increases H. On p_3=0,
H vanishes at both vertices and is positive and nonconstant on the
open edge. It thus attains its global maximum at an interior point
of that edge. The residual is strictly positive on the full
simplex interior but vanishes at that boundary maximizer and is
positive at other laws on the same open edge. No unscaled
completion exists. The maximizing value is algebraic, so this
example fits the effective statement.

### A quantitative price for approaching a nonattained optimum

Let a feasible unscaled prefix saturate a column at q while a law
r with support contained in q has positive residual h for that
same column. For any exact completion of the (1−η)-thinned prefix,
consider the event L that it first finalizes after the last
registered deadline with this count. Its probability is at least
h under r, and exactly ηQ_q(b) under q. When Q_q(b)>0, stopped
likelihood and binary data processing give

    E_r[N] KL(r||q) >= h log(1/(η Q_q(b))) − log 2.

This also yields a tail, not just a mean: with
Λ=max_{i:r_i>0} r_i/q_i >1, finite tapes of length ≤t have
likelihood ratio ≤Λ^t. Hence
P_r(N>t)≥h−Λ^t ηQ_q(b).
For fixed such r and q, a positive fraction must have Ω(log(1/η))
latency. The finite alphabet constructive O(1/η) upper need not be
sharp; the lower is enough to show that exact repair cannot in
general remain uniformly cheap as an incompatible optimum is
approached. The three-label open-edge obstruction above is one
explicit example. This comparison uses no conditioning of
delivered outputs on timing.

### Black-box finite-prefix completion in O(1/η)

Related Bernoulli-race and trigger-cost cancellation techniques
appear in [Paes Leme and Niazadeh, §4.1](https://arxiv.org/html/2611.17223v1#S4.SS1).
The slack mechanism is not specific to powering. Suppose a finite
bounded prefix of at most n draws has early output mass v_b and
there is an exact sampler for a finite target with output mass
u_b≥v_b and mean raw cost C_Q(p). Write B for the number of
possible output categories. One can implement a coin of mean
[u_b−(1−η)v_b]/2 with expected cost O((n+C_Q(p))/η).

To do so, choose one of two event types uniformly: run the
target and test whether its output is b, or run the prefix and
test whether it returned b early. A miss immediately returns
zero. On a hit, use independent repetitions of this same mixed
experiment, each run until another hit, to provide coins of
mean r=v_b/(u_b+v_b): check whether the successful type
was the prefix. The first hit probability is (u_b+v_b)/2. The
ratio r≤1/2 lets the linear factory produce a (2−η)r coin with
gap at least η/2; return its complement. If u_b+v_b=0, the
ratio is never queried. Mean duration of every new hit is
O((n+C_Q(p))/(u_b+v_b)) by Wald's identity for independent
cost/outcome trials; activation by the first hit cancels the
denominator. Correlation between success and duration inside a
trial does not affect that identity.

Use the given prefix thinned by 1−η. On a miss, choose a
category uniformly and race the residual coin above. Consume a fresh raw draw before
racing if the continuation could otherwise stop at the last
registered deadline without a call. The geometric mean multiplier cancels the probability of entering
repair, as the race's per-try success probability equals the
original miss probability divided by 2B. Total unconditional
cost is at most n+O(B(n+C_Q(p))/η), without knowledge of p.
Categorical marks may be gathered after choosing b; for powered
multinomial output the expected extra draws, averaged over
late-output mass, are bounded by
m Σ_i q_i/p_i ≤ mK (zero-over-zero terms omitted),
by nonnegative covariance of p_i and p_i^{α−1} under a uniformly
random label. This holds for every α>1. This generic construction may be expensive when B
is large, so it does not replace the pinned finite compiler.

The 1/η exponent is necessary for general promised-domain
completion. Let p range over [0,1/2] and let the exact target be
a fair bit. The one-draw prefix returns 1 iff its raw draw is 1.
Its early mass p never exceeds 1/2. With (1−η) thinning, the
late output-one event has law h(p)=1/2−(1−η)p. At p=1/2,
h=η/2 but its inward derivative has magnitude 1−η. Contract
stopped-transcript KL to this late event and take the comparison
p'=1/2−ε with ε↓0. Every exact completion obeys

    E_{1/2} N >= (1−η)^2 / [2η(1−η/2)].

Indeed, the source Bernoulli KL is 2ε²+o(ε²) and the event
Bernoulli KL is (1−η)^2 ε²/[2h(1−h)]+o(ε²).
Thus Θ(1/η) is the correct general rate at fixed problem size.
This example uses a one-sided parameter promise, not an
unrestricted categorical powering problem; the unrestricted
escort example above only forces logarithmic growth.

### Solved two-deadline Pareto curve

A single fair-source example makes the cost of separately optimizing
deadlines explicit. Let α=3/2, m=1, with an unknown binary p for
validity, and optimize delivery at fair p at raw budgets 2 and 3.
Symmetrizing input/output labels is without loss at the fair law.
At the first deadline, accept a unanimous pair with probability
x∈[0,1], for delivery x/2. At the second, let u,v be the
*cumulative* probability of output one on counts 2,3; compatibility
requires u≥x/3 and v≥x. The output-zero probabilities are their
reflections. For t=√(p/(1−p)), the column inequality is

    a + d t^2 >= F(t), F(t)=(t−1)^3/[t(1+t^3)],
    a=3(1−u), d=1−v.

Only t>1 can bind. For fixed d the least feasible a is
max(0,sup_{t≥1}[F(t)−d t²]). The fair delivery at 3 is
1−(a+d)/4. Put d₀=max_{t≥1}F(t)/t². For d<d₀, increasing d
lowers a+d because an active t>1 has slope less than −1.
Past d₀ it only increases a+d, so the optimum is
d=min(1−x,d₀). The lower compatibility bound for u is never
active: a≤max F≈0.10393 gives u>0.965.

The unique root t>1 of t⁴−2t³−1=0 maximizes F(t)/t² and gives
d₀≈.0140069795. The corresponding jointly compatible fair
delivery pair is (.4929965103, .9964982551). Requiring the best
first delivery, exactly .5, instead gives d=0 and fair three-draw
supremum .9740192801, where max F is at the root t>1 of
t⁴−4t³−2t−1=0. Hence giving up 0.70 points of first-deadline
delivery can recover 2.25 points at the second. Arbitrarily
decreasing u makes the residual positive in the interior without
moving x, so completion can approach the displayed frontier
arbitrarily closely at the fixed early delivery. These numbers
describe sharp suprema, not jointly attained unconditional laws
at every boundary of the curve.

### Why a fixed calibration catalogue can understate repair cost

Suppose instead the unknown law is promised to be one of K distinct
*known* alternatives, with all target category masses ≥q_min>0
on their common target support. The η-thinned prefix on each law
p_i leaves a normalized residual row Z_i with every entry at
least ηq_min. Classify the alternative from R fresh draws by
maximum likelihood. Let C be the classifier's known confusion
matrix. For ρ=max_{i≠j} Σ_x sqrt(p_i(x)p_j(x))<1, a union bound
on pairwise likelihood tests gives each row error at most
(K−1)ρ^R. Thus ||I−C||_∞≤2(K−1)ρ^R; Neumann inversion bounds the
entrywise change from Z to C⁻¹Z by
2(K−1)ρ^R / [1−2(K−1)ρ^R]. For R large enough that this is
at most ηq_min, C⁻¹Z is nonnegative with unit row sums. On a
miss, classify then sample the corresponding C⁻¹Z row. The
conditional output law is exactly Z_i; no correct-classification
assumption or asymptotic approximation enters the final law.
For algebraic alternatives and tables all rows are computable.
The additional deterministic label cap is
O(log(K/(ηq_min))/(-log ρ)); any supported saturation contact as
above forces a matching logarithm for that fixed catalogue.

Continuum hard caps can be very different. Let an arbitrary
binary p∈[0,1] be unknown and target a fair bit. The early prefix
outputs one at raw budget 2 if its two labels differ, thinned
by 1−η. Under a deterministic final cap N>2 the unique
Bernstein coefficients of late-one mass are
(g_j=1/2−2(1−η)j(N−j)/[N(N−1)]).
They must be nonnegative; conversely, on an early miss with
final count j return one with probability (g_j/(g_j+1/2)).
Hence the exact finite-cap condition is η≥1/N for even N and
η≥1/(N+1) for odd N. For η=.01 first feasible cap is 99.
These examples concern a generic exact bounded prefix, not a
claim that every powered sampler needs these rates.

### Conditional exactness by a hard deadline is impossible for noninteger powers

The early submass in the transport theorem cannot in general be
called an exact distribution conditional on delivery. In fact, on
a finite categorical alphabet of size at least two and with
noninteger α, **no nontrivial sample-only sampler can have a
finite deterministic raw deadline and a conditional-on-delivery
exact powered-word law on an open family of sources**. The sampler
may abstain with an unknown p-dependent probability.

To see this, each event "by n, deliver count b" has a polynomial
probability in p of degree at most n, by padding the input tape.
On a nonzero-delivery interior law, choose b₀=m times label j and
b₁=one label i plus m−1 label j. Both events have positive
probability, and conditional exactness would give the ratio
(m(p_i/p_j)^α), since their shared unknown delivery probability
and normalization cancel. Vary p_i=t and keep conditional
proportions of all other labels fixed. Both event probabilities
are now univariate nonnegative polynomials, and their ratio,
initially prescribed on an open subinterval, extends there by
analytic identity to 0<t<1 after cross multiplication. As
t→0, a ratio of nonzero polynomials vanishes or diverges only
at an integer order (including order zero). The required ratio
has noninteger order α, a contradiction.

For integer k, in contrast, exact conditional acceptance is
possible beginning at n=km: draw m disjoint blocks of k,
accept just when each block is unanimous, and use each
block's label. The conditional product law is q_k^⊗m
and acceptance probability is Z_k^m. With an unrestricted
unknown simplex, forced occupancy rules out any delivery
before km. For binary p the positive success polynomial
of any conditionally exact scheme necessarily factors as
Z_k^m B(p) with B polynomial of degree at most n−km:
the all-zero and all-one early output masses, after cancellation
of respective relatively prime (1−p)^{km} and p^{km}, must
share B. The same polynomial ratio obstruction applies to a
fixed finite-budget first response with zero error, but not
to a data-dependent unbounded repair.
