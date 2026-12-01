# Matching the large-uniform powering lower bound, without knowing the support

Internal theorem and proof, 2026-11-30. This closes the primary log-order
question in the delivered Pro prompt. It does not claim a leading constant,
good engineering constants, or matching complexity on all heterogeneous laws.

## Theorem

For prescribed integer multiplicities α_s≥1, d=Σα_s≥2, there is one
sample-only algorithm exact for the monomial on all admissible unknown
countable source distributions. It terminates with finite expected cost
at every input with Z=Σ_i∏p_s(i)^α_s>0 (so a.s. termination too).
Let input query costs c_s>0 be known, C=total cost, and
A=Σ_s α_s√c_s. At a common uniform law U_N for all sources, N≥2, let L=log N.
If max_s (L√c_s/A)≤2, its expected cost is O(NA²/L) with an absolute
constant. In particular for unit costs and total degree d≥log N
this is O(Nd²/log N), matching the one-spike adaptive lower at the
common-uniform subfamily. The single source specializes to the desired
O(Nk²/log N) bound for k≥log N. For d=1 simply use one draw.
Computational work in bit operations is not claimed to match this bound.

## 1. Extracting exact mass from a certified predecessor

Use n_s≥α_s fresh independent calls per source and histogram m. For a
finite histogram vector a, define W_i(a)=∏_s(a_{s,i})_{α_s} and
S(a)=Σ_i W_i(a) with falling factorials, zero below their threshold.
For any rational M>0 fixed independently of this main batch, let the
gate G(a) be

  max_j S(a+α e_j) ≤ M.

Here add α_s to label j simultaneously in source s. Check all labels
seen in any source, plus one all-zero pattern (all unseen labels give
the same increment). Adding the all-zero pattern even if none exists
does not hurt exactness. For label i with W_i(m)>0, output it with mass

  W_i(m)/M · 1{G(m−α e_i)}.

Return failure with the remaining probability. If eligibility is
nonempty, any eligible predecessor certifies S(m)≤M, so the assignment
is subprobability-valued. M=0 skips the batch. To prove exactness directly,
for any fixed label i and histograms m=a+α e_i:
the product multinomial probabilities times W_i(m) equals

  [∏_s(n_s)_{α_s} p_s(i)^{α_s}] × P(residual histogram=a),

where source s of the residual has n_s−α_s IID draws. This identity is
valid with countable labels because each histogram has finite support;
for any p_s(i)=0 both sides are zero. Summing over gated predecessors
gives outgoing mass `p_i^α P(G(residual))∏(n_s)_{α_s}/M`.
This is a common factor across labels. Input-dependent pilot estimates
for M thus cannot introduce bias when independent of the main batch.

## 2. A good stage for unweighted or weighted common uniform input

At j=ceil(log₂N), set J=2^j, choose C0=4096 and
  n_s=ceil(C0 J A α_s/(j√c_s)),
  n*=Σ_s c_s n_s.
These are examples of deterministic sizes; enforce n_s≥α_s for all
guesses, not necessary at j*. For irrational arithmetic on known costs
one may round all √c_s upward to powers of two, use these rational costs
squared to schedule. The proxy costs are at most four times the
true costs, with proxy max L√c/A ≤4. The inequalities below still
hold with w_max≤4/1024; the final exponent is still negative. This
gives a rational schedule with an absolute constant-factor change. Since J≥N and j≤2L/log 2 for N≥2,
  λ_s=n_s/N ≥ 1024 A α_s/(L√c_s), n_s≥2α_s.
Write P*=∏(n_s)_{α_s}, B=P* N^{1−d}. Under U_N, let a be the independent
residual histogram vector. E S(a)=∏(n_s−α_s)_{α_s} N^{1−d} ≤ B.
Thus S(a)≤4B with probability ≥3/4. Crucially, control the sum by its
expectation instead of N times a worst bin. Only the single insertion
requires a maximum.

For any fixed label i, put w_s=α_s/λ_s and
  U_i=Σ_s w_s(a_{s,i}−E a_{s,i}),
  Q=Σ_s α_s²/λ_s ≤ L/1024,
  w_max=max_s w_s ≤ 2/1024.
U_i is a sum of independent centered Bernoulli variables with weights
w_s and variance ≤Q. With the usual Bernstein bound
P(U_i>√(2Qx)+2w_max x/3)≤exp(−x), take x=3L and union over the N
genuine labels, obtaining failure probability ≤N^−2. Unseen zero
patterns satisfy the same upper bound deterministically.
For each label i (including the zero pattern), using log t≤t−1 and
E a_{s,i}≤λ_s gives
  log [W_i(a+α e_i) / ∏_s λ_s^{α_s}] ≤ U_i+Q,
where the bound for the all-zero pattern follows equally by evaluating
the centered score at zero in every source. Further,
  B ≥ N·∏_s λ_s^{α_s} exp(−2Σ_s α_s²/n_s)
by log(1−x)≥−2x on [0,1/2], applied to the falling factorial.
Here 2Σ α_s²/n_s≤Q for N≥2. Consequently on the high-probability event,
  log(max_i W_i(a+α e_i)/B)
     ≤ −L + √(6Q L) + 2 w_max L + 2Q < 0.
Replacing the old weight of one bin adds at most this new weight, so
max_i S(a+α e_i)≤5B whenever also S(a)≤4B. The intersection has
probability at least 1/2, including N=2.

For the pilot use v_j=256 d ceil(√J) independent calls to a cheapest
source and estimate q=Σ_x p_s(x)^2 by the fraction of matching pairs.
Under U_N, even overlapping distinct pairs have zero covariance because
P(X1=X2=X3)=1/N². Hence Var(qhat)≤1/[N binom(v_j,2)] and
P(|N qhat−1|>1/(8d))≤64 d²N/binom(v_j,2)≤1/256. Take
  M=8 P* qhat^{d−1}.
On the good pilot event 7B≤M≤10B. The batch conditional probability
of acceptance is (B/M)·P(G)≥1/20, and the unconditional probability
is ≥1/25. Pilot size can affect efficiency, never exactness.

## 3. No support knowledge, absolute expected cost and safe composition

At stage ℓ≥1, use 64 independent pilot/main attempts for every 1≤j≤ℓ,
restarting fresh each time. Also run floor(2^ℓ/ℓ) independent fixed
unanimous trials (one trial takes α_s samples from every source and
succeeds if all labels agree); include an initial unanimous trial.
These trials guarantee finite expected cost at every input, since
the probability of failing ℓ−1 stages is bounded by exp(−Z·floor(2^{ℓ−1}/(ℓ−1)))
for ℓ≥2. The unanimous trials cost ≤A² each. The pilot price per attempt
is ≤ O(d c_min√J) ≤ O(A² J/j) using j≲√J and d c_min≤A².
The main batch cost per attempt is O(A² J/j): the size rounding and
enforcing n_s≥α_s cost at most O(Σ_s α_s c_s)≤O(A²).
The sum of J/j over j≤ℓ is O(2^ℓ/ℓ). Once ℓ≥j*, survival per stage
conditionally on the complete past is ≤(24/25)^64<1/4 and the full
stage cost grows by at most a constant times 2^(ℓ−j*) relative to
2^j*/j*. A geometric sum gives E C=O(A² 2^j*/j*)=O(NA²/L).
Every successful batch or unanimous trial has the same output law
conditional on all previous observations and on its independent pilot.
Summing over first successes gives global exactness. N=1 takes only
the initial unanimous trial.

For a single unit-cost source, the same algorithm can safely race the
original B2 exact dyadic leave-out algorithm on an independent tape,
in round-robin individual sample calls, and pay
  at most 2·min(E T_new, E T_B2).
Explanation: each procedure's successful attempt consumes its declared
full batch length, independent of its output label. The random history
and pilot determining whether the main is skipped and the total number
of calls before/through that attempt are included before acceptance;
conditional on success in that attempt and that history the label law
is exactly the target. This proves label independence of total calls for
both methods, so which tape wins is immaterial. This is not a justification
of racing the collision-map CFTP without proving its matching joint law.

## Positioning and open ends

See uniform_powering_tail_by_cost.md for a high-probability lower bound
at the same order (small tilt even gives leading lower constant 2).
The feasibility-and-cancellation trick is related to leave-out ensemble
rejection; the actual advance is switching to labelwise predecessor
gating with a common deterministic/pilot envelope and proving the full
weight plus worst insertion at the smaller uniform scale. Weighted
Bernstein on the single insertion is what avoids an unnecessary number-
of-sources or π_min factor. This handles common-uniform sources only
for the matched rate; a general heterogeneous pointwise optimal result
or sharp leading constant remains open. No empirical run or claim of
algorithmic priority. Original OpenReview appendix has single-source
collision CFTP, first collision witness, and a special two-label walk.

In the single-source asymptotic k/log N→∞, the [leading-constant window](uniform_powering_leading_constant_window.md) improves the explicit upper to 3/2+√2+o(1), with lower constant 2−o(1).
