# Weighted fair powering: exact excursions and a finite-state obstruction

## An exact composition beyond exponent divisors

Suppose a binary sampler H has odds O_H and is exact on its entire
legal input domain. To incorporate a new Bernoulli source of odds O
with exponent a≥1, sample the sign from H. From integer x≥1 run
a walk on [0,x+a] with new source head moving up for sign +, and
down for sign −. On upper exit, return the sign; on lower exit,
restart the whole trial with fresh draws.

For R=1/O, the upper exit probability for sign + is
u=(1−R^x)/(1−R^(x+a)), with its continuous fair value x/(x+a).
Replacing R by its reciprocal gives R^a u. The accepted sign
therefore has odds O_H O^a, regardless of x. Interior success
probability is positive. For bias endpoints take continuous
gambler's ruin limits (the new coin deterministic); if the overall
monomial denominator is positive, there is a matching sign with
positive probability and all trials terminate almost surely.
At fair inputs reflection gives independence of the whole cost
and exported sign, for recursive use.

For fixed λ let φ_j=arccos(exp(−λc_j)). If the processed sampler
attains moment sec G (G=Σ_processed α_j φ_j) and its fair cost
is independent of its sign, choose x=G/φ_new if this is an integer.
Write φ=φ_new, S=G+aφ<π/2. At fair the new segment's weighted
upper/lower exit masses are sin G/sin S and sin(aφ)/sin S. This
follows from the two-boundary value recurrence
v_i=exp(λc)(v_(i−1)+v_(i+1))/2 and the sine solutions. The
incoming moment sec G multiplies each mass. The restart ratio
is <1 since cos G sin S−sin(aφ)=sin G cos S>0. Summing gives
sec S. In particular, α=(1,1) admits angles (kφ,φ) for any
integer k≥1 with (k+1)φ<π/2. Start at x=k after the expensive
sign and then use only the cheap walk for the trial remainder.

For mean cost replace φ_j by √c_j in the integer condition.
If the incoming cost is G² and x=G/√c, the new fair walk mean
duration is x a, and its success probability is x/(x+a).
Dividing the per-trial expected total cost by this probability
gives (G+a√c)², attains the information lower bound. In particular
(α_1,α_2)=(1,1), (c_1,c_2)=(k²,1) cost exactly (k+1)² per output
at fair. Repeat independently for r IID outputs. Positive-moment
and mean scale conditions are distinct.

## A commensurate strict-gap example

Take α=(1,1), r=1, angles (3θ,2θ) with 0<5θ<π/2 and θ/π
irrational. Equality in the weighted moment curve forces terminal
integer score W=3D_1+2D_2 to be +5 for output + and −5 for −.
At fair, bounded expected cost and the closed martingale imply
W at every prefix is the conditional expectation of terminal
W, so |W|≤5, and it must stop at the endpoints. States ±4 are
impossible since both actions would have a branch leaving the
range. At ±1 and ±3 only light moves are viable, and at ±2 only
heavy moves are viable. If the first action is heavy, a tail
then four light heads goes −3,−1,1,3,5. If light, take a head,
then heavy tail, then three light heads, going 2,−1,1,3,5.
Both paths export + without a heavy head. That is forbidden
for globally exact algorithms by sending the heavy bias to
zero with the light bias fixed (positive finite prefix weight,
vanishing target). Randomized first choices do not help.

The lower curve is strictly separated from the global infimum:
a sequence with bounded fair moment admits a subsequence of
finite-history policies converging coordinatewise. In a common
small real box about fair the uniformly bounded fair moment
gives exponential tail and hence local exactness of the limit.
Fair cost moment is lower semicontinuous. Crucially the prohibition
on finite output transcripts without a required head/tail is a
zero-weight finite-prefix condition inherited by the limit; full
global termination of the limit is not needed. The preceding
contradiction therefore rules out equality along the sequence.

## Finite safety test for other rational ratios (necessity only)

For one output with exponent vector α and angles w_j θ, w_j
positive integers and θ/π irrational, put H=Σ_j α_j w_j.
A necessary condition for global attainment can be decided on
finite states (score, clipped head counts, clipped tail counts).
Clip both counts for source j at α_j. Start all zero. Only
states with score in [−H,H] are allowed, and at +H (−H) all
clipped head (tail) counts must be complete. An output word at
that endpoint is forced. Repeatedly remove every internal
state for which there is no action j with both successor states
still present. This monotone deletion computes the greatest
safe set; a history-dependent, randomized rule cannot survive
a finite deleted continuation with probability one. To see
the required endpoint witness counts, vary just one bias toward
zero or one and compare the order of each nonnegative finite
stopped-prefix contribution against the monomial output.

Exact enumeration with α=(1,1) over all 630 integer pairs
1≤b<a≤36 finds the initial state safe exactly when b divides a.
This is a bounded finite check, not a theorem of nondivisibility
for all ratios. Being safe is not in general sufficient for the
desired laws as functions of all biases. Integer divisibility
is sufficient here by the excursion construction. The 3:2
counterexample above has a direct unbounded proof for the case,
independent of the enumeration.
