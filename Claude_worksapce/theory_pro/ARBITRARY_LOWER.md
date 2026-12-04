# A lower bound uniform over spectra at the left edge of every integer

Write \(a=h-d>1\), \(h=\lceil a\rceil\), \(0<d<1\), \(Z_s=\sum p_i^s\), \(q_i=p_i^a/Z_a\), \(m=\max p_i\), \(R=Z_{a-1}/Z_a\). Let \(F_h\) denote the previously proved integer functional. Define \(F_a\) by substituting \(a\) for \(h\) throughout its two formulas for a nondegenerate law. All sums below are over positive atoms. The domain is an unknown countable law, and an exact algorithm must work for every such law.

**Theorem.** Every universally exact sampler satisfies
\[
 E_p T\ \ge\ \frac1{40000}\left(\frac{F_h(p)}{1+d\log h}+dR(p)\right).
\]
Consequently the conjectured lower bound with universal constants holds for **arbitrary spectra** whenever \(d\log h\le1\). A separate, computable bound uses all the output-label occupancy constraints simultaneously:
\[
 E_p T\ \ge\ \sum_i\sum_{n\ge0}\big[q_i-\Pr(\operatorname{Bin}(n,p_i)\ge h)\big]_+
 \ \ge\ \frac he\frac{Z_{a-d/h}}{Z_a^{1+1/h}}\ \ge\ \frac h{e\|p\|_h}.
\]

**Proof of the first bound.** The witness proof gives \(T\ge\tau_h\), \(E\tau_h\ge h/(e\|p\|_h)\), and the conditional-tilt inequality gives \(ET\ge dR\). For \(a\ge2\) the real-power one-atom KL argument gives \(ET\ge c_0 F_a\), \(c_0=\log 2/12\). These all include internal randomness and count every draw. The following compares their right sides. Write
\[
 D_s=\log\sum_i(p_i/m)^s,\qquad r=mR.
\]
With \(Y=m/p_X\), \(X\sim q\), one has \(EY=r\) and \(e^{D_h-D_a}=E Y^{-d}\). Jensen's inequality gives \(0\le D_a-D_h\le d\log r\). If \(R=\infty\) or \(dr\ge m F_h\), the stated comparison with \(F_h\) follows directly. Otherwise \(mF_h\le h^2/\log 2\). In the nonmajority branch this follows from \(F_h=h/[m(e^{D_h/h}-1)]\) and \(D_h\ge\log 2\). In the majority branch \(mF_h\le h^2\). It follows that
\[
 D_a-D_h\le L:=1+2d\log h,
\]
since \(d\log(1/d)\le1/e\) and \(\log(1/\log2)<0.37\).

For \(h=2\), the collision bound suffices. If the top target probability is at most a half at power two then \(m/\|p\|_2\le1/\sqrt2\), hence \(F_2\le 2/[(1-1/\sqrt2)\|p\|_2]\). On the majority branch \(F_2\le4/m\le4\sqrt2/\|p\|_2\). At a point mass the pathwise witness gives \(T\ge h\), and \(R=1\). Henceforth \(h\ge3\) and \(p\) is not a point mass, so \(a\ge2\).

If \(D_h\ge h\), \(h/\|p\|_h=(1-e^{-D_h/h})F_h\ge(1-e^{-1})F_h\). If \(D_h<h\), then \(D_a/a\le(h+1+2\log h)/(h-1)\le4\), since \(2\log h\le h\). If \(D_a\ge\log2\), this yields
\[
 F_a\ge e^{-4}\frac{h^2}{4mD_a}.
\]
For \(D_h\ge\log2\), use \(F_h\le h^2/(mD_h)\) and \(D_h/D_a\ge\log2/[(1+\log2)L]\). For \(D_h<\log2\), use \(F_h\le h^2/m\) and \(D_a\le(1+\log2)L\). Both give \(F_a\ge e^{-4}\log2\,F_h/[4(1+\log2)L]\). In the remaining case \(D_a<\log2\), both exponents have a strict majority. Put \(b_s=-\log(e^{D_s}-1)>0\). Since \(D_a\ge D_h\), \(b_a\le b_h\), and \(a\ge h/2\) gives \(F_a\ge F_h/4\) directly from \(mF_s=\max(s,s^2/(1+b_s))\). Finally \(L\le2(1+d\log h)\). Combining with \(ET\ge dR\) and the witness in its branch gives the displayed numerical constant, because \(e^{-4}(\log2)^2/[192(1+\log2)]>1/40000\).

**Proof of the occupancy bound.** By the pathwise witness, \(\Pr(T\le n,X=i)\le\Pr(\mathrm{Bin}(n,p_i)\ge h)\) even when the algorithm depends on all coordinates. Subtract from \(q_i\), take the positive part, sum over \(i\), and then over \(n\). The binomial probability is at most \((np_i)^h/h!\). The decreasing positive part permits integral comparison yielding
\[
 \sum_{n\ge0}\left[q_i-\frac{(np_i)^h}{h!}\right]_+
 \ \ge\ \frac{h}{h+1}(h!)^{1/h}\frac{q_i^{1+1/h}}{p_i}
 \ \ge\ \frac he\frac{q_i^{1+1/h}}{p_i}.
\]
The final factorial inequality follows by integrating \(\log x\) on \([1,h]\) and applying \(e^{1/h}\ge1+1/h\). Summation yields the claimed power-sum ratio. Log convexity at \(a=[h(a-d/h)+h]/(h+1)\) gives \(Z_a^{h+1}\le Z_{a-d/h}^{h}Z_h\), which proves the last comparison.

**A stress test for these certificates.** For integer \(h\to\infty\), choose one atom of mass \(m=1/(1+h^{h-1})\) and \(h^h\) atoms of mass \(m/h\), with \(a=h-1/2\). Then \(D_h=\log2\), \(D_a=\log(1+\sqrt h)\), and \(mR=(1+h^{3/2})/(1+\sqrt h)\). Hence \(F_h\sim h^2/(m\log2)\), \(F_a\sim 2h^2/(m\log h)\), and \(dR\sim h/(2m)\). The occupancy power-sum lower is \(\Theta(h/m)\). Even optimizing the one-atom KL tilt of the maximum atom leaves its best value \(O(h^2/(m\log h))\). Indeed, for \(q=(1+\sqrt h)^{-1}\), \(L_q=\log(1/q)\), \(H_u(z)=\log(1+u(e^z-1))-uz\), one has \(H_q(w)\le C w^2/L_q\) and \(H_q(w)\le|w|\). The first follows from \(H_q''(w)\le 4q e^w\) for \(w\le L_q/2\) and the second bound for \(w>L_q/2\). For \(m\le1/2\), \(H_m(z)\ge c m z^2\) for \(|z|\le1\) by its second derivative, and \(H_m(z)\ge c m|z|\) outside that interval by convexity. The ratio is at most \(C\max(a^2/(mL_q),a/m)\). This family diagnoses a limitation of these certificates. The two-rate upper bound in P5_ARBITRARY_SPECTRA_COUNTEREXAMPLE.md determines the optimal scale on this example.

**A polynomial uniform-in-order upper fallback.** For \(k=h-1\ge2\), use the absolute-constant integer batch as proposal and use the order-\(k\) Wald gate, whose exact mean is \(kR+(k/\mu_k)^\beta(Z_k/Z_a)K_k\), \(\beta=1-d\). Substitute \(K_k\le(192/7)k^2/\|p\|_k\), \(\mu_k\ge k/(e\|p\|_k)\), and \(Z_{a-1}\ge\|p\|_k^{a-1}\). The resulting all-input upper is \([k+(192e/7)k^2]R\). For \(k=1\) use the usual raw Mendo proposal with cost at most \(2R\).

## A two-term analytic lower certificate at every real power

For every noninteger \(a>1\), including \(1<a<2\), one has the explicit inequality
\[
 \mathcal C_a(p)\ge(\log2/24)[F_a(p)+dR(p)].
\]
At \(a\ge2\) use the real-order one-atom KL lower bound and the separate \(dR\) witness bound. For \(1<a<2\) put \(s=Z_a^{1/a}\ge\lambda_2=Z_2^{1/2}\). On the diffuse branch \(m/s\le2^{-1/a}\le1/\sqrt2\), so \(F_a\le2/[(1-1/\sqrt2)\lambda_2]\). On the majority branch \(m\ge s/2\), hence \(F_a\le a^2/m\le8/\lambda_2\). At a point mass \(F_a=a\le2\). The witness lower \(2/(e\lambda_2)\) therefore gives the same \((\log2/12)F_a\) bound throughout this interval. Apply \(\max(u,v)\ge(u+v)/2\). The unresolved analytic direction for \(F_a+dR\) is the universal upper bound.
