# All powers on nearly flat finite laws and on the geometric family

This extends the two-ticket Gamma construction in uniform_phase.md. All calls, failed batches and pilots count. The integer result and the stopped real-power KL inequality are restated where used. Put \(a=h-d>1,\ h=\lceil a\rceil,\ 0\le d<1,\ k=h-1\), \(Z_s=\sum p_x^s\), \(m=\max p_x\), \(R=Z_{a-1}/Z_a\). Write \(F_h(p)\) for the integer scale in C1_C6_INTEGER_PROOF.md. The rates below concern algorithms universally exact on unknown countable supports, evaluated at the stated inputs.

**Theorem.** For \(B\ge1\) and any finite law whose largest positive mass divided by its smallest positive mass is at most \(B\),
\[
 {\rm OPT}_{a}(p)\asymp_B F_h(p)+d R(p).
\]
Constants are independent of \(h,d,N,p\). For every infinite geometric law \(p_j=(1-r)r^j,\ 0<r<1\), the same assertion holds with **absolute** constants, uniformly over \(h,d,r\). One algorithm attains both statements without the support, spectrum, or \(B\). The integer \(h\) and computable fractional residual power are parameters; with an arbitrary real power the corresponding exact parameter-coin convention is needed.

For \(h\ge3,\ 0<d<1\), the proof covers the following larger class. Fix a maximizer \(i\), write \(S_t=\sum_{x\ne i}(p_x/m)^t\), and assume
\[
 m/Z_2\le B,\qquad S_k\le B(S_h+\sqrt{S_h}),\qquad
 m^{1-d}Z_{k-1}/Z_{k-d}\le B. \tag{A}
\]
All three comparisons are used only in analysis. The point mass has optimum \(h\). For \(d=0\) the established integer result applies. At \(h=2\), (1) of phase_boundary.md handles bounded mass ratio (weighted log spread at most \(\log B\)), and geometric_corollary.md handles all geometric laws. In both cases \(F_2(p)\asymp1/\|p\|_2\) with absolute constants: in the diffuse branch \(m/\|p\|_2\le1/\sqrt2\), and in the majority branch \(\|p\|_2/m\le\sqrt2,\ 2/m\le F_2\le4/m\).

## Checking the instances

For bounded ratio, \(p_x/m\ge1/B\) for positive atoms and \(Z_2\ge m/B\). Consequently \(S_k\le B S_h\), and the last inequality of (A) follows termwise. For the geometric family \(m=1-r,\ m/Z_2=1+r\le2\), and \(S_t=r^t/(1-r^t)\).
If \(r\ge1/2\), \(S_k/S_h=r^{-1}(1-r^h)/(1-r^k)\le2h/k\le3\), because \((1-e^{-v})/v\) decreases in \(v>0\). If \(r<1/2\), \(S_k\le(4/3)r^k\le(4/3)\sqrt{S_h}\). Finally \(m^{1-d}Z_{k-1}/Z_{k-d}=(1-r^{k-d})/(1-r^{k-1})\le(k-d)/(k-1)\le2\). Thus \(B=3\) works for every \(r,h\ge3,d\).

## Lower bound

The stopped witness plus tilt gives \(ET\ge dR\), and the \(h\)-collision time has \(E\tau_h\ge h/(e\|p\|_h)\). For the latter, the union bound gives \(\Pr(\tau_h\le j)\le(j/A)^h\) with \(A=(h!)^{1/h}/\|p\|_h\). Sum the complementary bound and compare left rectangles to the integral to get \(E\tau_h\ge A h/(h+1)\ge h/(e\|p\|_h)\), using \(\log h!\ge h\log h-h+1\) and \(e^{1/h}\ge1+1/h\).

Define \(F_a\) by the same piecewise formulas as \(F_h\), with real power \(a\). For every real \(a\ge2\), the single-atom stopped-KL proof yields \(ET\ge c_0 F_a,\ c_0=(\log2)/12\). Briefly let \(q=(m/\|p\|_a)^a,\ H_v(z)=\log(1+v(e^z-1))-vz\). Data processing for the stopped likelihood gives \(ET H_m(z)\ge H_q(az)\). At \(q\le1/2\), use \(t=\|p\|_a/m-1,\ v=t/(1+t),\ z=\log(1+2t)\). Then \(H_m(z)\le2(\|p\|_a-m)v\) by \(\log(1+2t)\ge2t/(1+t)\), and \(H_q(az)\ge(a/6)\log(1+v)\ge(a\log2/6)v\) by its convex tangent at \(\log(1/q)\). At \(q>1/2\) put \(b=-\log S_a>0,\ z=-2b/a\). The ratio lower bound is \(\tanh(b/2)\max(a,a^2/b)/(2m)\ge F_a/4\), since \(\tanh(b/2)\ge b/(2+b)\), \(a\ge2\). These steps require no integrality.

Set \(L_B=\log(1+2B)\) and \(D_t=\log(1+S_t)\). From (A), \(1+S_k\le(1+2B)(1+S_h)\). If \(S_h\ge1\) and \(D_h/h\ge1\), then
\(h/\|p\|_h=(1-e^{-D_h/h})F_h\ge(1-e^{-1})F_h\).
If \(S_h\ge1,\ D_h/h<1\), then \(D_h\le D_a\le D_h+L_B,\ D_a/a\le2+L_B\) and \(D_h\ge\log2\). Since \(e^z-1\le ze^{2+L_B}\) on this interval,
\[
 F_a\ge {e^{-2-L_B}a^2\over mD_a}
 \ge {e^{-2-L_B}\over4(1+L_B/\log2)}F_h .
\]
Here \(F_h\le h^2/(mD_h)\). If \(S_h<1\) and \(S_a<1\), \(-\log S_a\le-\log S_h\) and \(a\ge h/2\), so \(F_a\ge F_h/4\). Finally if \(S_h<1\le S_a\), then \(D_a\le L_B,\ F_h\le h^2/m,\ F_a\ge e^{-L_B}a^2/(m L_B)\). These cases prove an explicit \(c_B(F_h+dR)\) lower, e.g.
\[
 c_B={1\over2}\min\{1,(1-e^{-1})/e,c_0 e^{-2-L_B}/[4(1+L_B/\log2)]\}.
\]

## A single batch near scale \(F_h\)

Use the two-ticket algorithm of uniform_phase.md, with \(n\ge h\), scale \(c>0\), \(b=c/\Gamma(d)\), and its exact leave-out multiplier \(J(c)=(n)_h E[1/D(c)]\). Here \((n)_t\) denotes falling factorials. A type-I coin invocation at \(x\) has mass \(J(c)p_x^h\); a type-II invocation has mass \(J(c)b p_x^k\). The output mass at \(x\) is \(J(c)c^d p_x^a\). Its unconditional success probability is \(P(n,c)=J(c)c^d Z_a\). The coin costs are \(d/c\) and \(1/p_x\), respectively. The algorithm is exact for every law, independently of (A).

For the analysis at \(c=m\), set
\[
 b_*=32+4\log(2B),\qquad A_B=2^{14}+24 e^{b_*}(1+b_*),\qquad
 p_B={1\over8[1+e(1+2B)]}.
\]
Every \(n\ge A_B F_h\) gives \(P(n,m)\ge p_B\). First suppose \(S_h\ge1\), or \(0<-\log S_h\le b_*\). In the first case \(n-h\ge6h/(\|p\|_h-m)\) directly. In the second use \(\|p\|_h-m\ge m\log(1+S_h)/h\ge m e^{-b_*}/(2h)\) and \(h^2/m\le(1+b_*)F_h\). Thus the occupancy bound of uniform_phase.md, §4, applies. Its proof uses only \(\|p\|_{2h}\le\sqrt{m\|p\|_h}\), the factorial moments, and \(\|p\|_j\ge\|p\|_h\) at \(j=h-1,h\), so at this stage it holds for every countable law. Consequently \(ED\le2(n)_h(Z_h+bZ_k)\). Since \(m^d Z_a\ge Z_h,\ m Z_k/Z_h\le1+2B,\ 1/\Gamma(d)\le ed\), the required per-round probability follows.

For \(b_h=-\log S_h>b_*\), (A) gives \(S_k\le2B e^{-b_h/2}\le e^{-b_h/4}\). At \(n\ge A_B F_h\) write \(\nu=nm\); then \(\nu\ge4096\max(h,h^2/b_h)\). Let \(Y\) count the largest true atom in the full histogram. With probability at least \(15/16\), \(Y\ge\nu-4\sqrt\nu\). Here \(\epsilon=4/\sqrt\nu+2h/\nu<1/2\) and \(2h\epsilon/b_h\le8/\sqrt{4096 b_h}+4/4096<1/8\). Hence for \(j=k,h\),
\[
 (Y-h)_j\ge \nu^j(1-\epsilon)^j\ge G_j:=\nu^j e^{-b_h/8}.
\]
The expected ordered \(j\)-tuple count over other cells is at most \(\nu^jS_j\). Markov bounds the probability of exceeding \(G_j/4\) for either \(j\) by \(8 e^{-b_h/8}\) in total. Both bounds and the Chebyshev event jointly hold with probability above \(1/2\). Every other cell then has strictly fewer than \(Y-h\) entries, because its \(h\)-tuple count would otherwise exceed \(G_h/4\). The true head's type-I tickets have fraction at least
\[
 {4\over5}\left(1+{b(n-k)\over Y-k}\right)^{-1}
 \ge {4\over5(1+2e)}
\]
of all tickets; use \(Y-k\ge\nu/2\) and \(b=m/\Gamma(d)\). For such a ticket, removing its \(h\) head entries still leaves the head largest, so reinsertion attains the exact envelope and passes with probability one. Its Gamma coin succeeds with probability \(2^{-d}\ge1/2\). Thus its contribution alone exceeds \(1/[5(1+2e)]\ge p_B\). For a point mass \(D\) equals the observed weight and the same elementary bound holds, with its unique label.

At \(c=m\), the expected verification-coin draws per eventual output, for fixed \(n\), are exactly
\[
 {d Z_h\over m^{1+d} Z_a}
 + {m^{1-d} Z_{k-1}\over\Gamma(d)Z_a}
 \le(1+eB)d R
\]
by (A) and \(R\ge1/m\). Choosing \(n=\lceil A_B F_h\rceil\) proves the pointwise upper. The next construction removes the distribution-dependent choice.

## One universal choice without any law-dependent advice

Redraw \(c\) on *each attempt*. Take four independent first-repeat lengths, let \(S\) be their maximum, and put \(c=S^{-2}\). For all \(p\), let \(U=\sqrt{Z_2}S\). A union bound gives \(\Pr(U\le t)\le t^8\). A pair of independent blocks of \(\lceil1/\sqrt{Z_2}\rceil\) draws has cross-collision probability at least \(1/4\), by the second-moment proof in phase_boundary.md at order two. Independent repeats of these groups give \(\Pr(U>4t)\le4\exp[-\lfloor t\rfloor/4]\). Thus \(\Pr(1/2\le U\le100)\ge1/2,\ EU^{-4}\le2\), and \(EU^4\le V_4:=6(4!)16^4\).

At fixed \(n\), the envelope is affine in \(c\) with nonnegative coefficients: both the \(h\) and \(k\) contributions are separately maximized by restoring all \(h\) samples to the same largest residual cell. For \(x=c/m\), this gives
\[
 \min(x^d,x^{d-1})P(n,m)\le P(n,c)\le\max(x^d,x^{d-1})P(n,m).
\]
By (A), \(x=[(m/Z_2)U^2]^{-1}\). On the good pilot event \(1/(10^4B)\le x\le4\), so \(\bar P_n:=EP(n,c)\ge g_B P(n,m)\) with \(g_B=1/(2\cdot10^4 B)\). Also \(E[1+x^2+x^{-2}]\le3+B^2 V_4\). The per-attempt expected verification queries, conditional on the pilot, divided by \(P(n,m)\), are at most
\[
 dR\,\max(1,x^{-1})(x^{-1}+eB x)
 \le 2(1+eB)dR(1+x^2+x^{-2}).
\]
This follows by using \(J(c)/J(m)\le\max(1,x^{-1})\) in the two invocation masses. Averaging gives a bound \(G_B dR\,\bar P_n\), with \(G_B=2(1+eB)(3+B^2V_4)/g_B\), on coin draws in one size-\(n\) trial. The expected pilot cost is at most \(Q_B m^{-1/2}\) where \(Q_B=4\sqrt B\,V_4^{1/4}\).

Run waves \(i=0,1,\ldots\). In wave \(i\), for each \(j=0,\ldots,i\) take \((i-j+1)^2\) independent attempts at batch size \(h2^j\), halting on the first output. Each attempted batch has output mass proportional to \(p_x^a\); this remains true upon averaging its independent pilot. Even off (A), each wave contains fresh size-\(h\) attempts of fixed positive success probability, so the universal sampler stops almost surely. Summing the coin-charge estimate over reached attempts costs at most \(G_BdR\), since the corresponding success probabilities sum to one.

Let \(\ell\) be the first \(j\) with \(h2^j\ge A_B F_h\), and \(\pi_B=g_Bp_B\). Each wave \(\ell+t\) contains \((t+1)^2\) qualifying attempts at size \(h2^\ell\), each with success probability at least \(\pi_B\). Thus the probability of reaching wave \(\ell+t\) is at most \(\exp(-\pi_B t^3/3)\) by summing previous squares. Each wave \(i\) schedules at most \(12h2^i\) batch draws, since \(\sum_{l\ge0}(l+1)^2 2^{-l}=12\), and at most \((i+1)^3\) pilots. Expectations for complete waves upper-bound charged draws until first success.

Put \(y=F_h/h\ge m^{-2/3}\): for a diffuse target \(\|p\|_h\le m^{1-1/h}\le m^{2/3}\), while a majority target has \(F_h\ge h/m\). As \(m^{-1/2}\le y^{3/4}\) and \(\ell+1\le 2+\log_2(A_B y)\),
\[
 m^{-1/2}(\ell+1)^4\le L'_B\, y,\quad
 L'_B=8[(2+\log_2 A_B)^4+(16/(e\log2))^4],
\]
using \(\sup_{y\ge1}y^{-1/4}(\log y)^4=(16/e)^4\). The pre-\(\ell\) batch and pilot costs are at most \(24A_BF_h+Q_BL'_B F_h\). Later use \(h2^\ell<2A_BF_h\), \(\ell+t+1\le(\ell+1)(t+1)\), and the convergent explicit series
\[
 L''_B=\sum_{t\ge0}[2^t+(1+t)^3]e^{-\pi_B t^3/3}.
\]
Their expected batch and pilot cost is at most \((24A_B+Q_B L'_B)L''_B F_h\). The full constant in the upper bound can therefore be taken as \((24A_B+Q_B L'_B)(1+L''_B)+G_B\) at \(h\ge3\). Constants are for proof only. No \(B\)-dependent quantity appears in the adaptive recipe. This resolves a subdomain of P5; full arbitrary spectra need not satisfy (A).
