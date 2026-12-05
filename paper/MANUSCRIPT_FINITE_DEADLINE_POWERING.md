# Exact Probability Powering Under Deadlines

## Abstract

An opaque sampler can generate draws from an unknown law but cannot
expose their probabilities. We ask how soon it can deliver a block
of independent draws at a different temperature, and how often an
early answer must change when corrected. We characterize the finite
exact-deadline frontier by transport between raw and output counts.
A forced occupancy condition causes discontinuities as the exponent
changes and makes separately optimal checkpoints incompatible. An
always-return first block can satisfy a joint total-variation
contract without relaxing the eventual exact law. Even if first and
final marginals agree at one source, revisions cannot generally
disappear at finite cost: for binary raw-to-powered correction at
fixed exponent α>1, the optimal worst-law excess revision over
total variation is (α−1)²/(4C)+O_α(C⁻²) under expected sample
budget C. On native binary CALM-L, the compiled α=2.75 method
raises full-panel exact delivery within 192 paid draws from 11.5%
to 37.0%, despite no gain in pooled mean wall time. On a separate
panel its first response has p95 4.16 ms versus 9.22 ms when
waiting for exact, while finalizing along the same paid path.

## 1. Introduction

A model that exposes only its sampled labels cannot be tempered by
rescaling logits. Exact single-draw algorithms solve this access
problem, but answering 32 requests independently is not the same as
scheduling one request for 32 IID draws. A shared batch can carry
evidence for many outputs. It can also run out of usable evidence at
a deadline. If the algorithm simply returns the subset that happened
to finish on time, that subset need not have the target law.
For a noninteger exponent no nontrivial finite-budget method
can ensure that its delivered subset is conditionally exact
uniformly on an open set of unknown sources: the ratio of two
finite-tape output probabilities is rational in the source
coordinate, whereas the corresponding powered ratio has a
noninteger order at zero.

We ask which deadlines are attainable, not just which algorithm has
the smallest mean for a single draw. Three contracts are distinct:
**early exact submass**, whose conditional distribution need not be
the target; **an always-return first block**, whose whole-block TV can
be certified; and **the eventual exact final block**, which must have
the IID target law without conditioning on timing. A useful service
can offer the last two together. A user who needs exact samples waits
for the final signal; a consumer that can tolerate a bounded-error
first pass may start sooner. The guarantee does not apply if that
consumer chooses whether to await finalization as a function of the
first block and then mixes the two outputs.

Our main result turns finite deadline design into a transport problem
that is tight over all sample-only exact algorithms, not only a
particular rejection or collision construction. Its converse exposes
what each output must witness on the input tape. Its construction
debits the early output from the exact target and samples the missing
mass. Three consequences guide the design: a closed form at the
earliest possible integral deadline, an exponent phase change even
above that deadline, and one optimization for competing checkpoints.
The same formulation places a certified early approximation and an
exact eventual result on a common frontier. The real experiment tests
this claim as a service primitive, not as a gain in answer accuracy.

## 2. Exact finite-deadline transport

Fix a finite alphabet of size K≥2, an unknown probability vector p,
a computable exponent α>1, and target length m. The algorithm has
only IID labels from p and independent private randomness. The desired
target is qᵢ = pᵢ^α/Z with Z = Σᵢ pᵢ^α, and we require the *ordered*
output to have law q^⊗m. For deadline n, let Pₚ(c) be the raw
multinomial count law of size n and Qₚ(b) the target count law of size
m. Denote by w(c,b) the probability of delivering an output with
count b by n conditional on the padded raw count c.

**Theorem 1 (deadline frontier).** The closure of eventual-exact
deadline subkernels consists of precisely the w satisfying
(1) w≥0 and each row sums to at most one;
(2) w(c,b)=0 whenever some cᵢ<ceil(αbᵢ); and
(3) Σ꜀Pₚ(c)w(c,b)≤Qₚ(b) for each b and every p in the full simplex.
In particular, optimizing a linear deadline objective over such
tables gives a supremum, not necessarily an attainable optimum.
The same family of constraints applies even if the objective is
evaluated only on a specified source band.

*Proof.* On any finite stopped tape with positive private probability
of returning count b, reduce the probability of label i to ε and
retain positive mass for the other observed labels. The tape event
has order ε^{cᵢ}; exact target mass of b is order ε^{αbᵢ}. Positivity
rules out cᵢ<αbᵢ. Now pad stopping paths to n to identify their
probabilities without charging padding as an actual cost. Conditional
on the padded count, input ordering is uniform independently of p.
Thus the projected early probabilities yield a nonnegative
p-independent table with the row constraints. Early output is a
subevent of exact eventual output, proving the column inequalities.

Conversely, use (1−η)w for any η>0 as the count table at n. Deliver
a uniformly shuffled output with count b on success. On failure,
propose an independent exact q^⊗m word. If its count is b, reject it
with probability r_b equal to the used early mass of b divided by
Qₚ(b). This ratio factors into Z^m times a nonnegative finite sum
of coefficients times ∏ᵢpᵢ^{cᵢ−αbᵢ}. Every exponent is nonnegative.
Independent matching and fractional Bernoulli coins implement the
factors. The bound r_b≤1−η allows a linear Bernoulli factory for
the normalized sum, including powers at source endpoints. Iterate
until acceptance. The early law plus the normalized missing law
times the probability of an early miss is exactly q^⊗m. Rational
inner approximations to the table suffice for closure. At fixed
K,n,m,α, the slack repair has uniformly bounded O(1/η) expected
raw cost: rare power-coin costs are weighted by the probability of
proposing the labels that incur them, and the chance of entering
repair cancels the expected renewal multiplier. This existence
construction need not be the fastest deployed repair.

### Ordered checkpoints and exact phase changes

For checkpoints n₁<⋯<nⱼ, use first-delivery kernels W_h indexed
by each stage's prefix count. The row budget at stage j subtracts
each earlier delivery lifted through the hypergeometric law of its
earlier count given the current count. Column debits add across
stages; on a terminal miss, the same slack construction repairs their
sum. These are linear constraints. They let us pursue time-to-first,
early exact delivery and mean paid rows without taking separately
optimized rules and naively chaining them. Those rules can be
incompatible even for a one-bit α=1.5 request at n=2 and n=3.

If n=αm is integral, an eligible output count b must satisfy
cᵢ=αbᵢ for all i. In that case the best possible early mass is
Z^m Pr[αBᵢ is integral for all i], for B~Multinomial(m,q),
and it is attained. At fair p, α=1.5 and m=128, the first
possible three-microbatch deadline has exact delivery at most 2⁻⁶⁵.
Increasing α can also destroy feasible raw-count edges well beyond
the first deadline. At fair p for m=1 and n=4, exact delivery has
optimum 3/4 at α=2, and right limit 5/8. This is a jump in the
best algorithm's delivery probability, not a numerical change in
q alone. See the [general proof and phase statement](
ORAL_FINITE_DEADLINE_TRANSPORT.md) and the [earliest-deadline construction](
ORAL_UNIVERSAL_UNANIMOUS_POWER.md).

**Theorem 2 (when slack can be removed).** For rational α and
algebraic prefix tables, unscaled completion is possible exactly
when each residual column vanishes on a union of closed coordinate
faces of the simplex. A finite late transcript transfers to any
law with a containing support, giving necessity. For sufficiency,
semialgebraic Łojasiewicz yields a power lower bound by the product
of occupied coordinates. A multiparameter Bernoulli factory can
then test the residual column. A race of such coins samples the
normalized residual on a miss. This is existence, not fast repair.
A concrete three-label example is strictly feasible in the
interior but not on one open boundary edge, so an interior-only
test cannot decide attainment. See the [categorical proof and
counterexample](../scripts/a1_fractional/budget_hull/ORAL_FINITE_DEADLINE_TRANSPORT.md#zero-slack-attainment-on-a-finite-categorical-alphabet).

## 3. An always-return first block, then an exact final block

At a provisional deadline n, allocate each raw count row between the
subkernel W for finalizing and a subkernel G for providing a first
block on the remaining paths. Require their row sum to be one. The
first count law is Tₚ(b)=Σ꜀Pₚ(c)[W(c,b)+G(c,b)]. The TV contract
is the linear family Σ_{b∈S}(Tₚ(b)−Qₚ(b))≤δ for every set S and
every p in the promised domain. Because each count is uniformly
ordered, this is whole-word TV, not average marginal TV. If a payload
requires original observations, impose cᵢ≥bᵢ on G as well. Only W
is debited from the exact target.

To make repair feasible convert ηW from final to provisional. The
entire first law is unchanged because W+G is unchanged. The final
law is exact by the repair argument; only the fraction tagged final
by the first deadline can decrease. This delineates the two services:
an honest deadline approximation and exact eventual output. It does
not assume that taking an arbitrary timeout fallback after a miss is
safe. A fallback computed as if the path were unconditional can
change the first law.

For the binary regime α=2.75, m=32, p∈[.33,.67], paid microbatches
are 64 labels. Our compiled three-checkpoint policy uses raw budgets
88, 192 and 256 (charging the first as 128). At fair p its exact
delivery at 192 is at least 16.32%; an independently evaluated
universal exact upper bound is 23.01%. The hybrid first block by 256
has whole-word TV ≤1.382% on the entire source band. The 192-read
two-point contraction lower bound is 2.5805%, so no always-return
algorithm can meet TV≤2.5% with three 64-label batches on that band.
The two-point bound applies to arbitrary randomized algorithms, not
just count-matching approximations. See the [compiled certificate](
ORAL_ALPHA_275_THREE_CHECKPOINT.md).

### Keep provisional edits small, not only their distributional error

Once a provisional count has been returned, a paid continuation can
sometimes reveal a final count kernel independent of that first
count's private coins. Maximal diagonal coupling, followed by
monotone transport of the residual counts, minimizes both revision
probability and expected Hamming edits within every such fiber.
Use one independent rank permutation to realize both uniformly
ordered words. The guarantee is conditional on preserving the
existing first/final count rows and does not charge additional
oracle draws. This changes their coupling, not either marginal
law. Integration over the pinned repair fibers on 48 previously
calibrated CALM development sources predicts a decline from 6.94%
to 2.35% in requests that revise at least one label, with unchanged
paid paths. The certified reduction across the simultaneous source
intervals is 3.02–6.66 points. This integrates an IID model at
separately calibrated laws, not a native test of the new runtime.

A different question asks whether one can make revisions vanish
whenever the two marginal laws agree. Even at a point with zero
TV, differing derivatives require a positive revision probability
at every finite expected sampling budget. For binary raw-to-powered
sampling with fixed α>1, the best worst-law excess revision
over TV under expected budget C is (α−1)²/(4C)+O_α(C⁻²).
Stopped likelihood gives the leading lower bound, and a short
fractional bridge followed by a raw-coin gambler's-ruin correction
attains it. The same method extends to a powered provisional
law q_γ, replacing α−1 by α−γ. A two-layer orbit correction
matches the fair-source information lower bound for an IID word:
the leading cost-times-revision constant is
(α−γ)²(E|2I−m|)²/4 for I~Binomial(m,1/2). This word-budget
optimum is local at the fair law, while the construction's exact
marginals hold globally. It is not a claim about the specific
bounded-TV group implementation. [Revision proofs and
reproducible integration](../scripts/a1_fractional/budget_hull/ORAL_CAUSAL_REVISION_COUPLING.md).

## 4. Native service evaluation

**Provider and units.** CALM-L yields a binary label via the frozen
constrained pre-argmax decoder. The sampler observes only labels.
Independent reference draws on the same prompts classify p for the
evaluator; the sampler cannot route by that p. The timed panels are
disjoint across comparisons, not across arms of a paired comparison. Results use warm native
calls on the same RTX PRO 6000 Blackwell and the same physical burst
geometry within each study. Prefix preparation is outside the warm
measure; intervals are paired at prompt level. Report paid raw
labels, elapsed time and joint-TV certificates separately.

| Frozen comparison | Prompts | Mean paid labels | Warm mean | Takeaway |
|---|---:|---:|---:|---|
| Exact three-stage vs exact serial, confirmed p∈[.33,.67] | 22 | 247.27 vs 294.06 | 4.046 vs 4.746 ms | Wall ratio .853 [ .820, .888 ] |
| Same exact policies, all held-out prompts | 32 | 274.50 vs 276.50 | 4.477 vs 4.465 ms | No confirmed pooled latency win |
| Hybrid first vs fixed-budget approximation | 24 | 224.44 vs 256.00 | 3.618 vs 4.072 ms | Wall ratio .888 [ .863, .914 ] |
| Hybrid final vs exact-only | 24 | 246.89 vs 246.89 | 3.976 vs 3.984 ms | Same final marked word and paid path for all 288 pairs |

![Native exact delivery and hybrid timing on disjoint panels](../scripts/a1_fractional/budget_hull/figures/native_deadline_and_revision.svg)

The full-panel exact result improves deadline delivery even without a
mean win. At 192 paid labels the fraction delivered increases from
44/384 to 142/384, a paired +25.52 points [13.80,36.46]. At 256, it
increases from 234/384 to 337/384, +26.82 points [10.42,42.45]. These
are paid-label thresholds, not wall-clock deadlines.

The hybrid and fixed approximation have similar first-response p95
(4.164 and 4.142 ms). The hybrid reduces first p95 relative to the
exact-only policy (9.224 ms), not relative to the approximation.
Eighteen of 288 requests were still provisional after first response,
and all 18 changed their ordered labels and marked payload on finalization.
The other requests had no first-to-final delay. Thus this particular
implementation did not offer a reusable head start for a consumer
keyed on the entire ordered word. It did improve preview latency.
Revision rate and TV are not the same: TV measures a marginal law,
revision measures the coupling of two outputs.
The hybrid's TV certificate is analytic, not estimated from these
outputs. In the 24-prompt panel, 17 were confirmed inside the band,
two outside and five unresolved. There is no accuracy claim and no
conclusion for arbitrary-vocabulary generation. Native timing and
confidence intervals: [three sealed panels](
colab_pipeline/ORAL_ALPHA275_NATIVE_RESULT.md).

A separate α=1.5 service result shows why concurrency and algorithmic
efficiency should not be conflated. The same exact Global policy goes
from 87.9 to 207.9 completed groups per device-second from concurrency
one to four. Its p95 rises from 11.1 to 23.4 ms. The revised
Multi policy did not reliably beat Global at concurrency four:
throughput ratio 1.052 [ .998, 1.118 ]. Thus admission and paid-row
policy are different levers; the throughput gain is not an algorithm
win against the scalar method at matched concurrency. [Independent
service receipt](../scripts/a1_fractional/budget_hull/colab_pipeline/ORAL_NATIVE_SERVICE_RESULT.md).

### Stronger first-only comparator and the next service contract

We now also have a marked, adaptive first-only control using
checkpoints at 64/128/192/256, and a corresponding Joint90 policy.
Joint90 never changes the existing exact path: if the exact
checkpoint finishes before any provisional word, return that
word; otherwise an independent first-response table can emit a
provisional word on a surviving path. Continuation retains the
exact checkpoint and repair RNG. Across [.33,.67] the registered
table guarantees first-word TV ≤1.165% and ≥90.059% already
final on first response. The mean first bill is lower than the
original 6j hybrid throughout the band, but can exceed the
adaptive first-only control. At p=.33 the means are 203.50 and
134.01; at p=.5 they are 234.06 and 235.81. These are certified
fixed-law calculations. They should not be substituted for an
independent same-device timing experiment.

We can also preserve, separately, the stronger first-only
comparator's **entire first-word law** at zero added final
sample cost by changing its stopping rule. A degree-256
Bernstein transport verifies that the preview remains marked
and its unconditional law is exactly the same for every p.
Requiring the original first stopping law as well is strictly
more expensive: even the sharp shared-quantile price is
positive throughout [.33,.67], although it is at most 4.418
additional paid labels per request in expectation for this
frozen pair. These are different contracts. The new native
comparison tests Joint90, not the law-only or fixed-stopping
construction.

![First-response cost, and label stability on separately calibrated sources](../scripts/a1_fractional/budget_hull/figures/causal_stability_tradeoff.svg)

Against a stronger common-quantile count coupling, the optimal
fiber coupling reduces the chance of a label edit by 1.02–1.91
percentage points over the old calibrated source intervals, at
the same minimal mean Hamming cost. Against independently drawn
count and word it achieves a larger reduction; against a
maximal-diagonal coupling with arbitrary residual transport,
the remaining expected Hamming gain is small. The equivalence
and differences are part of the utility story, not a claim that
permutation changes are always costly.

## 5. Relation to prior work and scope

Exact probability powering at the collision scale and CALM's
sample-only power construction establish meaningful scalar
comparators. This is not the first fractional power sampler.
Bernoulli factories already use Bernstein compatibility under raw
count refinement. Multinomial hypergeometric compatibility for
multiple output types appears explicitly in [Morina, Theorem 3.9
and Remark 3.10](https://wrap.warwick.ac.uk/id/eprint/157145/1/WRAP_Theses_Morina_2021.pdf#page=67).
Repair of a dominated prefix up to slack also follows from general
multiparameter factory existence. A black-box difference-coin
construction makes that completion quantitative, and the
powering-specific occupancy condition gives the phase changes. The contribution is the finite
*powered-word deadline* frontier: the forced occupancy constraints,
target-column debit and exact residual completion characterize the
best service under shared finite checkpoints. The implementation
compares mathematically matched targets; lower latencies are not
inferred from abstract draw complexity.

One external target is [powered Thompson allocation](https://arxiv.org/abs/1710.02174):
q_α allocates a unit according to tempered posterior winner
probability. If only independent winner samples are available, an
exact powered word implements a batch of independent assignments,
conditional on the current history. If the same data already
expose tractable winner probabilities, evaluating them directly
is a necessary comparator. A CPU audit of 18 fixed segments from
[Hillstrom's randomized email data](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0)
used independent Bayesian-bootstrap posterior draws, not a field
experiment with this allocation policy. At α=2.75 the pinned
fixed-256 control's average error for the prelisted quarter-share
shortfall event was 0.018 points; the weak shared plug-in's was
1.322 points. No tested segment had more than a point of error
for the strong fixed-budget control. Thus it validates a concrete
target contract, not a practical revenue benefit or a reason to
allocate traffic using provisional outputs. [Audit and data scope](
hthompson/README.md).

Applications must need powered sample distributions, not merely a
single majority or best-answer decision. Our native service
demonstration is a binary model-backed sampling service. General categorical theorems
do not imply that this particular compiled binary policy wins in
concentrated sources, unconstrained text, or user-level decisions.
A pure approximate policy can copy the entire first-response kernel
and drop repair. We therefore claim a realized speedup over the
frozen fixed-budget control, not a speedup over the optimum when only
an approximate first result is needed. An independently optimized
adaptive approximation gives certified TV ≤1.171% and uses at least
9.41 fewer paid labels for the first response than the old hybrid
in expectation for every p in [.33,.67]. It has not been timed on
the device. The differentiator is the later exact result on the
same request, not a first-only efficiency claim. [Control and
certificate](../scripts/a1_fractional/budget_hull/adaptive_approx_275/README.md).

The finite transport program also does not establish a cheap solver
at growing alphabets, or an efficient zero-slack residual repair.
Those are different limitations than existence and finite-budget
optimality.

### Figure plan

1. **Exact delivery vs paid draws:** show the compiled three-stage
   exact lower curve, universal bound at 192 and the exact
   first-deadline bound. Plot a separate analytic annotation for
   the provable TV threshold at 192/256. Distinguish exact bounds
   from finite held-out results.
2. **One request, two outputs:** paired prompt first/final latency and
   exact vs provisional receipt counts on the separate hybrid test.
   Inset shows the prespecified band and the neutral all-context
   contrast from the exact test. Do not combine the two panels for
   inference.
