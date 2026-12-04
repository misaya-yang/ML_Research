# A finite linear-program hierarchy for pointwise powering complexity

**Claim and model.** For a countable alphabet and any noninteger real \(a>1\), the optimal expected number of samples in the statistical model of randomized equality-only stopping rules equals a monotone limit of finite linear programs. Their entries are given below. They contain no unknown optimal cost or stopping rule. Each finite value is also a lower bound for ordinary equality-only algorithms. The upper-bound proof in this note permits a fixed randomized kernel on the countable tree of equality histories. It does not establish that the optimizing kernel has a finite computable description. The distinction matters when asking for one implementable, instance-optimal sampler or a closed expression in power sums.

Write \(h=\lceil a\rceil,\ d=h-a,\ q_i=p_i^a/Z_a\). Fix an enumeration of all finite rational laws on an abstract countable alphabet (e.g. increasing denominator, then support size and numerators, with positive coordinates on an initial segment). Permutation symmetry makes this list sufficient. All quantities below are invariant under label renaming.

## Explicit finite lower bound

A history word records the successive indices of labels in order of first appearance, starting with 1. Write \(u\preceq w\) when one such word is a prefix of the other. At depth \(b\) introduce nonnegative variables \(x_{u,j}\) for each word of length \(1\le |u|\le b\) and each first-appearance index \(j\) present at least \(h\) times in it. The variable is the probability over the internal seed of stopping at that exact word and returning the indicated label, when fed a fixed agreeing sequence. Impose the path capacities
\[
 \sum_{u\preceq w}\sum_j x_{u,j}\le1\qquad (|w|=b).
\]
For each of the first \(b\) rational laws \(v\) and each positive coordinate \(i\) impose
\[
 S_{b,i}(v):=\sum_{|u|\le b,j} x_{u,j}
   \sum_{f:\,[\max u]\hookrightarrow\operatorname{supp}v,\ f(j)=i}
          \prod_{t=1}^{|u|}v_{f(u_t)}
 \le v_i^a/Z_a(v).                                                 \tag{1}
\]
Put \(S_{t}(p)=\sum_i S_{t,i}(p)\), restricting the same formula to words of length at most \(t\), and set \(S_0=0\). Define
\[
 L_b(p)=\min_x\sum_{t=0}^{b-1}[1-S_t(p)],\qquad L(p)=\lim_{b\to\infty}L_b(p).   \tag{2}
\]
For countable \(p\) the entries of the objective are equality-pattern probabilities. They are explicit polynomials in the first \(b\) integer power sums, by expanding the distinct-index restriction with inclusion-exclusion. No denominator in (1) contains an LP variable.

**PROVEN.** \(L_b\) increases, and \(L_b\le\mathrm{OPT}_a\). Restricting a feasible deeper table to the first \(b\) layers preserves all previous constraints, since coefficients are nonnegative. The new tail terms are nonnegative by the capacities. A universal equality-only algorithm induces a feasible table: its positive output cylinders obey the \(h\)-copy witness by varying that atom's mass down to zero. Formula (2) is then exactly \(E(T\wedge b)\).

Assume \(L(p)<\infty\). Take a coordinatewise convergent diagonal subsequence of finite minimizers, padding by zeros beyond their horizons. All entries lie in \([0,1]\). Each finite path capacity and each fixed finite prefix bound (1) persists. A fixed-prefix output probability is continuous on the simplex in total variation, including at laws of infinite support (couple \(t\) samples with failure at most \(t\|v-v'\|_{\rm TV}\)). The target coordinate is continuous there, since \(|u^a-v^a|\le a|u-v|\) and \(Z_a(p)>0\). Approximation by finite rational laws and permutation symmetry give \(S_{t,i}(v)\le q_a(v)_i\) at all laws. Implement the limiting table as a partial stopping rule by assigning its disjoint seed intervals consecutively along each branch. The mass of a new interval equals \(x_{u,j}\); when its seed never lands in a terminal interval the rule keeps drawing. At the evaluation law, each finite prefix of its tail sum is at most \(L(p)\), by comparison with the longer finite objectives. Its total expected time is thus at most \(L(p)\), it stops almost surely there, and all its output coordinates equal the target because their upper bounds sum to one. At other laws it can be deficient. The following extension is necessary for comparing with universally exact rules.

## Extension of a dominated partial rule

Let a fixed partial equality rule \(A\) have total terminal masses at most \(q_i(v)\) at all laws \(v\). Assume \(K=E_p T_A<\infty\), hence equality at \(p\). This implies \(R(p)<\infty\): the finite-history tilt proof of the witness bound uses the upper bound on terminal mass at the tilted law, and equality at the evaluation law. Explicitly \(E[t^{N_i}(1+(t-1)p_i)^{-T_A}\mid X=i]\le t^a/[1+(t^a-1)q_i]\) for \(t>1\); Jensen and \(N_i\ge h\) yield \(K\ge dR\).

For any \(0<\eta<1/2\), independently draw a nonnegative integer delay \(D\) with \(\Pr(D>n)=\eta/(n+1)^2\) for \(n\ge0\); run the prefix until \(T'=\max(T_A,D)\), padding with independent samples, and return the original label. Write \(P_{n,i}(v)\) for its mass at coordinate \(i\) by time \(n\). Then
\[
 P_{n,i}\le (1-\delta_n)q_i,\quad \delta_n=\eta/(n+1)^2,
 \qquad E_pT'\le K+2\eta .
\]
The bound on the delay follows from \(\sum_{r\ge1} r^{-2}<2\).

For each fixed \(n\ge h\), there is a fresh sampler for the residual law \((q_i-P_{n,i})/(1-\sum_iP_{n,i})\). At \(p\) its mean cost is at most
\[
 C_n=\frac1{\delta_n}\left[\frac{B}{Z_a}+
 \frac{38\binom nh}{\delta_n}
       \left(n+B+Z_{h-1}/Z_a\right)\right],
 \qquad B=h-1+Z_{a-1}.                                               \tag{3}
\]
It terminates almost surely at every countable input. A proof with the required exact linear Bernoulli factory appears in RESIDUAL_FACTORY.md. For fixed \(a,p,\eta\), (3) grows no faster than a polynomial of degree \(h+5\) in \(n+1\).

At checkpoints \(n_j=2^j\) starting at any integer \(J\) with \(n_J\ge h\), prepare an independent pilot. It runs \(j^4\) independent simulations of the delayed rule for \(j\) draws each and sets a flag when the fraction still alive exceeds \(j^{-1/4}\). It uses at most \(j^5\) draws. Imagine generating all pilots in advance independently of the continuing rule. Let \(H\) be the first flagged checkpoint or infinity. In execution a pilot is charged only on reaching its checkpoint without an output. Finish the original rule if it stops by \(H\); if still alive at finite \(H=n\), return an independent sample from the residual at \(n\).

Conditionally on each finite value \(H=n\), the completed output is exactly \(q\). At an input with limiting survival mass \(s>0\), all sufficiently late pilot survival probabilities exceed \(s/2\). Their empirical fractions exceed the threshold with probability tending to one by Chebyshev. Independence gives \(H<\infty\) almost surely. At an input with zero limiting survival, the original rule already has law \(q\), also conditional on \(H=\infty\). Mixing the conditional cases proves universal exactness.

At the evaluation law, the original prefix costs at most \(E_pT'\). The pilot cost is at most \((K+2\eta)\sum_{j\ge J} j^5/2^j\) by Markov's inequality and independence. Its survival probability at \(j\) is at most \((K+2\eta)/j\), hence at most \(j^{-1/4}/4\) for sufficiently large \(j\). For the \(m=j^4\) Bernoulli pilot indicators with mean \(u\), Markov's inequality applied to \(2^{\sum I}\) bounds the flag probability by
\[
 (1+u)^m2^{-m j^{-1/4}}\le\exp[-(\log2-1/4)j^{15/4}].
\]
The total expected cost of residual samplers is bounded by the sum of this last expression times \(C_{2^j}\) over \(j\ge J\). Since \(C_{2^j}\) is at most exponential in \(j\), both additional costs vanish as \(J\to\infty\). Letting \(\eta\downarrow0\) proves that the infimum of universally proper randomized-kernel costs is at most \(K\). Combining with (2) gives equality with \(L\), also when \(L=\infty\).

## Interpretation

The hierarchy provides quantitative lower certificates at every depth, with no assertion that a small depth suffices. It uses no distribution-specific pilot oracle. The two numerical choices in the extension, its delay and its first checkpoint, are fixed before execution. The kernel chosen by compactness is a pointwise existence result. For the abstract kernel class, setting \(F_a=L\) at nonintegers and retaining the integer \(F_k\) gives the absolute sandwich \(F_a/12\le\mathrm{OPT}_a\le265F_a\), with equality to the functional throughout the fractional branch. The integer constants are from C1_C6_INTEGER_PROOF.md. This variational characterization and an elementary spectrum formula are different statements. A computable convergence rate and a single explicit sampler attaining this expression on every input would both strengthen the result.

An equivalent program groups histories into integer partitions and applies one-position hypergeometric deletion. See [the histogram reduction](histogram_lp.md). The [separate computable hierarchy](EFFECTIVE_LP.md) supplies the finite-description version.
