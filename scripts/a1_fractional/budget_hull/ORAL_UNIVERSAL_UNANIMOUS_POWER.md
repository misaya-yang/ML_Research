# Attaining the exact deterministic-input lower bound for all powers

A sampler receives only IID draws from an unknown discrete law p, on an
alphabet with at least two possible labels. It must return an ordered word
of m IID draws from q_i = p_i^alpha / Z, with Z=sum_i p_i^alpha and alpha>1.
Private coins are permitted. Even allowing arbitrary joint algorithms,
every deterministic input requires at least d=ceil(alpha*m) draws almost
surely. A single explicit algorithm attains d at **every deterministic
input** while still exact on every countable input law. It uses no
known support, histogram, spectral table or logits.

This is a boundary theorem for arbitrary alpha and m. It is not a global
mean optimality or a native latency claim. The stronger practical
mean and deadline certificates of the positive-coefficient compilers
are separate.

## Lower bound

Suppose on the deterministic label i there is positive probability c
to stop at a fixed integer n<d. On that seed event the output is i^m
almost surely. If instead p_i=epsilon, with the leftover probability on
one other label, the first n observations remain all i with probability
epsilon^n. Inputs and independent private coins are indistinguishable
up to the stop. The algorithm must therefore give i^m probability
at least c epsilon^n. But q_i^m is O(epsilon^(alpha m)). Since
n<ceil(alpha m) implies n<alpha m, this is impossible as epsilon→0.
For n=0 the same argument applies with an empty observation prefix.

## Matching algorithm, without a polynomial repair table

1. Read d raw labels. If unanimous i, return i^m using the first m
   distinct source positions.
2. Otherwise, propose W~q^m on fresh independent data using exact
   scalar powering. A mixed word is accepted. For a unanimous word
   i^m, reject only if an independent Z^m coin AND an independent
   p_i^(d−alpha*m) coin both succeed. Repeat the proposal on failure.

A Z coin requires one raw proposal i and an exact p_i^(alpha−1)
acceptance test with fresh draws. A Z^m coin is m independent Z
successes in a row, short-circuiting on the first failure. For a
nonnegative exponent s=k+beta, implement p_i^s with k direct matches
and, if beta>0, a fractional match: at step j, first check a raw match,
otherwise fail with conditional probability beta/j. This is a
Sibuya random upper limit on how many draws to check and succeeds with
probability p_i^beta. For rational exponents all private decisions use
integer uniform randomization. Real exponents have the same law under
an exact probability-coin oracle or corresponding computable real
description; the program exposes the rational implementation.

The rejected mass on i^m is exactly
(q_i)^m Z^m p_i^(d−alpha*m) = p_i^d.
Those are exactly the overall masses emitted by the unanimous-prefix
route. After subtracting them, the accepted law has total mass
u=1−sum_i p_i^d, the probability of reaching step 2. Hence mixing
early and repaired outputs returns the exact entire word, not just its
one-dimensional marginals. A non-deterministic law has u>0 so repair
terminates almost surely. No position reused; in the repair, output the
original successful marks from disjoint scalar episodes. Decisions
depend only on their labels, so conditional payload laws are preserved.

## Mean accounting and the cost of this simple repair

Let C be the expected raw cost of one Z trial (one whole proposal).
Each proposed q draw costs C/Z. The Z^m test costs
C(1+Z+...+Z^(m−1)), and is used only if all m q outputs agree.
Write delta=d−alpha*m. If delta>0, the final coin has mean cost
p_i^(delta−1). Because it is only reached after a successful Z^m
test on a unanimous i group, its weighted mean per proposal is
sum_i q_i^m Z^m p_i^(delta−1) = sum_i p_i^(d−1) ≤1.
The initial failure probability u exactly cancels the expected 1/u
proposal multiplier for this expectation, even though each
proposal's cost and own acceptance outcome can be dependent.
Thus on every interior non-deterministic law with finite C,

    E[T] = d + m C/Z
           + (sum_i q_i^m) C (1+Z+...+Z^(m−1))
           + 1{delta>0} sum_i p_i^(d−1).

This accounts for all rejected proposals, not capped delivery.
At deterministic p, repair is never invoked and E[T]=d. On a countable
support C is finite whenever sum_i p_i^(alpha−1) is finite; termination
almost surely does not require that moment. The per-proposal cost does
not blow up on near-boundary inputs merely because 1/u diverges, but
this elementary exact residual need not beat scalar repetition on
interior laws. Use it as a closed form, universal upper construction
for the deterministic lower bound, not as a new winning baseline.

Reproduce deterministic, rational-mass algebra and known-marginal
CPU runtime checks: `python3 -B -m unittest test_universal_unanimous_exact_power -v`.
See [the compiled high-depth fair-band refinement](ORAL_ALPHA_275_FINITE_EXACT.md)
for the separate useful finite-budget speed guarantee.

## Related-work scope

The fractional match is the known power-series Bernoulli factory of
[Mendo, 2019](https://arxiv.org/abs/1612.08923). Exact likelihood-free
fractional temperature sampling is already in
[CALM §5.1 and Appendix A](https://arxiv.org/pdf/2510.27688#page=10).
The boundary statement here concerns a *joint group* of m outputs,
an exact minimum stopping length at deterministic sources, and the
residual that permits taking that early stop without changing the
unrestricted joint law. Exact fractional sampling itself is not new.

## Stronger binary theorem: no jump in expected cost near the boundary

For every fixed alpha>1 and m≥1 there is a different exact binary
algorithm with

    E[T] = ceil(alpha*m) + O(epsilon^min(1,alpha-1)),

where epsilon=min(p,1−p) tends to zero. It returns the same marked
word contract. The previous simple rejection repair proved the
boundary optimum but by itself did not give this rate: its very
small unconditional chance of repair can multiply a large conditional
number of group proposals. The binary factorization eliminates that
singular acceptance probability. The constants here depend on alpha
and m; this is not a practical large-m claim.

Let x=p, y=1−p, Z=x^alpha+y^alpha, d=ceil(alpha*m),
delta=d−alpha*m, s=alpha−1 and g_t(x)=(1−x^t)/(1−x).
After a non-unanimous prefix, use a finite Bernoulli race, dividing
every unnormalized residual count mass by xy. For 0<b<m use

    choose(m,b) x^(alpha*b-1) y^(alpha*(m-b)-1).

The count m mass is

    x^(alpha*m-1) g_delta(x)
    + x^d [g_s(x)+g_s(y)] (1+Z+...+Z^(m-1)),

and count 0 is its reflection. The first term vanishes when delta=0.
The formula follows from (1-x^\delta Z^m=(1-x^\delta)
+x^\delta(1-Z)(1+Z+\cdots+Z^{m-1})) and
(1-Z=xy[g_s(x)+g_s(y)]). Non-unanimous prefix establishes both label
identities without assuming a known alphabet. Use first available
distinct marks of each accepted count already on tape; then uniformly
permute the output word. A mixed factor success has witnessed
ceil(alpha*b_i)−1 occurrences of i in addition to the witnessed
non-unanimous prefix. The unanimous terms have the same guarantee
for their single output label. No extra payload fetch is needed.

Each elementary summand is a coin under a fixed envelope. In
particular (g_t(x)\le \lceil t\rceil) and
(g_t(x)=\sum_{j<\lfloor t\rfloor}x^j+
x^{\lfloor t\rfloor}g_{\{t\}}(x)), so a uniform mixture and elementary
power coins suffice. For 0<beta<1,
(g_\beta(x)=\mathbb E[(1-x)^{J-1}]) for Sibuya(beta) J. Generate
this coin by attempting its hazard at step j, then requiring a fresh
non-x draw if the hazard misses. The sum of the race weights is
(Z^m(1-x^d-y^d)/(xy)\ge2^{1-m(\alpha-1)}), using (d\ge2);
so the race has success uniformly bounded away from zero for fixed
alpha and m.

For a power coin of exponent r>0 at a small x, its expected cost is
(O(1+x^{r-1})), from the integer-match prefix and fractional
matching mean. For r=beta<1 the (g_\beta(x)) coin's expected cost is
((1-g_\beta(x))/x=O(x^{\beta-1})). When computing the first unanimous
term the latter coin is only reached after an (x^{\alpha m-1})
success, and its potentially singular product is (x^{d-2}\le1)
for the rare label. All other reached race terms have conditional
mean (O(1+\epsilon^{\alpha-2})) (bounded for alpha≥2), including the
(g_s) term and Z-trials. Repair is activated with probability
(1-x^d-y^d=O(\epsilon)). Multiplying gives the stated mean rate. Applying this to fixed micro64 billing also gives a
continuous mean approach to (64\lceil d/64\rceil) since the expected
number of post-prefix raw draws tends to zero.

Run `python3 -B -m unittest test_boundary_continuous_binary_power -v`
to verify the exact rational race identity, both deterministic
boundary routes and joint distribution/marking on known CPU draws.

## General pathwise lower bound: every returned label must be witnessed enough

The same argument is not limited to deterministic inputs. In the unknown
categorical law model, let (b_i) be the number of occurrences of label i
in the returned word and (C_i(T)) its number of appearances on the
stopped raw tape. Every globally exact algorithm, even with arbitrary
private randomness and no requirement to return original payloads,
necessarily satisfies

    C_i(T) >= ceil(alpha b_i) for every i, almost surely.

To see this, fix a finite raw transcript with (c_i<\alpha b_i) and
a returned ordered word of this type. If a positive mass of private
coins stopped there, change only the source law so label i has mass
epsilon and all other observed labels retain positive relative
weights independent of epsilon. Include another possible label with
nonvanishing probability if needed. The same stopped event now has
probability at least a constant times epsilon^c_i. Exactness permits
only (O(\epsilon^{\alpha b_i})) for that word since Z stays bounded
away from zero, contradiction. There are countably many finite
transcripts and words, so taking their union preserves the almost-sure
statement. This proof uses a sample-only source and does not grant
the algorithm access to the realized p.

In particular with B~Multinomial(m,q), every such algorithm obeys

    E[T] >= E[ sum_i ceil(alpha B_i) ],
    E[T] >= max over i with p_i>0 of E[ceil(alpha B_i)]/p_i.

The second bound uses E[C_i(T)]=p_i E[T] by Tonelli and independence of
the next draw before admission, so infinite means need no extra case.
For deterministic inputs both reduce to the attained ceil(alpha*m).
At a finite deadline n, joint exact delivery can only couple the
raw n-count and target count on feasible edges
(c_i\ge\lceil\alpha b_i\rceil) for all i. A finite max-flow on these
edges therefore provides a model-agnostic upper bound on exact timely
mass at a specified p; it need not be attainable by a p-blind
algorithm. It also explains why the compiled count tables' support
constraint is necessary, not just a bookkeeping trick for marks.

## Sharp law at the *first possible* exact deadline (integer alpha*m)

Set n=alpha*m and assume n is an integer. No algorithm can deliver an
exact word before n. At exactly n, the optimal timely probability at
every source law is

    Z^m * Pr_{B ~ Multinomial(m,q)}[alpha B_i is integer for every i].

Moreover, one sample-only algorithm attains this curve simultaneously
for all p. The fastest integer and fractional cases thus differ not
just by a denominator in the notation: the whole output count has to
meet a lattice constraint before any slack paid row arrives.

**Upper bound.** The pathwise lower above forces the raw count to be
exactly c=alpha*b for any timely output of count b. If c is nonintegral
no such event can occur. For a given feasible raw count c, let w(c)
be the probability of taking its timely exit under uniformly random
order of that raw count and independent private coins. It is a fixed
number independent of p. By exactness,

    w(c) MultinomialCoefficient(n,c) product_i p_i^(alpha b_i)
      <= MultinomialCoefficient(m,b) product_i p_i^(alpha b_i) / Z^m.

Take a sequence of p with full positive mass on labels in c but
concentrating on one label; the shared monomial cancels before the
limit and Z tends to one. This bounds w(c) by the ratio of the two
multinomial coefficients. The ratio is at most one: any length-m
word of count b can be injected into length-n words of count c by
appending one fixed suffix of count c−b. Summing the bound gives the
formula.

**Attainment.** Read n and check if raw count equals alpha*b for a
length-m word. If so, accept with exactly the multinomial-coefficient
ratio above and return a uniformly ordered word of b using original
positions. This early route emits each eligible word w with mass
(Z^m q^{\otimes m}(w)). On failure propose independent exact q words;
reject if its count is eligible and a Z^m coin succeeds. The
rejection debits exactly the already returned mass, so the repair
restores the unrestricted joint law. As before deterministic inputs
never enter repair. This is a deadline-optimal construction, not
approval to use the simple repair as a fast interior mean baseline.

Examples at fair binary p: alpha=1.5, m=128, n=192 has at most
(2^{-65}) timely probability for **any** globally exact scheme
(the count must be even). Alpha=2.75, m=32, n=88 yields
(2^{-58}(1+2^{-15})) (counts divisible by 4). Knowing p would
change the problem: these bounds use validity at all p, not solely
near fair. Compare the m=128 biased-domain 192-row approximate
always-return control with the separate exact-deadline contract.

## Nonintegral earliest deadlines can have a non-attained supremum

For binary and (n=\lceil\alpha m\rceil), a count b is eligible only if
(c=\lceil\alpha b\rceil), (n-c=\lceil\alpha(m-b)\rceil). This is again
the only possible raw count for that output, and different eligible b's
have distinct raw counts. Let the two nonnegative rounding deficits be
(\delta_1=c-\alpha b), (\delta_0=n-c-\alpha(m-b)), and set
(f_b(p)=Z(p)^m p^{\delta_1}(1-p)^{\delta_0}).
The supremal attainable timely acceptance probability given raw count c
equals
[
u_b=\min\left(1,
\frac{{m\choose b}}{{n\choose c}\sup_{0<p<1} f_b(p)}\right).
]
If both deficits are positive, (f_b) vanishes at both endpoints and
its positive maximum occurs at an interior p. If the ratio defining
u_b is ≤1, it **cannot** be attained by any globally exact algorithm.
It would exhaust the mass of that output count before the cutoff at
a full-support source. No finite-path positive event of late output
of that count could then exist at any other interior law, since such
a path has positive probability at the maximizer as well. But the same
timely coefficient leaves positive unmatched mass where f_b is smaller.

The supremum is approached independently for each count: use a weight
(w_b<u_b) when early count c is observed, then repair by proposing
exact q words and rejecting a count b with probability
(C_b f_b(p)), where
(C_b=w_b{n\choose c}/{m\choose b}).
The factor f_b is already a coin (all m Z trials and the two
fractional matches). If (C_b\le1) just thin, otherwise use an existing
linear Bernoulli factory on a domain bounded away from one for
(C_b f_b), possible because of the strict slack. See
[Huber's linear factory](https://www.cambridge.org/core/journals/combinatorics-probability-and-computing/article/abs/nearly-optimal-bernoulli-factories-for-linear-functions/0F64C4F2A654F3E899794ABE0A06A270).
Each count has a distinct early raw-count event in this construction. Marginally
the rejected subprobability is exactly the early mass; no rates or
constants for the approximate limiting sequence are asserted here.

Example: alpha=1.7, m=3, b=1, n=6, c=2 gives deficits .3 and .6.
At p=.1, (f_b(p)\ge .1^{.3}.9^{5.7}>.5(.9)^6>.2
={3\choose1}/{6\choose2}). Thus u_b<1 and is a true non-attained
supremum. The integral case above has no such obstruction because
the supremum of Z^m is reached only on deterministic laws (where the
other transcripts need not be possible).
