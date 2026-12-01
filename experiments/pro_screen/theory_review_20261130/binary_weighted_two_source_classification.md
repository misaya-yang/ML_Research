# Two binary sources, exponents (1,1): exact attainment classification

Let two arbitrary Bernoulli biases be available only via independent
draws of prices c_H≥c_L>0. Require one output with odds the product of
the source odds, exactly for every interior bias pair. Let C be the fair
total oracle cost and A=√c_H+√c_L. Then inf E C is A² if and only if
√(c_H/c_L) is an integer. In that case the infimum is attained by an
exact excursion construction. Otherwise the infimum strictly exceeds
A². No explicit optimal value away from integer ratios is claimed.

## Exact score identity under finite expected cost

Let Y=±1 denote output, D_j the terminal signed query count of source j,
and T the total number of draws. Under fair, the stopped martingales
have E D_j²=E N_j and E D_H D_L=0 since only one moves per step.
Finite E C implies L² convergence of the stopped increments.
We prove E[Y D_j]=1 without imposing any exponential moment.

Tilt only source j from probability 1/2 to (1+θ)/2. Exactness gives
mean output θ. Let the hybrid use the tilted source only for the first
n queries (total count), then run the fair experiment thereafter.
Its derivative for mean Y at θ=0 is E[Y D_j(T∧n)], by the bounded
prefix likelihood polynomial. Conditional tail KL from hybrid to
fully tilted is at most const·θ² times its expected post-n length:
each continued query either contributes no KL or the fair-to-tilted
Bernoulli KL. The hybrid's finite prefix density against base is
≤(1+|θ|)^n, and after it the hybrid uses the base laws. Thus the KL
bound holds with post-n length upper bounded by
(1+|θ|)^n E_fair[(T−n)_+]. Pinsker bounds the difference of mean outputs
by O(|θ|(1+|θ|)^(n/2)√E_fair[(T−n)_+]). Divide by |θ|, first let θ→0
at fixed n, then let n→∞ using finite mean and L² convergence.
This gives both score identities, and with W=Σ√c_j D_j,
  E C − A² = E(W−AY)².

## Noninteger ratios cannot give the equality martingale

For irrational √(c_H/c_L), W=AY forces D_H=D_L=Y by integer
linear independence. This contradicts E D_H D_L=0.

For rational weights rescale to coprime positive integers a≥b, put
H=a+b, and suppose b>1. Then a>b. Terminal score must be HY,
so each reachable prefix score w is its conditional expectation and
lies in [−H,H]. At ±H the process must stop; any next fair step
would have a branch outside. All a<|w|<H are dead too, because
both possible action sizes exceed the distance to the nearer boundary.
A heavy step is possible only from 0, b, or −b: if |w|>b it would
overshoot, while for 0<|w|<b its same-sign successor is dead.
After the first heavy step the score is nonzero mod b by coprimality,
and all light moves preserve that residue. Thus there is at most one
heavy step.

Every finite stopped prefix that exports + must include a heavy head:
hold the light bias fixed in (0,1), let the heavy head probability
tend to 0, and compare positive prefix mass to the vanishing exact
target. Analogously output − requires a heavy tail. Both are closed
finite-prefix constraints, and imply the first heavy outcome
determines Y. After that step the score must already be the corresponding
±H as a conditional expectation of the terminal value. Starting a
fair heavy move at w, this requires w+a=H and w−a=−H simultaneously,
which is impossible for b>0. This proves nonattainment. For b=1
including equal prices, the excursion construction gives exact
attainment for every integer a.

## The infimum is strict even without a uniform exponential moment

Otherwise take a sequence with E C→A². Express its conditioned next
query/output probabilities on finite histories (for Bernoulli
likelihoods the auxiliary seed conditional given a fixed history does
not depend on the parameters). Take a diagonal limit in finite
decision simplices. A bound on the fair E C implies uniform tails
O(1/n) for survival over n queries. Thus the limit stops at fair,
finite-prefix witness requirements persist, and Fatou gives E C≤A².
For both score identities, truncated terminal contributions up to
depth n converge by finite-dimensional convergence; their tail
errors are at most (E D_j²)^1/2 P(T>n)^1/2, uniformly over approximants
and the limit. Consequently the limiting policy still has E[Y D_j]=1,
and the equality identity and contradictions apply. Global exactness
of the limiting policy is not assumed.

## Moment–mean equivalence and complete two-source moment classification

The equivalence below is stated in the small-angle regime. For the
mean-to-moment implication at every S<π/2 and the conditional runtime
identity, see [conditional runtime](binary_weighted_conditional_runtime.md).

For fixed original prices c_j>0 and λ>0 write φ_j=arccos(exp(−λc_j)),
S=Σ_j α_j φ_j, and W_n=Σ_j φ_j D_j(n∧T), where D_j is the signed
count at source j. Let U=2s−r when the r exactly IID binary outputs
contain s heads. In the region rS<π/2, the following are equivalent for
the same globally exact sampler with finite auxiliary mean at fair
input (automatic in either equality claim):

1. E exp(λC)=sec(S)^r at the original charged cost C.
2. E[Σ_j φ_j² N_j]=rS² at the auxiliary prices φ_j².
3. W_T=S U almost surely, without reduction modulo 2π.

(1 → 3). At fair, M_n=exp(λC_{n∧T}+iW_n) is a martingale because the
conditional multiplier for any selected source has mean
exp(λc_j)cos(φ_j)=1. Under (1) the integrable exp(λC) dominates |M_n|,
so M_n=E[M_T | F_n]. The zero complex-moment deficit gives
W_T=S U modulo 2π. The rays of M_T lie in the convex sector
[−rS,rS] contained strictly in the right half-plane. Each conditional
expectation lies there too and is nonzero. Therefore W_n is in the
union of the real intervals [−rS+2πk,rS+2πk]. It starts at zero:
jumps φ_j<π/2 cannot cross the excluded gaps of length 2π−2rS>π.
The angles never leave the central interval and (3) follows.

(2 ↔ 3). At finite auxiliary mean cost, orthogonality implies
E W_T²=E[Σ_j φ_j² N_j]. A sole tilt of source j gives exact expected
output imbalance with derivative rα_j at fair. The bounded-prefix
hybrid and KL tail argument above gives E[D_j U]=rα_j with finite mean
alone (|U|≤r), and E U²=r. Thus the cost excess is exactly
E[(W_T−S U)²]. The finite-mean condition in (3) ensures that a bounded
terminal value by itself is not mistaken for uniform integrability of
the entire stopped process.

(3 → 1). Since W_n is then the stopped square-integrable martingale with
terminal W_T, optional conditioning gives |W_n|≤rS. At each bounded
query n, E Re M_n=1 and hence E exp(λ C_{n∧T})≤1/cos(rS).
By monotone convergence the terminal moment is finite. The exact
complex-moment deficit now vanishes (the integrable cost moment just
established dominates continuation along the straight complex lens).

For α=(1,1), r=1 this covers the entire finite-curve region S<π/2.
Since the auxiliary square-root price ratio is φ_H/φ_L, equality is
attainable iff max_j φ_j/min_j φ_j is an integer. The noninteger case
has a strict gap even at the infimum: a minimizing moment sequence
would limit to an equality policy at fair by finite-prefix
compactness, with the exponential domination sufficient to pass the
complex deficit identity to the limit through nonnegative truncation
(or apply Fatou to its nonnegative cost-weighted deficits). The
finite-prefix witnesses still hold and the cone then forces the
unwrapped equality forbidden by the two-source classification.
The integer case uses the existing excursion construction.

For arbitrary m, (2) implies commensurability of all angles. With
Z=D−α U, the second-moment matrix is diag(E N_j)−rααᵀ and has rank
m−1: each diagonal entry E N_j is positive, subtracting rank one
drops at most one rank, and φ is a nonzero kernel vector. Therefore
the integer kernel {z ∈ Z^m: φ·z=0} spans at least m−1 real
dimensions. Its real span has dimension m−dim_Q span_Q{φ_j} by
expanding in a rational basis, so the rational dimension must be one.
Commensurability is not sufficient (the two-source 3:2 example).
For r>1 and rS≥π/2 this cone argument does not classify equality;
the original lower curve still applies if S<π/2.

Related: [exact excursions](binary_weighted_excursions.md) and
[complex-moment method](binary_weighted_moment_attainment.md).
