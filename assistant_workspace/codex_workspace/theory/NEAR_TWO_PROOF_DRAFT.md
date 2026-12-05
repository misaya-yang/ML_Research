# Exact near-square powering with collision-scale crossover

**Internal proof and independent construction check; no priority claim yet.**
Given only IID equality-access labels from an arbitrary unknown countable
law p, and computable 0<d<1, there is a universal sampler for
q_(2-d) proportional to p^(2-d) with expected raw cost
Theta(sqrt(K)+dK) on every K-way uniform law. Absolute constants in the
scaling do not depend on d or K. The upper bound does not need to know K.
Use standard free private random bits; nonuniform expected costs can be
infinite even though the algorithm terminates almost surely. K≥2.

## Exact round at any fixed B≥1
Augment p by a new sentinel with unnormalized mass B^(-1/2), leaving
real labels' unnormalized weights p_i. Apply an exact square sampler to
this augmented distribution. A real label i has probability
p_i²/(Z_2+1/B), and sentinel has probability (1/B)/(Z_2+1/B).
Creating sentinel samples draws no original labels.

* Real i: draw t=B U^(1/d), with U uniform on (0,1). Attach fresh
  rate-one exponential interarrival times to original IID labels.
  Accept i if no i arrival occurs up to t, and reject immediately on
  the first i. One can stop without generating the label of the
  first arrival past t.
* Sentinel: on an independent coin of probability d, draw i from p;
  use a fresh marked rate-one stream to get the first arrival S of i.
  Accept i if S≥B, with conditional probability (S/B)^(d-1).
  Otherwise decline the round. An optional survival/Pareto cutoff
  implements the same coin with early rejection.

Thinning gives an Exp(p_i) arrival law. The unnormalized real-arm
mass for i is d B^(-d) p_i² times integral from 0 to B of
t^(d-1) e^(-p_i t) dt. In the sentinel arm the factor
(1/B)*d*p_i (candidate)*p_i (first-hit density)*B^(1-d)
is also d B^(-d) p_i²; its integral is from B to infinity.
Together they give Gamma(1+d) B^(-d) p_i^(2-d).
Thus independent repeated rounds are exact and terminate almost
surely for every p. The timing transforms and acceptance comparisons
can be done with lazy computable real randomness; floating checks are
only numerical diagnostics. In particular this is not a factory for an
unbounded p_i^(-d) probability.

## Uniform cost and support-free tuning
Set z=B/K at a K-way uniform source. One-round acceptance is
s=Gamma(1+d) z^(1-d)/(1+z). The square sampler costs O(sqrt(K))
uniformly for B≥1: compare its first collision scale to waiting for a
collision only among real draws, which need at most a constant
expected number of augmented draws per real draw. For the fixed
integer order 2 use the ICLR collision-scale square sampler guarantee.
Given real-arm choice the expected gate cost is at most dB/(1+d);
given sentinel choice and flipping d first it is at most d(K+1).
Thus expected cost through acceptance is at most
C sqrt(K)(1+z+z^(-1)) + C dK(1+z²+z^(-1)), uniformly in d.

For a completely unknown K, take two independent original first
birthday collision times J1,J2, discard their labels, and set
B=max(J1,J2)². This cost is O(sqrt(K)) on U_K. Conditional on B,
the untouched stream still has the original law, and exactness holds
for each B even away from uniform. For z=B/K, a union bound on each
birthday time gives Pr(z≤u)≤u²/4 (small u); the ordinary birthday
upper tail gives Pr(z>u)≤2 exp(−c u) for u≥constant. It follows that
E[z^(-1)] and E[z²] are bounded by absolute constants. Integrating
the displayed cost proves O(sqrt(K)+dK) with no support advice.

## Lower bound and what is not shown
On any positive finite-probability stopping transcript returning i,
one needs at least two raw i identities. Holding the other relative
masses fixed and shrinking p_i near zero would otherwise make that
transcript probability scale as p_i^j, j=0 or 1, slower than its target
probability p_i^(2-d)/Z_(2-d). This also applies to randomized paths
by integrating a positive probability private event for the transcript.
Hence there is no delivery before the first birthday collision,
giving Omega(sqrt(K)) at U_K. Combine with the existing dK+alpha
lower to obtain Theta(sqrt(K)+dK).

In particular lim_(d↓0) limsup_(K→∞) OPT/K=0, and the ratio goes
to zero along every d(K)→0. This does not assert convergence of the
inner limit for a fixed positive d, nor continuity in d for fixed
K (the collision floor remains). A d-independent c0 K bound uniformly
near d=0 is impossible. Leading coefficient 1 in dK+O(sqrt(K)) is
not established by this argument. For example, fixed B=K directly
bounds cost by [2 C2 + d(K+1) + dK/(1+d)]/Gamma(1+d).

Integer square reference: [Exact Probability Powering from Samples Alone at the Collision Scale](https://openreview.net/forum?id=KegWkHURAG).

## Optional sharper constant with B=K known at design time

The sentinel's squared odds can be d/B, so its internal Bernoulli(d)
is unnecessary. For the sentinel gate, draw an independent cutoff H
with P(H≥s)=(s/B)^(d-1) for s≥B, then check first arrival S only up to
H. The condition B≤S≤H has unchanged acceptance probability. If an
arrival beyond H (or t in the real branch) is discovered via its
arrival time, do not draw its label. At uniform B=K put
A=d∫₀¹ t^(d-1)e^(-t) dt, D=(1-d)∫₁∞ t^(d-2)e^(-t) dt.
The total gate cost per output, excluding square proposals and the
one sentinel candidate label, is exactly
K[1-A+d(1-D)]/Γ(1+d). As d↓0 this gives
[γ+2 E₁(1)+1-e^(-1)+O(d)]dK, coefficient ~1.6481041,
plus O(√K) for the omitted terms. This is still not coefficient 1.

## Improved soft split, and why this gate class stops at ~1.21746

Let h(t)=t^(d−1), c=B^(d−1), h_s=min(c,h), h_r=h−h_s.
The real kernel has total H_r=(1−d)B^d/d. Use sentinel squared
odds c/H_r. In the real arm sample t from h_r/H_r and require no
match by t. In the sentinel arm draw the candidate from p; H with
survival h_s/c is a Pareto cutoff supported on [B,∞), and accept
if the candidate is seen by H, with no lower exclusion on the first
hit. This constructs unnormalized output weights
p_i² ∫ (h_r+h_s)e^(−p_i t) dt / H_r. To sample the real-arm t
using private bits, propose B·U^(1/d) and accept the time with
probability 1−(t/B)^(1−d), with no raw labels paid in that rejection.

At U_K with B=bK, divide total gate-query cost per accepted label
by dK and let d↓0, keeping b fixed. The limit is
F(b)=Ein(b)+E1(b)−1+2(1−e^(−b))/b, where
Ein(b)=∫₀ᵇ(1−e^(-t))/t dt and E1(b)=∫ᵇ∞e^(-t)/t dt.
Indeed the exact cost excluding the square proposals and sentinel
candidate is
  K/Γ(d) [ ∫₀ᵇ(1−e^(−x))(x^(d−1)−b^(d−1)) dx
             + ∫₀∞e^(−x) min(x^(d−1),b^(d−1)) dx ].
These two terms follow by optional stopping of the rate-one marked
stream at the minimum of the first hit and the cutoff. There is no
query for the first arrival after a known cutoff. At d=0 the first
term inside brackets is Ein(b)−1+(1−e^(−b))/b, and the second is
(1−e^(−b))/b+E1(b). The unique positive minimum is at
b=2(1−e^(−b)) ≈1.59362426, F(b)≈1.21746058. This yields a tuned
upper O(√K)+(1.21746058+O(d))dK.

For the restricted decomposition class with any nonincreasing
sentinel kernel 0≤h_s≤h and integrable real kernel h−h_s, the paid
gate objective at uniformity, up to common scaling, is
  ∫ h(t)(1−e^(−t/K)) + h_s(t)(2e^(−t/K)−1) dt
interpreted as the sum of the two finite positive gate terms above.
This is a pointwise comparison, not a difference of separately
divergent integrals. Let t0=K log 2 and c be h_s(t0), or its one-sided
value. Before t0 the sentinel coefficient is positive and monotonicity
requires h_s≥c; after t0 the coefficient is negative and
h_s≤min(c,h). Thus the clipped kernel is optimal for any fixed c in
this restricted gate class. This does not lower-bound all universal
samplers and does not prove coefficient 1. The tuned constant uses
K for B, whereas the earlier pilot gives the universal order without K.

## Optional self-contained square-sampler lemma

For any m≥2, draw m independent labels. Call an unordered position
pair eligible if its labels coincide and all m−2 other draws are
mutually distinct (the common pair label may occur once outside
the pair). At most three pairs are eligible: the only possible
multiplicity patterns are one doubleton or one tripleton, with all
other labels singletons. Select each eligible pair with probability
1/3 and otherwise reject. The probability of returning label i is
binom(m,2)/3 · p_i² · Pr(m−2 fresh labels are distinct), so conditional
on success the output is exact q₂. This is an integer leave-out
construction, not a separate priority claim.

To set m without knowing the collision scale, let z₂=Σ p_i² and take
a fresh birthday pilot J through the first collision; choose
m=max(2, floor(c J)) with fixed sufficiently small c. For
L≈z₂^(-1/2), the pair-count W of collisions in L draws has constant
order mean, and E[W²]≤C(EW+L³ z₂^(3/2)+L⁴ z₂²) by classifying
overlapping and disjoint pairs, since Σp_i³≤z₂^(3/2). Paley–Zygmund
gives constant chance of a collision in each fresh L-block, hence
E[J]=O(z₂^(-1/2)). The union bound also gives
Pr(J<a z₂^(-1/2))≤a²/2. Choose constants a,A so that J is between
a z₂^(-1/2) and A z₂^(-1/2) with probability bounded below; on this
event m is on the same scale and small enough that m−2 draws are
distinct with probability at least 1/2. Large z₂, for which m may
equal 2 on the good event, already gives constant pair success.
Retry each complete pilot+batch independently until success. Each
batch conditioned on its pilot is exact on success and the mean
total cost is O(z₂^(-1/2)), including pilots. This supplies a
self-contained base for the sentinel algorithm; using the cited
integer square sampler remains sufficient.
