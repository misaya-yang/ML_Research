# Exact product sampling from two sample oracles

## What a query buys

Two independent streams produce IID labels of unknown laws \(p,q\) on a common, countable alphabet. The alphabet can contain unseen labels. The single-output goal is
\(\pi_i=p_iq_i/Z\), \(Z=\sum_i p_iq_i>0\).
The algorithm chooses its next source adaptively and may use private randomness. It must terminate almost surely and be exact on **every** such pair. Count all oracle draws, including rejected attempts. Density access, a support list, a promise that the sources are uniform, and shared amortization across outputs are stronger interfaces. Internal computation and random bits are free in this query model.

## The cost determined by overlap and peak mass

Write \(m=\max(\|p\|_\infty,\|q\|_\infty)\), \(r=m/\sqrt Z\), \(L=\log(e/m)\), with natural logarithms. Define \(s\) as the smallest \(u\ge\max(1,r)\) satisfying

\[
u^2\log(eu/r)\ge L .
\]

**Theorem (draft).** One algorithm, given neither \(m\) nor \(Z\), uses \(O(s/\sqrt Z)\) expected queries on every input. For every feasible pair of parameter values, the worst input with those values requires \(\Omega(s/\sqrt Z)\) expected queries from every universally exact algorithm. The constants are absolute. The lower bound at fixed parameters compares the algorithm against alternatives on which it must also be correct. Giving the algorithm a promise that its input belongs to the parameter class changes this model.

The elementary per-input necessities are \(\Omega(\max(1,r)/\sqrt Z)\). The additional factor in the theorem is necessary on some inputs with the same parameters. In particular, for two uniform supports of size \(N\) with \(k\) shared labels, the sharp cost on **each such input** is \(\Theta(Nd/\sqrt k)\), where \(d^2\log(e d\sqrt k)=\log(eN)\). For \(k=1\) this is \(\Theta(N\sqrt{\log N/\log\log N})\) as \(N\to\infty\). For \(k=N^\gamma\), any fixed \(0<\gamma\le1\) gives \(\Theta_\gamma(N/\sqrt k)\). The proof for every uniform input is recorded separately. [Flat-support proof](../../experiments/pro_screen/a1/flat_intersection_proof.md)

## Exact output and upper bound

Draw \(t\) fresh labels from each source. Let \(a_i,b_i\) count their labels, and \(C=\sum_i a_i b_i\). If \(C=0\), reject this batch. Otherwise choose one of the \(C\) equal-label position pairs uniformly. Delete its two samples and form the remaining collision count \(C'\) and maximum total occupancy \(M'=\max_j(a'_j+b'_j)\), taking zero for an empty batch. Accept its label with probability \(C/D\), where \(D=C'+1+M'\). If necessary start a fresh batch, using sizes \(1,2,4,\ldots\).

Restoring a matching pair of label \(j\) gives exactly \(C'+1+a'_j+b'_j\) collisions. Maximizing this expression gives \(D\), so \(C/D\le1\). An individual matching position pair is selected and accepted with probability \(1/D\). Before either label is revealed, the remaining samples are independent of both. Thus the unconditional single-batch probability of outputting label \(i\) is \(t^2p_iq_i\,\mathbb E[1/D]\). Conditioning on acceptance gives \(\pi\) at every stage. The implementation selects the edge and performs the acceptance test with integer random tickets. [Sampler](../../experiments/pro_screen/product_batch/sampler.py)

This is an equality-specific instantiation of ensemble rejection sampling. Algorithm 4 of Deligiannidis, Doucet and Rubenthaler gives the candidate-selection and leave-out envelope construction. The termwise upper bound for the two-position equality potential is \(C'+2t-1\). Simultaneously reinserting the same label in both positions gives the tighter occupancy bound above. The argument for exactness is inherited from this construction. The statistical question here is its oracle complexity and the price any universal algorithm must pay. [Ensemble rejection sampling](https://arxiv.org/abs/2001.09188)

Let \(M_h\) be the peak total count in two samples of size \(h\). Jensen's inequality gives a success probability

\[
P_t \ \ge\ \frac{t^2 Z}{1+(t-1)^2 Z+\mathbb E M_{t-1}}.
\]

To bound the maximum on a countable alphabet, the count \(X_i\) in a fixed slot is a sum of independent indicators with mean \(\lambda_i=(t-1)(p_i+q_i)\le2tm\). For integer \(h\ge1\), the factorial moment bound gives

\[
\Pr(M_{t-1}\ge h)\le\sum_i\mathbb E\binom{X_i}{h}
\le\frac{\sum_i\lambda_i^h}{h!}
\le\frac1m\left(\frac{2etm}{h}\right)^h.
\]

Here \(\sum_i\lambda_i\le2t\). Set \(v=t\sqrt Z\), take any \(v\ge A s\) with a sufficiently large absolute \(A\), and put \(h_0=\lceil v^2/8\rceil\). Then \(h_0/(2etm)\ge e s/r\), and \(h_0\log(h_0/(2etm))\ge2L\). Beyond \(h_0\) the displayed tail bound decreases at least geometrically with ratio \(1/2\). Consequently \(\mathbb E M_{t-1}\le v^2/8+3\). Substitution gives \(P_t\ge3/4\) at every such size. The cost up to the first such dyadic size is \(O(s/\sqrt Z)\). Each later stage costs twice as much and is reached with at most one quarter the preceding probability. This proves termination, finite expected cost, and the upper bound without knowledge of \(s\).

## Lower bound

**Witness and marginal frequency.** A universally exact algorithm cannot output a label without observing it in both streams. A finite stopping transcript missing the label on one side remains possible on an alternative that excludes it on that side and has some other overlap. The alphabet is unrestricted and the alternative can retain positive mass on every observed label. Taking a positive-probability transcript and the same internal randomness proves the assertion. Hence \(\Pr(T\le t)\le t^2Z\), by a union bound on the first \(t\) samples from each source. This gives \(\mathbb E T=\Omega(1/\sqrt Z)\).

For \(q_i>0\), the expected number of \(i\)'s drawn from \(q\) is \(q_i\mathbb E N_q\). This follows by summing over queried positions, since the decision to query a position precedes its value. It is at least \(\pi_i\). For \(q_i=0\), change \(q\) to \((1-\epsilon)q+\epsilon\delta_i\). A shared-tape coupling produces a different transcript before the base algorithm stops with probability at most \(\epsilon\mathbb E N_q\). The alternative's probability of outputting \(i\) is \(\epsilon p_i/[(1-\epsilon)Z+\epsilon p_i]\). Letting \(\epsilon\) decrease to zero gives the same bound \(\mathbb E N_q\ge p_i/Z\). Swapping the two sides yields \(\mathbb E N_p\ge\|q\|_\infty/Z\). These facts already prove the theorem wherever \(s=O(\max(1,r))\).

**Corollary for equal query allocations.** If \(\mathbb E N_p=\mathbb E N_q\), these two one-sided inequalities imply \(\mathbb E T\ge 2m/Z\). Independent pairs have exact cost \(2/Z\). Consequently even an ideal universally exact balanced sampler can save at most a fraction \(1-m\) on that input. Our dyadic algorithm uses equal numbers pathwise. Across an equally weighted collection of inputs its maximum possible fractional saving is \(1-\sum_i m_i/Z_i\,/\,\sum_i 1/Z_i\). This bound can be evaluated on frozen neural probabilities without another oracle draw. [Measured cost ceilings](../../results/pro_screen/product_batch/query_floor_summary.json)

**A difficult input at fixed \(m,Z\).** The remaining case is where \(s/\max(1,r)\) grows. It suffices to handle \(m\le1/8\) and \(Z\le m/4\). Larger \(m\) bounds \(L\) by a constant. If \(Z>m/4\), then \(r<2\sqrt m\) and \(u=2\) satisfies the defining inequality. Also \(s>\max(1,r)\) implies \(s^2\log(e s/r)=L\).

Make \(\lfloor Z/m^2\rfloor\) shared atoms of mass \(m\) in both sources, plus a shared atom of mass \(\sqrt{Z-\lfloor Z/m^2\rfloor m^2}\) if the remainder is positive. Their total mass \(S\le Z/m+m\le3/8\). On each side put \(N=\lfloor(1-S)/m\rfloor=\Theta(1/m)\) private atoms of mass \(m\), plus a private remainder if needed. Use disjoint labels for the two private sets. This gives the requested \(m,Z\) exactly.

Pick \(J\) uniformly from the \(N\) private atoms on the \(p\) side and define alternatives

\[
p^J=(1-\delta)p+\delta e_J,\quad q^J=(1-\eta)q+\eta e_J,\quad
t=\lfloor a s/\sqrt Z\rfloor,\quad \eta=1/(64t),\quad \delta=64tZ,
\]

for a sufficiently small fixed \(a>0\). In the unbounded case \(t\ge1\). Since \(s^2\le L\) and \(ZL\le m\log(e/m)\le1\), we may ensure \(\delta\le1/2\). The new atom has product weight at least \(\delta\eta=Z\). The old shared set retains total product weight at most \(Z\). Every alternative therefore outputs \(J\) with probability at least \(1/2\), while the base must always output an old shared label.

**Indistinguishability of the first \(t\) draws.** Coupling the \(q^J\) tape to base \(q\) costs at most \(t\eta=1/64\) in total variation. This holds for each \(J\). For the remaining \(p\) tape write \(L_j=d(p^j)^{\otimes t}/dp^{\otimes t}\). The one-draw KL divergence satisfies

\[
D_{\rm KL}(p^j\|p)\le2\delta\log(1+\delta/m).
\]

For \(\delta\le m\) this follows from \(\chi^2(p^j,p)\le\delta^2/m\) and \(\log(1+x)\ge x/2\) on \([0,1]\). For \(\delta\ge m\), keep just the positive log-likelihood term at \(j\), whose mass is at most \(m+\delta\le2\delta\). It follows that \(tD_{\rm KL}\le128a^2L\), using \(s/r\ge1\), \(64a\le1\) and the equality defining \(s\).

Truncate \(L_j\) at the event \(L_j\le\sqrt N\), setting it to zero outside that event. Under \(p^j\) the discarded mass is at most
\(\epsilon=2(tD_{\rm KL}+1/e)/\log N\), since \(\mathbb E_j[(-\log L_j)_+]\le1/e\). For distinct \(j,h\) one has \(\mathbb E_0 L_j L_h=(1-\delta^2)^t\le1\). Each diagonal truncated second moment is at most \(\sqrt N\). The truncated mixture likelihood therefore has mean at least \(1-\epsilon\) and second moment at most \(1+N^{-1/2}\). Its untruncated mixture has TV distance from the base at most \((\epsilon+\sqrt{N^{-1/2}+2\epsilon})/2\). As \(\log N=L-O(1)\), an absolute small \(a\) makes this bound plus \(1/64\) smaller than \(1/4\) for all sufficiently large \(N\). Bounded \(N\) is covered by the elementary lower bound.

The event “stopped within total budget \(t\) and returned an old shared label” can be read from the two length-\(t\) tapes and internal randomness, even for adaptive source selection. Its alternative probability is at most \(1/2\), so its base probability is at most \(3/4\). On the base this event equals \(T\le t\). Thus \(\mathbb E_0 T\ge t/4=\Omega(s/\sqrt Z)\). This proves a worst case at the fixed parameter values. It does not assert that every nonuniform input with those values incurs the extremal cost.

## Sources and scope

Two additional regimes resolve the separate prices of the oracles. A uniform source against a point mass obeys a logarithmic tradeoff between the two query budgets. If both modal masses stay bounded below as overlap vanishes, a different sampler estimates their ratio from fresh pilots, grows rectangular batches, and simultaneously attains the two necessary leading costs with constant one. These assumptions give different answers even when the same \(Z\) is observed. [Separate-budget frontier](two_source_asymmetric_allocation.md) · [Rare overlap with persistent peaks](two_source_rare_overlap_efficiency.md)

Arratia and DeSalvo studied this exact double-draw target and showed that returning the first cross-source collision can give an arbitrarily different law. [Arratia and DeSalvo, Section 9.1](https://arxiv.org/abs/1211.6486)

Marked square-CFTP is obtained by reducing to single-source probability powering and retaining collision witnesses of opposite provenance. It is a valid comparator. A hidden source-dependent choice in the square sampler would invalidate the thinning argument. [Exact Probability Powering from Samples Alone](https://openreview.net/forum?id=KegWkHURAG)

The empirical costs, including both sources and all rejected batches, are in the [experiment receipt](../../results/pro_screen/a1/README.md). Finite histograms check implementations. The exactness and asymptotic rate rest on the arguments above. The theorem is a research draft with an internal adversarial derivation. Priority and independent expert verification remain open.
