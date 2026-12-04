# The upper-integer formula overestimates arbitrary-spectrum fractional cost

For each integer \(h\ge4\), take \(k=h-1\), \(\beta=h^{-2}\), \(a=k+\beta\), and \(d=h-a\). Let one atom have mass \(m=(1+h^{h-1})^{-1}\) and let \(h^h\) further atoms have mass \(m/h\). This is a probability law, and all the source labels remain unknown to the sampler. On this family
\[
 \frac{\log2}{192}\frac{h^2}{m\log h}
 \ \le\ \mathrm{OPT}_a(p)\ \le\ 531\frac{h^2}{m\log h},\qquad
 \frac{F_h(p)+dR(p)}{\mathrm{OPT}_a(p)}\ \ge\ \frac{\log h}{1062\log2}.
\]
In particular no absolute positive constant times \(F_{\lceil a\rceil}+dR\) lower-bounds the cost of every universal sampler on every input. Together with the all-law logarithmic lower bound in `ARBITRARY_LOWER.md`, this family shows a true worst-case loss of order \(\log h\) in that proposed lower bound.

**Proof.** For any real \(s>0\), \(Z_s=m^s(1+h^{h-s})\). Put \(D_s=\log(Z_s/m^s)\). At powers \(k,a,h\) the head's target probability \(e^{-D_s}\) is at most one half. The corresponding integer or real nonmajority scale is \(F_s=s/[m(e^{D_s/s}-1)]\). At \(s=h\), \(D_h=\log2\), so \(F_h\ge h^2/(2m\log2)\) by \(e^v-1\le2v\) for \(0\le v\le1\). At \(s=k\), \(D_k=\log(1+h)\), so \(F_k\le h^2/(m\log h)\) by \(e^v-1\ge v\). At \(s=a\), \(D_a=\log(1+h^{1-\beta})\le2\log h\), \(D_a/a\le\log(1+h)/(h-1)\le1\), and \(a\ge h/2\). Thus \(F_a\ge h^2/(16m\log h)\). The real-power one-atom KL bound \(ET\ge(\log2/12)F_a\) proves the lower cost estimate. It requires only \(a\ge2\).

Use the already proved universal integer batch to propose \(X\sim q_k\), at expected cost \(K_k\le265F_k\). Run a fresh raw Sibuya/Mendo match coin of parameter \(p_X^\beta\), returning \(X\) if accepted and restarting otherwise. The per-attempt success is \(Z_a/Z_k\), and its average raw gate cost is \(Z_{a-1}/Z_k\). Independent restarts therefore give the exact total mean
\[
 R+(Z_k/Z_a)K_k.
\]
The minimum positive atom \(m/h\) gives both \(R\le h/m\) and \(Z_k/Z_a\le(h/m)^\beta\). As \(h/m=h+h^h\le2h^h\) and \(\log h\le h/2\), \(\beta\log(h/m)\le1/2+(\log2)/16<\log2\). Hence \(Z_k/Z_a<2\). Substitution yields the asserted upper bound, since \(h/m\le h^2/(m\log h)\). Dividing the lower estimate on \(F_h\) by the upper estimate on the actual optimum proves the separation. The sampler uses only \(a\), fresh IID labels, equality tests and private randomness. It does not know \(h^h\), \(m\) or the identities of either class of labels.

The exact scales are \(F_h\sim h^2/(m\log 2)\) and \(F_a\sim F_k\sim h^2/(m\log h)\), with \(R\sim h/m\) and \(Z_k/Z_a\to1\). The mechanism is visible from the two finite power sums. At the upper integer the head carries exactly half of the powered mass. At the target real power and at the lower integer it carries order \(1/h\) of the mass. The slight correction from the lower integer accepts with probability tending to one.

## A uniform right-hand boundary layer on every countable spectrum

Fix any countable law, let \(i_*\) be a maximizer of mass \(m\), and put \(S_s=\sum_{i\ne i_*}(p_i/m)^s\). For a non-point law define
\[
 L(p)=\max\left\{1,\frac{\sum_i p_i^2\log(1/p_i)}{Z_2},
 \frac{\sum_{i\ne i_*}p_i^2\log(m/p_i)}{\sum_{i\ne i_*}p_i^2}\right\},
 \qquad \beta_0(p)=\min\{1/2,1/L(p)\},
\]
where sums use positive masses. Each mean is finite, using \(p_i\log(1/p_i)\le1/e\) and \(\sum p_i=1\). The same width works at **every integer order simultaneously**. For all integers \(k\ge2\) and \(0<\beta\le\beta_0(p)\), put \(a=k+\beta\), \(d=1-\beta\). Then the ordinary lower-integer proposal and match gate achieve
\[
 \frac{(\log2)^2}{48}(F_k+dR)\le \mathrm{OPT}_a(p)\le 730(F_k+dR).
\]
The evaluating law and the width above do not enter the sampler.

More generally, when \(0<\beta\le1/2\) it suffices that both \(Z_k/Z_{k+\beta}\le e\) and \(S_k/S_{k+\beta}\le e\). Jensen's inequality on the square-biased full law and square-biased law excluding \(i_*\) proves these comparisons at \(k=2\) under the advertised width. Both \(Z_{s+\beta}/Z_s\) and \(S_{s+\beta}/S_s\) are nondecreasing in \(s\), by log convexity or positive covariance of increasing functions of the same mass, so they hold for every \(k\ge2\). Under the two moment comparisons the raw gate costs at most \(265e F_k+R\). As \(d\ge1/2\), this proves the displayed upper bound. All these statements also hold for arbitrary \(0<\beta<1\) whenever the input has finite support and its smallest positive mass satisfies \(\beta\log(1/p_{\min})\le1\). The moment comparisons then hold term by term. If \(\beta>1/2\), \(R\le1/p_{\min}\le e^2\) and \(F_k\ge1\), giving the same upper constant.

For the lower bound, if \(S_k,S_a\ge1\), the nonmajority formula gives \(F_a\ge F_k\) as \(a\ge k\) and \(D_a\le D_k\). If \(S_k,S_a<1\), write \(b_s=-\log S_s\); here \(b_a\le b_k+1\). Thus \(F_a\ge F_k/2\) by the majority formula. In the remaining possible case \(S_k\ge1>S_a\), we have \(b_a\le1\), \(F_a\ge k^2/(2m)\), and \(F_k\le k^2/(m\log2)\). This proves \(F_a\ge(\log2/2)F_k\) globally under the comparisons. Combine the real-power tilt bound \(ET\ge(\log2/12)F_a\) with \(ET\ge dR\). At a point mass direct use of the witness and an all-equal first attempt gives exact optimum \(k+1\) and \(F_k+dR=k+d\), with the same constants.

In particular, for each fixed \(p\) and \(k\ge2\), both \(\liminf_{\beta\downarrow0}\mathrm{OPT}_{k+\beta}(p)\) and \(\limsup_{\beta\downarrow0}\mathrm{OPT}_{k+\beta}(p)\) lie between the same absolute multiples of \(F_k+Z_{k-1}/Z_k\), since \(Z_{k+\beta-1}/Z_{k+\beta}\to Z_{k-1}/Z_k\) by dominated convergence. Neither assertion requires an actual limit of the optimal mean. At \(k=1\), for \(0<\beta\le1/2\) the unconditional estimate \(dR\le\mathrm{OPT}_{1+\beta}\le2R\) gives the corresponding absolute comparison on every countable input, including infinite values.
