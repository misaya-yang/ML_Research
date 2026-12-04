# Exact probability powering from samples: integer thresholds, fractional spectra and shared draws

One observes an IID stream with unknown law \(p\) on a countable alphabet. A procedure may compare labels and use independent randomness. For \(a>1\), it must stop almost surely at every input and return \(x\) with probability \(q_a(x)=p_x^a/Z_a\), where \(Z_t=\sum_xp_x^t\). Write \(\mathcal C_a(p)\) for the infimum of its expected draw count at the specified input over all such procedures. All pilot draws, failed gates and restarts contribute. Set \(h=\lceil a\rceil\), \(d=h-a\) and \(R=Z_{a-1}/Z_a\). Internal computation has zero sample cost. For ordinary fair-bit algorithms the exponent is computable and its integer branch is specified. Arbitrary real parameters have the corresponding parameter-oracle interpretation.

## 1. The phase transition on equal masses

**Theorem 1 (PROVEN).** For \(N\ge2\), put \(H=hN/(N^{1/h}-1)\). Then
\[
 (H+dN)/145\le\mathcal C_a(U_N)\le64H+4dN.
\]
At a point mass the optimum is exactly \(h\). One full-domain procedure attains \(60000(H+dN)\) simultaneously over all support sizes. For fixed noninteger \(a\), the cost is linear in \(N\). Along \(a=3-1/N\), the cost is of order \(N^{2/3}\). This rules out a lower bound \(cN\) with a positive constant uniform in the fractional part.

A finite return of \(x\) requires at least \(h\) occurrences of \(x\). Shrinking its mass to zero would otherwise make the probability of that particular transcript exceed the target. A one-atom tilt gives the independent \(dN\) term. A two-type batch uses an \(h\)-match or an \((h-1)\)-match with one unrestricted position. Deleting the same number of positions in both cases gives a common normalization for two Gamma-clock acceptance probabilities that sum to the fractional power. This also treats the regime \(h\gg\log N\), in which the integer term grows as \(Nh^2/\log N\). [Complete proof and constants](uniform_phase.md)

## 2. Unequal masses can move the threshold in either direction

Define the integer functional at order \(t\) using \(m=\max_i p_i\), \(s=Z_t^{1/t}\), \(u=m^t/Z_t\). On \(u\le1/2\), take \(F_t=t/(s-m)\); on \(1/2<u<1\), take
\[
 F_t=m^{-1}\max\{t,t^2/[1+\log(u/(1-u))]\}.
\]
At a point mass set \(F_t=t\). For integer \(k\ge2\), \(F_k/12\le\mathcal C_k\le265F_k\). A uniform law and a geometric law each admit the extension \(\mathcal C_{h-d}\asymp F_h+dR\) with absolute constants. [Integer proof](C1_C6_INTEGER_PROOF.md) · [Geometric and regular spectra](all_h_regular_spectra.md)

**Theorem 2 (PROVEN).** For \(h\ge32\), \(0<d<1\), \(0\le\theta\le d\), put \(N=\lceil h^{h-\theta}\rceil\), \(m=(1+N/h)^{-1}\). Give one label mass \(m\) and each of \(N\) other labels mass \(m/h\). There are absolute constants, simultaneous over all three parameters, such that
\[
 \mathcal C_{h-d}(p)\asymp \frac{h^2}{m[1+(d-\theta)\log h]},\qquad
 F_h(p)+dR\asymp\frac{h^2}{m[1+\theta\log h]} .
\]
A single universal sampler attains the first scale on the entire family. In terms of \(D=\log(1+N/h^{h-d})\), explicit bounds are
\[
 \frac{\log2}{48(e-1)}\frac{h^2}{mD}\le\mathcal C_{h-d}(p)
 \le 5400\frac{h^2}{mD}.
\]
Indeed \(D/a\le1\), \(a\ge h/2\), and the real-power tilt gives \((\log2/12)a/[m(e^{D/a}-1)]\). For the upper bound, identify a frequent label by the first \(32h\)-fold collision, estimate its mass from the collision time, and assign separate verification clock rates to that label and the rest. The normalization after deleting a ticket remains common to both ticket types. The integer comparison follows by evaluating the two power sums. At \(\theta=0\) the upper-integer candidate overestimates cost, and at \(\theta=d\) it underestimates cost. The worst possible *overestimate* of that candidate over all spectra lies between \((1+d\log h)/1400\) and \(3001(1+d\log h)\). [Two-tier proof](P5_REVERSE_SEPARATION.md) · [Adaptive upper bound](P5_ADAPTIVE_TWO_TIER.md) · [All-spectrum one-sided distortion](P5_SHARP_UNIFORM_DISTORTION.md)

## 3. An exact variational characterization on arbitrary inputs

**Theorem 3 (PROVEN, variational).** At noninteger \(a\), the pointwise sample complexity in the unrestricted statistical decision-rule model equals \(\sup_b L_b(p)\). Each level is a finite linear program on histograms. It has at most $\sum_{t=1}^b\lfloor\sqrt{2t}\rfloor\,\mathsf p(t)$ variables, where $\mathsf p(t)$ counts the partitions of $t$. A one-position hypergeometric deletion enforces consistency across depths. Its constraints are independent of the evaluated law. The objective coefficients use only \(Z_1(p),\ldots,Z_b(p)\). Each \(L_b(p)\) is a certified lower bound for ordinary computable samplers. The version with finitely described algorithms uses an additional finite description-length constraint and iterated limits. [Histogram program](histogram_lp.md) · [Exactness proof](finite_lp_pointwise.md) · [Computable formulation](EFFECTIVE_LP.md) · [Finite-prefix completion](RESIDUAL_FACTORY.md)

The finite tests bound the probability mass already given to each possible output. Compactness alone produces a rule that may fail to finish at other inputs. To obtain the upper bound, add a summable random delay, then at sparse checkpoints independently test whether a short copy of the rule is still running unusually often. When that happens, finish with a fresh draw from the exact residual law. At every defective input a checkpoint detects positive limiting survival. At a finite-cost input, the extra mean cost can be made arbitrarily small, including the draws used for the tests. Every finite stopping prefix has an explicit residual sampler: insert \(h\) copies of the proposed label into uniformly chosen positions, compensate for the number of possible such insertions, and apply a linear Bernoulli factory with known slack. This is the step that makes an LP lower certificate sharp as a variational limit.

The resulting functional takes \(F_k\) at an integer and the appropriate hierarchy value at a noninteger. It has constants \(1/12\) and 265 for the corresponding pointwise optimum, with equality to the fractional branch's value. The description-constrained formula enumerates finite programs for coefficient tables, and can be expensive even at one depth. Neither version proves that the elementary candidate \(F_a+dR\) gives matching bounds, a quantitative rate of convergence, or one sampler achieving universal competitive ratio on all inputs. These distinctions govern which claim can be used as the paper headline.

## 4. Fractional gates and their constants

**Theorem 4 (PROVEN).** If \(a=k+\beta\), \(0<\beta<1\), an order-\(r\) stopped-collision gate attached to an exact order-\(k\) proposal has mean
\[
 U_r=rR+(r/\mu_r)^\beta (Z_k/Z_a)K_k.
\]
Here \(K_k\) is the proposal mean. For fixed \(a\) the least order in this architecture achieving \(O_a(R)\) on all laws is \(k\). For \(r<k\) its worst-case exponent in \(R\) is \(1+\beta(a-1-r)/[r(a-2)]\). For unrestricted samplers with finite mean the exact single-output score identity is
\[
 E T=dR+a\sum_iq_i^2/p_i+\sum_i(q_i/p_i)E[N_i-h\mid X=i].
\]
The final term counts additional hits on the eventual output. It is nonnegative. [Gate and order proof](gate_theory.md) · [Explicit finite constants](finite_order_constants.md) · [Conditional score proof](conditional_score.md)

At \(a=11/4\) the actual order-two CFTP–Wald implementation costs less than \(21.8\mathcal C_{11/4}\) on every law. An exact rational interval calculation certifies the last factor. The requested uniform tenfold ratio against the unrestricted optimum is false as the exponent varies: take \(N=10^{12}\), \(a=3-1/N\). The gate pays at least \(2N\); Theorem 1 gives \(\mathcal C_a\le192N/9999+4\), a ratio above 104. Comparing just C2 and C3 fails even at fixed \(11/4\): a point mass has \(dR=1/4\), optimum 3 and this implementation costs 4. At this fixed exponent the ratio of the implementation to the true optimum could still be below ten. [Fixed-exponent proof](FIXED_11_4_BOUND.md)

## 5. How much the original collision map costs

**Theorem 5 (PROVEN).** If \(B_{p,k}\) counts maps in the ICLR algorithm, then
\[
 \lim_{k\to\infty}\left(\sup_p E B_{p,k}\right)^{1/k}
 =\exp[(\log3+a_*)/2]=2.083988804122976940\ldots,
 \quad 3a_*-2-2\log a_*-\log3=0,\quad 1/3<a_*<1/2 .
\]
A sequence of uniform inputs attains this rate. The same limit applies to the worst ratio of its expected draw cost to \(\mu_k\). For the upper bound, follow the mass under \(q_k\) of a preimage under the random map. Its variance measures the average one-step merger probability across a split of the support. After \(k\) initial maps each label's image-inclusion probability is at most \([k^k+(k-1)4^k]q_k(i)\). This turns mass contraction into a full-image bound, even on an infinite support. Splits with unusually little contraction must concentrate on two close mass scales. Three inequalities at those scales yield the scalar maximization above. [Entire all-law upper proof](CFTP_ALL_LAW_RATE.md) · [Matching lower construction](CFTP_EXPONENTIAL_RATE.md)

## 6. Sharing samples

**Theorem 6 (PROVEN).** The optimal expected draw cost of a vector with law \(q_k^{\otimes M}\) lies in \([MF_k/12,265MF_k]\) for integers \(k\ge2\). At a hard budget \(n\), let \(l=n-kM\). For \(l<0\) exact conditional delivery has zero probability. For \(l\ge0\) its sharp maximum is
\[
 Z_k^M\max_{g\ge0}\sum_{\lambda\vdash l}g_\lambda m_\lambda(p),\qquad
 \sum_{|t|=M,\;kt\le c}{M\choose t}g_{[c-kt]}\le {n\choose c}\quad(c\vdash n).
\]
Here brackets denote a histogram's partition and \(m_\lambda\) the monomial symmetric function. At \(l<k\) all coordinates have simultaneous explicit optima. At \((k,M,n)=(2,1,7)\), the best delivery probability on three equal labels is \(196/243\). Requiring simultaneous optimality on a point mass lowers it to \(195/243\). For every noninteger power, no bounded-budget rule can have positive exactly conditional delivery on any law. [Tensorized lower bound](P6_JOINT_OUTPUTS.md) · [All budgets, formulas, counterexample and proof](hard_budget_frontier.md)

## 7. Behavior just to the right of an integer

For every fixed non-point-mass countable law there is a positive explicit width \(\beta_0(p)\) independent of \(k\) such that, simultaneously for \(k\ge2\) and \(0<\beta\le\beta_0(p)\),
\[
 (\log2)^2[F_k+(1-\beta)R]/48
 \le \mathcal C_{k+\beta}(p)\le730[F_k+(1-\beta)R].
\]
It suffices that \(\beta\le1/2\) and the ratios of both the order-\(k\) total power sum and its normalized off-head counterpart to their order-\(k+\beta\) values be at most \(e\). Log convexity makes order two sufficient to check these ratios. This identifies a constructive all-order region for every fixed countable spectrum. More generally, \((\log2/24)(F_a+dR)\) is an analytic lower bound at every noninteger power on every input. [Explicit positive width and proof](ENDPOINT_COUNTEREXAMPLE.md) · [All-real lower certificate](ARBITRARY_LOWER.md)

On the opposite side, at $a=3-d$, a head of mass $t=\exp(-1/d^2)$ and a flat tail of $\lceil t^{-(2+d/2)}\rceil$ atoms give $\mathcal C_{3-d}\asymp dR$ although the previous logarithmic upper certificate is of order $R$. The unequal-rate analysis charges the expensive clock at a misidentified tail atom using its actual probability of invocation. [Gray-tail proof](P5_GRAY_TAIL.md)
