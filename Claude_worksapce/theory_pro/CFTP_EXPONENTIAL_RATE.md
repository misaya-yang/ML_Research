# Worst-support exponential growth of collision-map CFTP

**CFTP statements — proved.** Let \(B_{p,k}\) be the number of collision maps used for one exact output by **Algorithm 1** in *Exact Probability Powering from Samples Alone at the Collision Scale*. Its original-draw cost divided in expectation by \(\mu_k(p)=\mathbb E_p J_k\) is \(\mathbb E_p B_{p,k}\). Set
\[
 C_k^{\rm unif}=\sup_{N\ge1}\mathbb E B_{U_N,k},\qquad
 C_k^{\rm all}=\sup_p\mathbb E B_{p,k}.
\]
Define \(I(t)=t-1-\log t\) for \(t>0\). There is a unique \(a_*\in(1/3,1/2)\) solving \(3a_*-2-2\log a_*-\log3=0\). Put \(c_*=I(a_*)\) and \(b_*=\exp(\log3-c_*)\). Then
\[
 \boxed{\displaystyle
  \lim_{k\to\infty}(C_k^{\rm unif})^{1/k}=b_*
  \ \le\ \liminf_{k\to\infty}(C_k^{\rm all})^{1/k}
  \ \le\ \limsup_{k\to\infty}(C_k^{\rm all})^{1/k}
  \ \le\ e^{2/e}.}                                                    \tag{1}
\]
The uniform lower rate is attained along \(N_k=\lceil\exp(c_*k)\rceil\). Numerically \(a_*\simeq0.36995521448\), \(c_*\simeq0.36432853709\), \(b_*\simeq2.08398880412\), and \(e^{2/e}\simeq2.08706522863\). Their quotient is about \(1.00147622\). Equation (1) gives an exponential rate, without asserting finite-\(k\) equivalence up to a *fixed multiplicative constant* with \(b_*^k\). The exact all-input rate and its possible existence as a limit remain open.

**Provenance.** The map, reversibility, stopped cost identity, fixed-time reversal, initial image bound, and geometric contraction are from the cited paper, Thm 1, Appendix A.1, A.5–A.6. Its Appendix B.1, Proposition 12 already gives \(2^{k-1}\) maps on a fair coin. Appendix B.3, Proposition 14 gives an unconditional lower bound with rate \((8/3)e^{-1/4}\simeq2.07680209\), using a growing *uniform* support and a tracked pair. The uniform pair integrals and the small-tail Chernoff split thus predate this audit. Here we condition on the outside first-collision time, apply the resulting one-variable formula also to unequal rates, optimize the exponential lower construction, and prove matching upper and lower exponents for all uniform sizes. The following derivation provides the proofs needed for these statements. Independent finite checks are in cftp_verify.py and cftp_receipt.json. This result concerns a specified sampler. The optimal factor when the sampler itself may be chosen is the order-\(k\) quantity in the companion integer audit.

## 1. Conditional merger probability — proved

One collision block runs until its first \(k\)-fold label. If \(w\) is the winner and \(A\) is the set of other seen labels, its map fixes \(A\) and sends every label outside \(A\) to \(w\). Mark an independent rate-one Poisson arrival stream with IID labels from \(p\); this realizes mutually independent label Poisson processes of rates \(p_j\) with the required discrete label order. Equivalently, independent such processes superpose to rate one with those IID marks. This standard equivalence follows by multiplying the Poisson generating functions on each disjoint time interval, or by conditioning a multinomial sample of marks on a Poisson total.

Fix distinct \(i,j\), write \(x=p_i,\ y=p_j,\ \lambda=x+y\), and let \(S\) be the earliest \(k\)-th arrival among all other labels. When the outside has no positive label, take \(S=\infty\). It is independent of the two selected processes. If \(\lambda=0\), both tracked states are absent and merge with probability one. Otherwise put \(\theta=(x^k+y^k)/\lambda^k\) and \(\psi_k(z)=\Pr(\mathrm{Pois}(z)\ge k)\). Conditional on \(S=t\), for almost every \(t\), the merger probability is
\[
 h_{k,\theta}(\lambda t)=e^{-\lambda t}+\theta\psi_k(\lambda t).        \tag{2}
\]
At \(t=\infty\) the right side is \(\theta\). To verify (2), the two images coincide precisely if neither tracked label is a nonwinner. If the outside wins at \(t\), this requires both tracked processes to have zero arrivals through \(t\), giving \(e^{-\lambda t}\). If \(i\) wins at \(u<t\), zero \(j\)-arrivals up to \(u\) are necessary and sufficient. The joint infinitesimal probability is \(x^k u^{k-1}e^{-\lambda u}\,du/(k-1)!\). The symmetric winner \(j\) contributes the analogous term with \(y^k\). Integrating and substituting \(z=\lambda u\) gives (2), including the limit at infinity. Poisson ties have probability zero. This conditioning retains the event that both tracked labels were seen before an outside winner: they then map to different labels, as the formula requires.

Convexity gives \(\theta\ge2^{1-k}\). For \(\theta_0=2^{1-k}\), the derivative \(h'_{k,\theta_0}(z)=e^{-z}[-1+\theta_0 z^{k-1}/(k-1)!]\) changes sign exactly at
\[
 z_k=2((k-1)!)^{1/(k-1)}.
\]
Consequently every pair at every input has merger probability at least
\[
 d_k=e^{-z_k}+2^{1-k}\psi_k(z_k)\ \ge e^{-z_k}.                      \tag{3}
\]
This uniform lower bound on the probability of pair merger yields an upper bound on the CFTP cost.

## 2. Pair merger versus global coalescence — proved

For clarity we include the image and collision-time estimates used in transferring (3) to the original algorithm. Let \(s=(\sum p_i^k)^{1/k}\). Write \(\phi(z)=1-\psi_k(z)=e^{-z}\sum_{r=0}^{k-1}z^r/r!\), \(g(z)=-\log\phi(z)\). Then
\[
 \frac{g(z)}{z^k}
 =\frac{1}{(k-1)!}\int_0^1\frac{v^{k-1}}{\sum_{r=0}^{k-1}(zv)^r/r!}\,dv
\]
by differentiating \(g\) and integrating. This decreases with \(z\) and is at most \(1/k!\). Since \(p_i\le s\), \(\sum_i g(p_i t)\ge g(st)\). Independent label counts show the probability of no \(k\)-fold by Poisson time \(t\) is \(\prod_i\phi(p_it)\le\phi(st)\). Countable products are justified either by decreasing finite intersections or by \(g(z)\le z^k/k!\). Integrating this bound gives \(\mathbb E J_k\le k/s\), since independent unit-mean exponential interarrival gaps do not change mean collision time.

For independent forward maps \(F_1,F_2,\ldots\), let \(K_j\) be the cardinality of the image after \(j\) maps. At fixed length, reversal of the IID maps preserves law. For backward composition, once constant it stays constant when composed on the right. Hence \(\Pr(B_{p,k}>j)=\Pr(K_j>1)\) for \(j\ge1\), including zero-mass labels since all images after the first map are positive and its default is attained at its winner. Specifically the map update fixes a label in a new nonwinning set and otherwise takes the composition's old value at the new winner: every exception is positive and the new default is attained at the new winner.

Each image update is contained in the new winner together with earlier image labels in the new nonwinning set. Thus at time \(k\), all image labels outside the \(k-1\) later winners must have appeared in **all** \(k\) blocks. A label of mass \(p_i\) appears in a block with probability at most its expected number \(p_i\mu_k\), by conditioning each arrival on the predictable event that another draw is required. Independent blocks and a nonnegative sum give
\[
 \mathbb E(K_k-1)\ \le\ k-2+\mu_k^k\sum_i p_i^k\ \le\ A_k:=k-2+k^k.
\]
If all distinct pairs of states have conditional merger probability at least \(d\) under a fresh map, fix an anchor in the current finite nonempty image. Every remaining image value other than its new image is represented by a state that failed to merge with that anchor, whence \(\mathbb E(K_{j+1}-1\mid\mathrm{past})\le(1-d)(K_j-1)\). Iteration, Markov's inequality and fixed-time reversal give
\[
 \Pr(B_{p,k}>k+r)\le\min\{1,A_k(1-d)^r\}.
\]
Splitting the tail sum at \(L=\lceil\log(A_k)/d\rceil\) gives
\[
 \mathbb E B_{p,k}\le k+L+1/d\le(k+2+\log A_k)/d.                   \tag{4}
\]
Indeed \(A_k(1-d)^L\le1\). The request for each fresh block depends only on earlier blocks, so the expected count of original IID draws is \(\mu_k\,\mathbb EB_{p,k}\), without assuming independence of a block's own cost and map.

Choose \(d=d_k\) in (4). The elementary integral bounds
\[
 (k-1)\log(k-1)-(k-1)+1
 \le\log((k-1)!)
 \le (k-1)\log(k-1)-(k-1)+1+\log(k-1)
\]
imply \(z_k/k\to2/e\). Finally \(\log(k+2+\log A_k)=o(k)\). This proves the all-input upper exponent in (1) and an explicit finite-\(k\) bound \((k+2+\log A_k)/d_k\). For \(k=2\) the comparator's separate bound \(691/64\) remains available.

## 3. Exact uniform pair law and its link to the cost — proved

By rescaling Poisson time take each of the \(N\) uniform labels to have rate one. For \(N\ge3\), let \(\tau_{N,k}\) be the minimum of \(N-2\) independent \(\mathrm{Gamma}(k,1)\) variables; for \(N=2\) it is infinity. Every pair of distinct positive labels now has the same unconditional merger probability
\[
 D_{N,k}=\mathbb E e^{-2\tau_{N,k}}
      +2^{1-k}\mathbb E\psi_k(2\tau_{N,k}).                           \tag{5}
\]
Track two initially distinct positive labels forward. Each fresh map sees the current pair as two distinct positive labels until they merge, and exchangeability makes its conditional merger probability exactly \(D_{N,k}\). Their meeting has a geometric law. Global forward coalescence cannot occur earlier. Fixed-time reversal gives \(\mathbb E B_{U_N,k}\ge1/D_{N,k}\). For the upper bound in (4), images after one map include only positive labels, so \(d=D_{N,k}\) is admissible. Hence for every \(N\ge2\),
\[
 \frac1{D_{N,k}}\le\mathbb E B_{U_N,k}
       \le\frac{k+2+\log A_k}{D_{N,k}}.                              \tag{6}
\]
The factor on the right is subexponential in \(k\) independently of \(N\). At \(N=1\) the algorithm takes one block. At \(N=2\), (5) gives \(D_{2,k}=2^{1-k}\); the original paper further proves the exact expected block count \(2^{k-1}\).

## 4. Upper exponent uniform over all support sizes — proved

For \(0<t<1\) the estimates
\[
 \frac{e^{-kI(t)}}{ek}\le\psi_k(tk)\le e^{-kI(t)}                    \tag{7}
\]
follow from the Poisson mass at \(k\), \(k!\le ek(k/e)^k\) by the integral upper bound, and the exponential Markov inequality at tilt \(-\log t\). At \(t=1\) the same lower bound \(1/(ek)\) holds, and it extends by monotonicity to all \(t\ge1\).

Consider any sequence \(N=N_k\ge3\). On a subsequence let \(\log N/k\to c\in[0,\infty]\). For finite \(c>0\), let \(a\in(0,1)\) solve \(I(a)=c\), using the strict decrease of \(I\) on \((0,1)\). The number of outside labels is \(N-2=e^{ck+o(k)}\). For fixed \(t<a\), a union bound and (7) imply \(\Pr(\tau_{N,k}\le tk)\to0\). For \(a<t<1\), independence and (7) give
\[
 \Pr(\tau_{N,k}>tk)=(1-\psi_k(tk))^{N-2}
 \le \exp[-(N-2)e^{-kI(t)}/(ek)]\to0
\]
faster than any exponential in \(k\).

If \(a\le1/3\), (5) on \(\tau_{N,k}\le(a+\epsilon)k\) gives \(\limsup[-\log D_{N,k}]/k\le2a\le2/3\), taking \(\epsilon\downarrow0\). If \(a\ge1/2\), the second term in (5) on \(\tau_{N,k}\ge(a-\epsilon)k\) and (7) gives an exponent at most \(\log2\) in the limit. In detail the upper bound on the exponent is \(\log2+I(\min(1,2(a-\epsilon)))\).

For \(1/3\le a\le1/2\) the same second term gives an exponent at most \(\log2+I(2a)\). There is a second bound from **rare early outside collisions**. For any fixed \(0<t<1/3\), we have \(t<a\), and \((N-2)\psi_k(tk)\to0\). For large \(k\), the elementary bounds \(1-(1-p)^n\ge1-e^{-np}\ge np/2\) for \(np\le1\) therefore show
\[
 \mathbb E e^{-2\tau_{N,k}}\ge e^{-2tk}\Pr(\tau_{N,k}\le tk)
 \ge \frac{(N-2)e^{-k[2t+I(t)]}}{2ek}.
\]
Letting \(t\uparrow1/3\) gives exponent at most \(\log3-c\). Thus throughout this interval the exponent is at most
\[
 f(a)=\min\{\log3-I(a),\ \log2+I(2a)\}.                              \tag{8}
\]
The first argument increases and the second decreases. At \(a=1/3\) they are \(2/3\) and \(\log3-1/3\), respectively; at \(a=1/2\) they are \(\log(3/2)+1/2\) and \(\log2\). They cross uniquely at \(a_*\) in the statement, where \(f(a_*)=\log3-c_*>\max(2/3,\log2)\); the latter inequality follows from strict monotonicity and the endpoint order just given.

If \(c=0\), then \(\Pr(\tau_{N,k}<3k/4)\le(N-2)e^{-kI(3/4)}\to0\). Applying (7) at \(1\) to the second term of (5) yields exponent at most \(\log2\). If \(c=\infty\), every fixed \(0<t<1\) has \(\Pr(\tau_{N,k}\le tk)\to1\); the first term gives exponent at most \(2t\), and finally zero as \(t\downarrow0\). Fixed \(N=1,2\) have already been treated. Every sequence has a subsequence with convergent \(\log N/k\) in the extended reals. Since (3)–(4) give finite suprema, one may choose an \(N_k\) within a factor two of the supremum. The subsequence conclusions and (6) give \(\limsup k^{-1}\log C_k^{\rm unif}\le f(a_*)\).

## 5. Attainment and finite checks — proved

Take \(N_k=\lceil e^{c_*k}\rceil\). For the first term in (5), the maximum of nonnegative variables is bounded by their sum, so
\[
 \mathbb E e^{-2\tau_{N,k}}
 \le (N-2)\mathbb E e^{-2\mathrm{Gamma}(k,1)}=(N-2)3^{-k}
 =e^{-k(\log3-c_*+o(1))}.
\]
For any \(a_*<t<1/2\), the second term in (5) is at most
\[
 2^{1-k}\big[\psi_k(2tk)+\Pr(\tau_{N,k}>tk)\big].
\]
The tail in brackets is superexponentially small by §4, and (7) bounds the first summand by \(e^{-k I(2t)}\). It follows that \(\liminf -k^{-1}\log D_{N,k}\ge\min(\log3-c_*,\log2+I(2t))\). Let \(t\downarrow a_*\) and apply the lower inequality in (6). This proves the lower side of (1) and the stated attaining sequence.

For a finite rational law with total mass one, (2) gives an independent exact check. Write \(P(t)=\prod_{\ell\notin\{i,j\}}\sum_{r=0}^{k-1}(p_\ell t)^r/r!=\sum_r P_r t^r\). In \(1+\int_0^\infty h'_{k,\theta}(\lambda t)\lambda\Pr(S>t)\,dt\), the independent survival factor is \(e^{-(1-\lambda)t}P(t)\). The integrand is absolutely integrable and the identity follows by integrating the derivative up to \(S\). With \(\int_0^\infty t^r e^{-t}dt=r!\) this yields
\[
 D(p;i,j)=1-(p_i+p_j)\sum_r P_r\,r!
     +\frac{p_i^k+p_j^k}{(k-1)!}\sum_r P_r(r+k-1)!.                  \tag{9}
\]
This includes an empty outside class, and returns one if both tracked masses vanish. The accompanying exact enumerator independently sums all legal discrete outcomes of a collision block through its final draw, compares (9) on every selected pair and computes uniform finite mean map counts through their cardinality transitions. The calculation of the asymptotic base uses (1), rather than extrapolating small finite instances.

**Formalization boundary.** The authors' Lean development already covers the cited map, image, collision and original B.1/B.3 results. The conditional-pair identity (2), minimization (3), improved upper exponent, and optimized uniform theorem (1) are new analytic arguments in this note. They have not been checked by Lean. The numeric comparisons are exact for the finite examples explicitly reported.
