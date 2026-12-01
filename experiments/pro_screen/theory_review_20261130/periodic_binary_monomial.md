# Periodic walk: sharp equal-bias cost for a binary monomial with any number of sources

**Result.** We can be exact on the *entire* binary multisource domain and achieve
the same-bias pointwise optimum for every integer exponent vector. Unlike
the agreement tree below, there is no 9/8 overhead and no power-of-two
restriction. This does not solve the unknown categorical alphabet problem
or assert instance-optimality at heterogeneous biases.

## Exact sampler

Independent oracles return binary draws of unknown probabilities pⱼ.
Take any fixed word of length K=Σkⱼ≥1 containing kⱼ copies of source j.
Start at S=0. While |S|<K, draw once from the source at position S mod K
(zero-indexed Euclidean residue). Add +1 for success, −1 otherwise.
Return 1 at +K and 0 at −K. There is no estimated probability, no extra
rejection stage, and no known-bias assumption.

To prove this, first take all pⱼ in (0,1). Let h(i) be the probability of
hitting +K first, and dᵢ=h(i)−h(i−1), −K+1≤i≤K. The harmonic equation
gives dᵢ₊₁=(1−p(word[i mod K]))dᵢ/p(word[i mod K]).
Thus dᵢ₊ₖ=R dᵢ for i=−K+1,...,0 where
R=∏ⱼ[(1−pⱼ)/pⱼ]^{kⱼ}. Summing the two blocks of differences yields
h(0)=1/(1+R), the exact target. The same equation also shows that any
permutation of the word is exact. The word can even be selected by a
finite pilot from oracle samples, provided it is held fixed per output
and all walk draws are fresh. That adds pilot cost.

With a positive target denominator, at least one direction has positive
probability at every phase, so from any transient position the walk has
a uniformly positive probability of absorption in ≤2K draws (for each
fixed parameter vector). If any active pⱼ=0 and none equals 1, that phase
blocks the upward passage to +K, so h(0)=0. The case with a deterministic
one and no zeros is symmetric. Inputs with both extreme types have
zero target denominator and are out of scope. Zero-power sources never
appear in the word.

## Optimality at every common bias p (across the unrestricted exactness domain)

When all biases coincide, all actual draws are IID Bernoulli(p),
independent of the choice of phase. Ordinary stopped drift yields
E[T]=K(2F_K(p)−1)/(2p−1) for interior non-fair p; at p=1/2, the stopped
square martingale gives K², and at the endpoints E[T]=K. These calculations
are justified by a geometric tail for the fixed instance.

For any exact adaptive multisource algorithm on this unrestricted domain,
compare all biases p to all biases 1−p. Every selected oracle contributes
the same one-call KL, irrespective of how it was selected. The stopped
transcript KL is E[T] d(p||1−p), while the output KL is
d(F_K(p)||1−F_K(p)); data processing gives the stated lower for each
non-fair interior p. At p=1/2 compare the same p to all biases q→1/2;
the KL ratio tends to K². At p=0 compare all 0 to all q∈(0,1) and
then take q→1. The output KL is −log(1−F_K(q)); its ratio to input
KL = −log(1−q) tends to K. The p=1 clause is symmetric. All these bounds are valid for infinite
E[T] as well. The sampler attains the bound for every K.

Additional allocation fact: at interior common p, E[Nⱼ]=(kⱼ/K)E[T].
The expected pre-absorption visits vector on phases satisfies v=vP for
the ordinary mod-K transition matrix: the process enters and leaves at
phase zero, so initial and terminal indicators cancel in expected flow
conservation. That cycle is irreducible with uniform stationary measure.
The same phase conservation equation is valid at heterogeneous interior
biases (stationary vector need not be uniform); the order can change
runtime dramatically without changing the output law.

## Exact heterogeneous example: complementary sources and equal powers

Let k₁=k₂=m and q=1−p, unknown. Alternating the sources by parity yields
a walk on even positions after pairs, moving +2 or −2 with probability
p(1−p) each (the other two outcomes hold), so E[T]=m²/[p(1−p)].
It is still exact at all biases (p,q), not just the complementary curve.

This runtime is also pointwise optimal at the complementary instance.
Change both logits by ε, so one-call KL is
p(1−p)ε²/2+o(ε²) for either source. The target log-odds shift by Kε,
K=2m, and the output at the tested instance is fair. Its KL is
K²ε²/8+o(ε²). Stopped transcript data processing and ε→0 give
E[T]≥K²/[4p(1−p)] exactly. In contrast, placing all down-biased phases
on positions 0,...,m−1 and all up-biased phases on positions −m,...,−1
makes a trap around the start: an excursion that reaches ±m before
returning needs to travel against a fixed bias for m−1 steps. The
per-excursion probability is exponentially small at fixed p≠1/2,
by ordinary gambler's ruin, so expected time to reach ±K is at least
exponential in m. Do not adopt an arbitrary grouped phase order as a
general-purpose heterogeneous selector.

## Redundant comparison: recursively agreeing outputs

For context, an independent exact construction groups the K leaves as
a balanced binary tree. At each node take fresh child outputs until
they agree, and return that bit. One pair has success probability
r₁r₂+(1−r₁)(1−r₂), conditional odds multiply, and expected time is
(C_left+C_right)/success by renewal even when cost and output correlate.
At common p this costs at most (9/8) of the sharp lower: set δ=|2p−1|,
t_n=tanh(n atanh δ), D=2^floor(log₂ n), and M_n=D(3n−2D). At a balanced
split a,b, C_n=2(C_a+C_b)/(1+t_a t_b) and M_n=2(M_a+M_b).
Induct C_n≤M_n t_n/(nδ): M_n/n is nondecreasing and t_n/n
nonincreasing, so the (t_a,t_b)-weighted mean of M_a/a,M_b/b is no
larger than their (a,b)-weighted mean. The sharp benchmark is n t_n/δ,
so C_n/B_n≤M_n/n²≤9/8; take limits at fair and deterministic endpoints.
The periodic walk improves this benchmark and removes the dyadic caveat.

## Scope and prior art

The original paper's Appendix B.1 already describes ordinary single-source
binary gambler's ruin; the change is the state-periodic source oracle and
its sharp common-bias guarantee even when exactness is required off that
subfamily. Generic rational Bernoulli factories are known (Morina et al.,
Annals of Applied Probability 2022, DOI 10.1214/21-AAP1679). A quick
search found no verified priority for this particular periodic
multi-oracle optimality claim; neither novelty nor general categorical
optimality should be inferred. With one source it specializes to the
existing walk, and with two equal powers it groups into the previously
noted two-coin walk. No training or empirical performance claim.

## Exact finite mean for arbitrary biases and ordering

Let $p_i$ be the success bias at residue $i$, $q_i=1-p_i$,
$w_i=q_i/p_i$, $R=\prod_i w_i$. Put
$I_m=\sum_{i=0}^{K-1}\prod_{\ell=1}^m w_{i+\ell}$, with cyclic
subscripts. For every interior bias vector,

$$
\mathbb E T = K+\frac{2}{1+R}\sum_{m=1}^{K-1}I_m.
$$

Indeed, $v_i$ is the expected number of departures from residue $i$;
write $y_i=p_i v_i$. The projected walk starts and ends at zero, so
the expected net current around each oriented edge equals one common
(j=y_i-w_{i+1}y_{i+1}). Distinguish the two spatial edge types for
$K=2$; $K=1$ is immediate. The sum of currents is the expected
displacement, so $j=(1-R)/(1+R)$. Solve the one-cycle recurrence:
$y_i=(1+\sum_{m=1}^{K-1}\prod_{\ell=1}^m w_{i+\ell})/(1+R)$.
First solve for $R\ne1$, then use continuity for $R=1$.
Sum $v_i=(1+w_i)y_i$ and group by interval length. At any allowed
boundary vector, the finite-depth chain has a geometric absorption
bound uniform on a neighborhood, using the common direction with all
transition probabilities positive. Hence the mean and all cost
inequalities extend by continuity, even if a displayed $w_i$ is
not individually finite. The periodic-walk denominator is classical;
see [Derrida 1983](https://www.lps.ens.fr/~derrida/PAPIERS/1983/jsp1983-vitesse.pdf).

**Two sources.** If A occurs $a$ times, put A at $i$ exactly when
$\lfloor(i+1)a/K\rfloor-\lfloor ia/K\rfloor=1$, and B otherwise.
The A counts in the cyclic length-$m$ windows differ by at most one,
with mean $ma/K$. For any other word the mean is the same, and its
length-$m$ contribution is the sum of $w_B^m(w_A/w_B)^n$ over its
integer counts $n$. Integer convexity minimizes that sum at the
floor/ceiling counts (transfer one unit from any larger count to a
smaller one separated by at least two). The mechanical word attains
this for every $m$ simultaneously. It is pointwise optimal among
these periodic orderings, without knowing either bias. This is not
global optimality among adaptive factories.

**More sources.** For positive multiplicities $k_s$, sort occurrences
by $(r-1/2)/k_s$, $1\le r\le k_s$, with a fixed tie rule. Let
$x_s=\log w_s$, $\mu=\sum_s k_s x_s/K$, $D=\sum_s|x_s-\mu|$.
Every prefix has per-source count within $1/2$ of $k_s$ times its
last timestamp (including partially processed ties). Since
$\sum_s k_s(x_s-\mu)=0$, each prefix has centered log sum at most
$D/2$ in absolute value. The centered full period is zero, so every
cyclic window has deviation at most $D$. Runtime is at most $e^D$
times the homogeneous walk with log failure odds $\mu$, at interior
biases. This may be loose and is not a uniform competitive ratio.

## Three sources: no bias-blind single ordering, but an exact race

Consider multiplicities $(1,2,3)$ for A, B, C. For $t>0$, compare
two bias assignments, both with $R=1$.

* $x_C=t, x_A=x_B=-t$. An alternating C projection has every
  window sum at most $t$. Any nonalternating C projection has an
  adjacent pair of Cs, so one window sum is $2t$.
* $x_B=2t, x_A=x_C=-t$. Equally spaced Bs have every window sum at
  most $2t$. If C alternates, the Bs are both on the non-C parity,
  at cyclic distance 2 in one direction. The intervening C gives
  one length-three window with sum $3t$.

The optimal mean is at most $36 e^t$ in the first assignment and
$36 e^{2t}$ in the second, by the finite formula; a word failing
either criterion loses by at least $e^t/36$ in that assignment.
A bias-blind distribution over fixed words must put probability at
least $1/2$ on one of these failures, so its worst-case competitive
ratio is at least $e^t/72$. This lower bound is for selecting a
word independently of oracle outcomes and running it to completion.
It does not apply to a race of exact samplers.

**Exact racing lemma.** For any fixed periodic word, the sign of exit
is independent of the total time $T$. Split the trajectory into
failed excursions returning to zero and the final successful one.
For a positive successful excursion $0=z_0,\ldots,z_n=K$, map it to
the negative excursion $z_{n-j}-K$, $0\le j\le n$. This is a
bijection preserving length. By periodicity, forward vs reversed
path likelihood contributes $p_i/q_{i+1}$ once per net upward crossing
of edge $(i,i+1)$. Each edge is crossed exactly once net, so the
likelihood ratio is $1/R$ independent of the path and length.
Keep the preceding failed excursions unchanged. Thus
$P(T=n,+)=P(T=n)/(1+R)$ for every $n$; the allowed boundary is
deterministic in sign. This is the cycle-completion dwell-time symmetry
(see [Lindén and Wallin 2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC1868971/)).

Now give each of $M$ candidate words its own independent fresh oracle
stream and advance one call per word per round, stopping at the first
completion. A deterministic tie order gives a winner measurable from
the completion times alone. Conditional on those times all candidate
signs have the right target marginal, hence the race is exact, with
expected aggregate queries at most $M\min_i \mathbb E T_i$ (pathwise
at most $M\min_i T_i$). Do not choose the winner from partial
trajectories without a separate proof. All words is a finite but
potentially huge bound, not an efficient general compiler. For the
two assignments in the obstruction, just race one C-alternating word
and one B-equally spaced word: those words attain the componentwise
balanced minima in their own assignments, so the ratio is at most 2
there, instead of diverging for every bias-blind fixed-word mixture.
