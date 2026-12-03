# Fixed-order collision gates and a numerical competitive guarantee

Let \(p\) be an unknown probability law on a countable label universe with at least two possible labels. Write \(Z_t=\sum_xp_x^t\), \(a_j=Z_j^{1/j}\), and \(q_t(x)=p_x^t/Z_t\). Fix \(\alpha=k+\beta>1\), where \(k=\lfloor\alpha\rfloor\), \(0<\beta<1\), \(s=\alpha-1\), and \(\delta=1-\beta\). Define \(R=Z_s/Z_\alpha\). A universal sampler must terminate almost surely and return \(q_\alpha\) for every \(p\). All query costs include discarded samples. When \(1<\alpha<2\), some countable laws have \(R=\infty\). Ratio statements use \(R<\infty\).

## The collision gate

**Theorem 1 (exact cost).** Let \(J_r\) count draws through the first \(r\)-fold collision, inclusive, and let \(\mu_r=\mathbb E J_r\). In each independent attempt, draw \(X\sim q_k\) with a universal integer proposal of mean cost \(K_k(p)\). To produce one input coin for \(X=x\), read a fresh stream for \(J_r\) draws and return heads with probability \(C_{J_r}(x)/r\). Apply Mendo's \(u^\beta\) Bernoulli factory to independent copies of this coin. Accept \(X\) on success and restart on failure. The output has law \(q_\alpha\), and the mean number of raw draws is

\[
 U_r(p)=rR+(r/\mu_r)^\beta\,(Z_k/Z_\alpha) K_k(p). \tag{1}
\]

*Proof.* The waiting time for \(r\) copies of any positive-mass label has finite mean and bounds \(J_r\). For any label \(x\), the event \(J_r\ge i\) is measurable before the \(i\)-th draw. Thus \(\mathbb E C_{J_r}(x)=p_x\sum_{i\ge1}\mathbb P(J_r\ge i)=p_x\mu_r\), and the coin probability is \(u_x=\mu_r p_x/r\). On trial \(j\) of Mendo's factory, accept on heads. After tails, reject with probability \(\beta/j\) and otherwise continue. Conditional on the proposed \(x\), its expected number of coins is
\[
 \sum_{j\ge0}(1-u_x)^j(1-\beta)_j/j!=u_x^{\beta-1}.
\]
Here \((a)_j\) is the rising factorial. The first heads terminates the factory, so the acceptance probability is \(u_x^\beta\). Every requested collision block is generated after its request and hence contributes \(\mu_r\) in expectation. The attempt success probability is \((\mu_r/r)^\beta Z_\alpha/Z_k>0\), and its conditional accepted mass at \(x\) is proportional to \(p_x^\alpha\). Its expected cost is \(K_k+r^{1-\beta}\mu_r^\beta Z_s/Z_k\). Summing expected costs over independent attempts gives (1), including infinite means. Every attempted gate terminates almost surely. This proves eventual exactness also when \(R=\infty\). For computable \(\beta\), comparisons of known probabilities to a random uniform real implement the internal coins almost surely, with direct rational formulas when \(\beta\) is rational. ∎

The independent block produces a probability proportional to \(p_x\). The complete factory produces one proportional to \(p_x^\beta\). The original ICLR submission, Theorems 1–2 and Lemma 5, gives
\[
 g_j/a_j\le\mu_j\le j/a_j,\qquad g_j=(j!)^{1/j}\Gamma(1+1/j),
\]
and an integer CFTP proposal satisfying \(\mu_k\le K_k\le B_k\mu_k\) with finite \(B_k\) depending on \(k\). For this proposal, (1) and \(a_k^s\le Z_s\) imply \(U_k/R\le k(1+B_k)\). For \(k=r=1\), \(U_1=(1+Z_\beta)/Z_\alpha\le2R\).

## The minimal fixed order

**Theorem 2 (all-law exponent).** Suppose \(K_k(p)\le C'_k/a_k\) on every law. For every fixed integer \(r\ge k\), \(U_r=\Theta_{\alpha,r}(R)\) on all laws. For fixed \(1\le r<k\), let
\[
 \eta=\frac{\beta(s-r)}{r(s-1)}.
\]
Then \(\sup_{p:R(p)\le u}U_r(p)=\Theta_{\alpha,r}(u^{1+\eta})\) as \(u\to\infty\). The lower-bound family applies to every universal integer proposal. These statements pertain to the fixed-order gate of Theorem 1.

*Proof.* Define \(H=a_r^\beta a_k^{k-1}/Z_s\). Every universal integer proposal must wait for a \(k\)-fold witness. The collision-time inequalities and (1) give
\[
 g_k H\le U_r/R-r\le C'_k(r/g_r)^\beta H. \tag{2}
\]
If \(r\ge k\), monotonicity of sequence power means gives \(a_r\le a_k\) and \(a_k^s\le Z_s\), so \(H\le1\). Equation (1) gives \(U_r\ge rR\). The implied constant cannot be independent of \(r\).

For \(r<k\) we have \(1\le r<s<k\). Interpolation between orders 1 and \(s\), together with monotonicity above \(s\), gives \(a_r\le Z_s^{(r-1)/[r(s-1)]}\) and \(a_k\le Z_s^{1/s}\). Therefore
\[
 H\le Z_s^{-\beta(s-r)/[rs(s-1)]}\le R^\eta.
\]
The last step follows from \(Z_s^{1/s}\ge p_{\max}\ge1/R\). For sharpness, give one label mass \(b\downarrow0\) and split its complement equally among \(\lceil b^{-s/(s-1)}\rceil\) labels. Then \(Z_s\sim2b^s\), \(Z_k\sim b^k\), \(Z_\alpha\sim b^\alpha\), and \(Z_r\asymp b^{s(r-1)/(s-1)}\), including \(r=1\). Substitution into (2) yields \(R\sim2/b\) and \(U_r/R-r\asymp R^\eta\). Taking \(b=3/u\) gives the asserted worst-case lower bound for all sufficiently large \(u\). ∎

For a uniform law on \(N\) labels, (1) reduces to \(rN+\Theta_{\alpha,r}(N^{1-1/k+\beta/r})\). This family's exact integer threshold is \(r\ge\lceil k\beta\rceil\). The all-law threshold is \(k\). For fixed \(r,k\), constants in these order statements may depend on the stated parameters.

## What a tenfold comparison would require

**Proposition 3 (point-mass obstruction).** At a point mass, the optimum over universal exact samplers is \(h=\lceil\alpha\rceil\). Consequently a uniform bound \(\mathbb ET\le10\delta R\) is impossible when \(h/\delta>10\), including \(\alpha=11/4\), where the ratio is 12.

*Proof.* A positive-probability finite word on which a sampler outputs \(x\) after \(j<h\) occurrences of \(x\) would still have probability of order \(\varepsilon^j\) when \(p_x=\varepsilon\) and all its other observed labels retain positive fractions of the remaining mass. The target gives \(x\) mass \(O(\varepsilon^\alpha)\), which contradicts exactness. A second possible label accommodates the same perturbation of an all-\(x\) word. Countability of finite words handles randomized procedures. The matching upper bound at a point mass uses all-equal integer rejection followed by a fresh match-only Mendo gate. Every attempt succeeds there and costs exactly \(k+1\). ∎

The stronger general lower bound used below is
\[
 L(p)=\delta R+\alpha\sum_{x:p_x>0}q_\alpha(x)^2/p_x.
\]
For completeness, multiply \(p_x\) by \(t>1\) and renormalize. Conditional on output \(x\), the stopped likelihood ratio \(t^{C_T(x)}[1+(t-1)p_x]^{-T}\) has mean \(t^\alpha/[1+(t^\alpha-1)q_\alpha(x)]\). The witness \(C_T(x)\ge h\) and Jensen's inequality give the conditional lower bound in `WALD_CONSTANTS.md` lines 34–37. Its \(t\downarrow1\) limit is \((\delta+\alpha q_\alpha(x))/p_x\). Averaging proves \(\mathrm{OPT}\ge L\).

**Proposition 4 (finite-input certificate obstruction).** At \(\alpha=11/4\) and the uniform law on 256 labels, every universal square proposal in the order-two gate satisfies \(U_2/L>11.1109\). At 2,048 labels, even taking the maximum of \(L\), the first-three-collision lower bound, and the supremum of all single-label conditional tilts with \(t>1\) leaves the ratio above 10.6949.

*Proof.* For a uniform law on \(N\) labels, \(R=N\), \(L=N/4+11/4\), and \(K_2\ge\mu_2=\sum_{i=0}^N (N)_i^{\mathrm{fall}}/N^i\). Thus \(U_2/N\ge2+(8\mu_2/N)^{1/4}\). For \(N=256\), this gives \(U_2/L\ge11.110983812899816\ldots\). Fourth powers certify the inequality with rational arithmetic.

For \(N=2048\), write \(m=N-1\) and \(L_0=N/4+11/4\). The uniform one-label tilt is
\[
 L(t)=\frac{\delta\log t+\log((m+t^\alpha)/N)}{\log((m+t)/N)}.
\]
Subtract its numerator from \(L_0\log((m+t)/N)\). The difference vanishes at 1 and its derivative has the sign of \(\delta m(t-1)+\delta(t^{\alpha+1}-t)-h(t^\alpha-t)\). For \(t\ge h/\delta=12\), its last two terms sum to a nonnegative quantity. For \(1<t<12\), \(h(t^\alpha-t)/(t-1)\le h(\alpha-1)12^{\alpha-1}<\delta m\). Hence \(\sup_{t>1}L(t)=L_0\), with the limit at 1. Also \(\mu_3\le3N^{2/3}<L_0\). The rational birthday sum above gives \(U_2/L_0>10.6949\). This compares an algorithm with specific certificates, and leaves room for stronger lower bounds on the true optimum. ∎

## An explicit guarantee for the actual square CFTP proposal

**Theorem 5 (square CFTP).** Write \(M\) for the number of collision maps used by the ICLR square CFTP algorithm and put \(\rho=(1+e^{-2})/2\). On all countable laws,
\[
 \mathbb E M\le B=\frac{15}{4}+\frac{\pi\rho^2}{2(1-\rho)}<4.921.
\]
In particular, the square CFTP proposal satisfies \(K_2\le B\mu_2\). For \(2<\alpha<3\), its order-two Wald extension satisfies \(U_2/R\le2(1+B)<11.842\). At \(\alpha=11/4\), it satisfies \(U_2/\mathrm{OPT}<27.17\).

*Pair contraction.* In one square collision map, two distinct inputs \(x,z\) remain distinct precisely when at least one lies in the set \(A\) of seen nonwinners. In the Poissonized construction, let \(t\) be the time of the earliest second occurrence outside the pair, taking infinity when necessary. It is independent of the two within-pair processes. Set \(v=t(p_x+p_z)\), \(q=2p_xp_z/(p_x+p_z)^2\), ignoring a pair of zero combined mass, which merges surely. If neither label repeats by \(t\) but at least one appears, the contribution to survival is \(e^{-v}(v+qv^2/2)\). If a within-pair repeat happens first and the other label has been seen, the first two merged-process marks differ and the third arrival precedes \(t\). Its contribution is \(q[1-e^{-v}(1+v+v^2/2)]\). Thus pair survival conditional on \(t\) is
\[
 v e^{-v}+q[1-(1+v)e^{-v}]\le\tfrac12[1+(v-1)e^{-v}]\le\rho.
\]
The maximum in the last expression is at \(v=2\). The expression extends to \(t=\infty\) by its limit.

*Mean image after two maps.* Write \(S\) for one block's seen set. Applying two independent maps forwards yields an image \(I_2\) contained in the second winner and \(S_1\cap A_2\). Consequently \(\mathbb E(|I_2|-1)\le\sum_i\mathbb P(i\in S)\mathbb P(i\in A)\le\mu_2\mathbb E\sum_{i\in A}p_i\). The last inequality is the stopped-count bound. Let \(V\) denote the first Poissonized repeat time, with survival \(e^{-\Phi(t)}=\prod_i e^{-p_it}(1+p_it)\) and hazard
\[
 H(t)=\Phi'(t)=\sum_i\frac{p_i^2 t}{1+p_i t}.
\]
This is increasing and concave. Its defining sums and required derivatives converge on compact intervals by domination with finite power sums. Conditional on \(V=t\) and winner \(j\), every other Poisson count is at most one. Its conditional probability of being one is \(p_i t/(1+p_i t)\), by independent competing-process densities. Therefore \(\mathbb E\sum_{i\in A} p_i\le\mathbb EH(V)\).

The variable \(Y=\sqrt{2\Phi(V)}\) has the standard Rayleigh distribution, and integration of the density \(He^{-\Phi}\) gives \(\mu_2=\mathbb EV=\mathbb E[1/H(V)]\). Since \(H(0)=0\) and \(H'\) decreases, \(H(t)^2=2\int_0^t H(u)H'(u)du\ge2H'(t)\Phi(t)\). Hence \(H(t)/\sqrt{2\Phi(t)}\) decreases. For two independent copies ordered by \(V_1\ge V_2\), the ratio \(H(V_1)/H(V_2)\) lies between 1 and \(Y_1/Y_2\). Applying the increasing function \(z+z^{-1}\) on \([1,\infty)\) and taking expectations over both orderings gives
\[
 \mu_2\mathbb EH(V)\le\mathbb EY\,\mathbb E[Y^{-1}]=\pi/2.
\]
Both Rayleigh moments on the right are \(\sqrt{\pi/2}\). This proves \(\mathbb E(|I_2|-1)\le\pi/2\).

*Probability of two-map coalescence.* Color each item of an IID stream red or blue independently and fairly. The two color subsequences are independent IID copies of \(p\). Stop the uncolored stream when two labels have each appeared twice, or one has appeared four times. The multiplicities of the repeated labels can only be \((2,2),(3,2),(4)\). Conditional on the uncolored record, the colors remain independent. For \((2,2)\), both pairs are monochromatic with opposite colors with probability \(1/8\). For \((3,2)\), the double is all red and at least two of the triple are blue with probability \(1/8\). For \((4)\), exactly two of each color occur with probability \(3/8\). In every listed event both color streams have already seen a repeat, and the red block's seen set is disjoint from the blue block's nonwinners. The forward two-map composition is constant. In particular, \(\mathbb P(|I_2|>1)\le7/8\).

*Summation.* Anchoring any finite image at one of its labels, the pair bound implies \(\mathbb E[|I_{m+1}|-1\mid I_m]\le\rho(|I_m|-1)\). Reversing any fixed number of IID maps preserves their joint law, and backward constancy is absorbing. Thus \(\mathbb P(M>2+j)\le\min(7/8,(\pi/2)\rho^j)\). Use \(7/8\) for \(j=0,1\) and the geometric series from \(j=2\). This yields \(B=4.920820757120081\ldots\). The formula \(K_2=\mu_2\mathbb EM\) is the original stopped-block cost identity.

*Paired fractional comparison.* Define \(D=Z_{2\alpha-1}/(Z_\alpha Z_s)\). For \(k\ge2\), let \(w_x=p_x^s/Z_s\), \(a=k/s\in(1,2]\), \(b=\alpha/s>1\). Nonnegative covariance for the increasing functions of \(w_X\), \(X\sim w\), gives \(D=(\sum w^{b+1})/(\sum w^b)\ge\sum w^2\). Concavity of \(z^{a-1}\) gives \((\sum w^a)^{1/a}\le(\sum w^2)^{(a-1)/a}\). Thus \(a_k^s/Z_s\le D^{\delta/k}\). Taking the actual proposal block bound \(B\), (1) and \(\mu_k\le k/a_k\) imply for \(k=2\)
\[
  U_2/\mathrm{OPT}\le U_2/L\le 2\frac{1+B D^{\delta/2}}{\delta+\alpha D}.
\]
For \(\alpha=11/4\), bound \(B<4921/1000\), put \(z=5562/10000\), and take the tangent to \(D^{1/8}\) at \(D=z^8\). The numerator is bounded above by \(2+(7/4)(4921/1000)z+(4921/1000)D/(4z^7)\). Its intercept divided by \(1/4\) is 27.1594214 and its slope divided by \(11/4\) is less than 27.167132. Both are below 27.17 by rational arithmetic. The scalar maximum using unrounded \(B\) is about 27.159403. ∎

## Audit of the current repository proofs

Checked against commit `23f0cd799d729bb7df8fb43de9059873f4896a09`. The formula and profile examples in the numerical plan predated these two documents.

| File and lines | Result of the independent check |
|---|---|
| `WALD_FIXED_ORDER.md` 7–20 | Correct quantifiers for fixed \(r\), finite \(R\), a collision-scale integer proposal and the particular Wald architecture. |
| Same file, 22–41 | Both sequence-norm inequalities and the direction of \(R\ge Z_s^{-1/s}\) are correct. Lines 40–41 switch from the normalized expression to the unnormalized proposal term. |
| Same file, 43–65 | The balanced head-and-tail family agrees with (2). The Poisson block upper bound includes all queries after restoring discarded head draws. The worked exponents \(13/12\) and \(7/4\) are correct. |
| `WALD_CONSTANTS.md` 14–37 | The raw-cost identity, optimality of Mendo's fixed coin subproblem and the three lower certificates hold. Factory optimality requires exactness throughout the coin-bias domain. Proposition 4 tests the full collection of certificates. |
| Same file, 39–66 | The covariance and concavity arguments are valid. Lines 48–57 recover the ICLR paper's existing collision-time upper bound. |
| Same file, 68–83 | The 27.5 bound assumes a block constant \(B=5\). Its numerical conditional conclusion and its large-uniform \(8+o(1)\) statement are correct. Theorem 5 now verifies \(B<5\) for the specific CFTP implementation and makes the 27.17 certificate unconditional. |

The accompanying `check_gate.py` and `check_gate.out` provide exact terminal-state calculations of the stopped coin, a rational certificate for Proposition 4, precision-controlled checks on the worst-case family, and validation of Theorem 5's elementary constants. The numerical order-check script on `claude/polish-plan-20261203` uses \(1/a_k\) as a surrogate for the proposal cost and a trapezoidal rule for \(\mu_r\). Some counts in its grid are nonintegral. The sharpness proof here uses integer support sizes.
