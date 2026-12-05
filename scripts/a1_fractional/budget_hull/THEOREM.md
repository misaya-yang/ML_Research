# Finite-budget reachable laws for sample-only powering
Date: 2026-12-04. Research note; not a universal instance-wise claim.

## Result: budget-dependent integer hull, with a finite error

Let the known or unknown alphabet comprise tiers \(S_i\) of size \(L_i\), all labels in tier \(i\) having probability \(b_i>0\). Set \(L=\min_i L_i\), \(Z_r=\sum_x p_x^r\), and \(q_r(x)=p_x^r/Z_r\). Consider a randomized, label-permutation-equivariant sampler which sees at most \(n<L\) IID labels, returns one observed label, and always returns. Equivariance rules out side information identifying tiers or a hard-coded ordering; the sampler may know the unordered spectrum. Pad the history to exactly \(n\) samples without changing its actual output. For \(1\le K\le n\), the output law is within
\[
  \frac{n}{L}+\min\{1,\binom{n}{K+1}Z_{K+1}\}
\]
in TV of \(\operatorname{conv}(q_1,\ldots,q_K)\). Unknown alphabet and observed-only output do not furnish a free \(q_0\). With possible timeout or abstention, count the failure probability separately, or force an observed-label fallback.

Proof. Fix the output multiplicity \(r\) in the padded transcript. Let \(S_{r,i}\) be the joint probability of this multiplicity and output tier \(i\), and \(D_j\) the number of observed distinct labels in tier \(j\). For \(i\ne j\), map each oriented event with output \(x\in S_i\) and a choice of unseen \(y\in S_j\) to its label-swapped transcript and output \(y\), with unseen \(x\). This is a bijection on weighted events. The policy's probability contribution is unchanged by equivariance and the transcript likelihood is multiplied by \((b_j/b_i)^r\). Thus
\[
 (b_j/b_i)^r\,\mathbb E[1_{\{r,i\}}(L_j-D_j)]
   = \mathbb E[1_{\{r,j\}}(L_i-D_i)].
\]
The ratios \(S_{r,i}/(L_i b_i^r)\) are within \(1/(1-n/L)\) of each other. After normalizing in \(i\), the conditional law dominates \((1-n/L)q_r\) pointwise (uniform within each tier), giving the first error. Multiplicities exceeding \(K\) imply at least one equal-label \((K+1)\)-tuple in the sampled positions, giving the union bound and the second error. The claim is pointwise for equivariant policies and can yield minimax bounds via random label permutations. It is not pointwise for policies with semantic, label, or tier side information.

### Matching asymptotic plateaux
For finitely many tiers with sizes proportional to \(N\) and per-label probabilities \(\asymp 1/N\), let \(N^{1-1/K}\ll n\ll N^{1-1/(K+1)}\) for fixed \(K\ge1\) (assume \(n\to\infty\) for \(K=1\)). The reachable set tends to \(\operatorname{conv}(q_1,\ldots,q_K)\) in TV. For upper achievability, choose an integer \(r\le K\), output uniformly among the labels appearing exactly \(r\) times with observed fallback if none. For \(r=1\) simply output the first draw. For \(r\ge2\), write \(W_r\) for the number of equal-label \(r\)-tuples of sample indices. Then \(\mathbb EW_r=\Theta(n^r N^{1-r})\to\infty\); disjoint index tuples are independent and overlaps of size \(s\) contribute \(O(n^{2r-s}Z_{2r-s})\), so \(\operatorname{Var}(W_r)/(\mathbb E W_r)^2=o(1)\). The number of those tuples belonging to cells of multiplicity greater than \(r\) is at most \((r+1)W_{r+1}\), whose expectation is \(O(n/N)\mathbb E W_r\). Hence at least one exact-\(r\) label exists with probability \(1-o(1)\). The swap lemma applies to the conditional law; mixing algorithms with fixed independent weights achieves the hull. This proof leaves the boundary windows \(n\asymp N^{1-1/r}\) open, as well as useful guarantees for nonuniform real tails.

### All noninteger alpha: explicit three-tier witness
Use 3 equal-sized tiers with per-label weights proportional to \(1,2,4\). Their escort masses are proportional to \((1,z,z^2)\) with \(z=2^\alpha\). For noninteger \(\alpha>1\), set \(u=2^{\lfloor\alpha\rfloor}\), \(v=2^{\lfloor\alpha\rfloor+1}\), and \(f=(uv,-(u+v),1)\). Then \(f\cdot q_r\ge0\) at all nonnegative integers and at the infinite-power limit, but \(f\cdot q_\alpha=(z-u)(z-v)/(1+z+z^2)<0\). So the closed hull has TV gap at least
\[
  \frac{(z-u)(v-z)}{(1+z+z^2)\,[uv+u+v]}.
\]
In this family the gap is positive but need not be practically large. For \(\alpha=2.75\), exact closest-segment calculations give TV distances 0.282726 using only \(q_1\), 0.092250 through \(q_2\), and 0.001489 through \(q_3\). The latter matches the global hull distance (the witness attains the same value; the closest mixture matches the middle-to-residual supporting geometry). Therefore a tolerance of 0.03 can require access to triple collisions without requiring linear sample cost. For any fixed tolerance strictly below the unrestricted hull gap, the cap lower bound implies expected \(\Omega(N)\) via truncate-and-fallback at a sufficiently small fixed fraction of \(N\) and Markov's inequality. The project’s exact \(O(R)\) result yields the matching upper order on this family where \(R=\Theta(N)\); it does not imply a general approximate \(\Theta(R)\) result.

## Why the original general claim fails
Put masses .6 and .3 on two labels, and .1 on a uniform \(N\)-label tail. Output the empirical runner-up after \(\sqrt N\) draws. Its mass on the .3 label tends to one, while every nonnegative integer escort or mixture gives that label at most one half. This is an observed-label, equivariant counterexample. The flat tail alone cannot bound what is reachable from the head.

## Claim boundary
The theorem concerns statistical TV and physical draws, not p95 wall clock, correctness, or whether a particular token vocabulary is tiered. A fitted power hull is a parametric baseline, not a certified universal lower bound for a real histogram with all masses distinct. A cross-half diagnostic must lock the mixture weights and head set before checking the other half. The benchmark can test whether the predicted budget frontier generalizes, not establish a theorem by replay.

## Extension: arbitrary head plus a repeated-probability tail
Allow an arbitrary head H and assume the sampler is equivariant under permutations fixing H; the head can have side information. Let the tail T have tiers of size at least L_T, and define its integer laws by normalizing p^r on T only. If the sampler outputs in T with probability w, the output law is within
\[ w n/L_T+\min\{w,\binom{n}{K+1}\sum_{x\in T}p_x^{K+1}\}. \]
of a law with the original head component and tail mass w times a mixture of the first K tail laws. The same swap proof acts only within T and the high-count union bound also restricts its labels to T. This is an outer bound: arbitrary head laws in the resulting set are not claimed achievable.

Let a = q_alpha(T) and delta_T be the conditional target's distance to the fixed tail hull. Choosing the exact head and exact a gives an oracle upper bound a*delta_T on distance to the extended set. Conversely, for any candidate with tail mass w and tail conditional law v in the hull, the full TV is at least max(|a-w|, a*delta_T), by the TV reverse triangle inequality on the tail and the head's mass mismatch. Thus the extended-set oracle distance is exactly a*delta_T (with arbitrary head laws allowed). A small powered tail mass can render the geometric obstruction practically irrelevant even if delta_T is large; this is distinct from a deployable estimator's finite-budget error.
