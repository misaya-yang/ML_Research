# Fixed exponent 11/4: a competitive factor below 21.8

For every unknown countable input \(p\), the actual square collision-map CFTP proposal followed by the order-two Wald gate at \(\alpha=11/4\) satisfies
\[
 U_2(p)<21.8\,{\rm OPT}_{11/4}(p).
\]
The earlier all-input upper bound in `gate_theory.md`, Theorem 5, was 27.17. The factor-ten question against the unrestricted optimum remains open. The exact method, including discarded draws, is unchanged.

Let \(s=7/4\), \(R=Z_s/Z_{11/4}\), \(\lambda=\sqrt{Z_2}\), \(\mu=E J_2\), and let \(B\) be the mean number of CFTP maps. Define \(w_i=p_i^s/Z_s\) and \(M_j=\sum_iw_i^{1+j/7}\). Put \(H=M_1^{7/8}=\lambda^s/Z_s\) and \(D=M_{11}/M_4\). Both are in \((0,1]\). The exact Wald identity gives
\[
 U_2/R=2+(8\mu\lambda)^{1/4}BH. \tag{1}
\]
The conditional one-label tilt lower bound is \({\rm OPT}/R\ge(1+11D)/4\). The pathwise three-sighting witness also gives \({\rm OPT}\ge E J_3\ge g_3/Z_3^{1/3}\), with \(g_3=6^{1/3}\Gamma(4/3)>81/50\). Indeed $-\log\Pr(\mathrm{Pois}(v)<3)\le v^3/6$ by the derivative $v^2/[2(1+v+v^2/2)]\le v^2/2$. Independence gives survival at least $\exp(-t^3Z_3/6)$ and integration gives the stated constant. For example, this last strict numerical bound follows on integrating the degree-19 Taylor lower bound for \(e^{-t^3/6}\) on \([0,3]\), since \(g_3=\int_0^\infty e^{-t^3/6}dt\). Hölder and Jensen under law \(w\) give \(M_5\le M_4^{6/7}M_{11}^{1/7}=M_4D^{1/7}\) and \(M_4\ge M_1^4\). Therefore
\[
 \frac{{\rm OPT}}R\ge\max\left\{\tfrac14(1+11D),\;
 \frac{81}{50}\,H^{64/21}D^{-1/21}\right\}, \tag{2}
\]
since \(1/(RZ_3^{1/3})=M_4/M_5^{1/3}\).

The powers of \(w_i\) are positively correlated under law \(w\), so \(D\ge M_7\) (apply this to \(w_i,w_i^{4/7}\)). Accordingly \(M_4\le M_7^{4/7}\le D^{4/7}\) and \(H^8=M_1^7\le M_7\le D\). With \(z_i=p_i/\lambda=(w_i/H)^{4/7}\),
\[
 \|(z_i)\|_{9/2}\le A:=\min\{1,(D^{22}/H^{36})^{1/63}\}.
\]
Indeed \(\sum z_i^{9/2}=H^{-18/7}M_{11}\le H^{-18/7}D^{11/7}\), and \(\sum z_i^2=1\). For distinct \(i,j\), norm comparison in dimension two gives \((z_i+z_j)/2\le2^{-2/9}A\) and \(z_i^2+z_j^2\le2^{5/9}A^2\).

## Collision length and pair survival

An order-two Poisson collision time rescaled by the norm \(\lambda\) has survival \(e^{-\Phi(u)}\) with \(\Phi'(u)=\sum_i z_i^2 u/(1+z_i u)\ge u/(1+A u)\). Thus \(\Phi(u)\ge[Au-\log(1+Au)]/A^2\). For \(v\ge0\),
\[
 v-\log(1+v)\ge v^2/[2(1+2v/3)]
\]
by differentiation: the derivative of the difference is \(v^3/[9(1+v)(1+2v/3)^2]\). Consequently if \(Y=\sqrt{2\Phi(u)}\) at the random rescaled collision time, \(Y\) is Rayleigh and \(u\le Y+AY^2/3+A^2Y^3/18\), by the quadratic formula and \(\sqrt{1+t}\le1+t/2\). Its first three moments are \(\sqrt{\pi/2},2,3\sqrt{\pi/2}\). The existing upper \(\mu\lambda\le2\) and \(\pi<22/7\) give
\[
 \mu\lambda\le M(A):=\min\{2,(627/500)(1+A^2/6)+2A/3\}. \tag{3}
\]
The same estimate applies when the Poisson rates sum to less than one, using their own Euclidean norm for time rescaling.

At the first collision time \(T\), conditional on its time and winner the other labels are absent independently with probabilities \(1/(1+p_i T)\). A given pair merges whenever both refresh, in the equivalent construction that also assigns an irrelevant refresh bit to the winner. Arithmetic-geometric mean and convexity of \((1+u)^{-2}\) show its survival probability is bounded by
\[
 1-[1+2^{-2/9}A M(A)]^{-2}.
\]
The earlier all-law pair survival bound is \((1+e^{-2})/2<71/125\). For a further estimate condition on the outside pair's first repeat time \(S\). The calculation in `gate_theory.md`, Theorem 5, bounds survival by \(g((p_i+p_j)S)\) in conditional expectation, where \(g(v)=[1+(v-1)e^{-v}]/2\). The function \(v\mapsto g(\min(v,2))\) is an increasing concave upper envelope. Use \(b=147/100>2^{5/9}\), \(z=429/500>2^{-2/9}\). If \(r=\sqrt{1-bA^2}>0\), the outside Euclidean norm is at least \(r\lambda\), and (3), applied outside, gives \(ES\le M(A/r)/(r\lambda)\). Thus an additional survival upper bound is
\[
  g(\min\{2,2z A M(A/r)/r\}).
\]
Use the minimum \(\rho\) of all available upper bounds, outward-rounding \(2^{-2/9}\) to \(z\) wherever needed. The existing two-map estimates give \(\Pr(B_{\rm count}>2+j)\le\min\{7/8,(\pi/2)\rho^j\}\). Summing either from \(j=1\) or \(j=2\) yields
\[
 B\le 23/8+\min\left\{\tfrac78+\tfrac{11}7\rho^2/(1-\rho),\;\tfrac{11}7\rho/(1-\rho)\right\}. \tag{4}
\]

## Rational certificate

`fixed_ratio_check.py` starts at the entire square \([0,1]^2\) in \((D,H)\). On a box it discards only \(H_{\min}^8>D_{\max}\). Otherwise it bounds \(A\) using \(D_{\max},H_{\min}\), obtains upper bounds for (3) and (4), and uses \(H_{\max}\) in (1). The first entry of (2) uses \(D_{\min}\), and its second uses \(D_{\max},H_{\min}\). Dyadic root bounds of spacing \(2^{-16}\) use exact integer comparisons. For \(g(v)\) below its maximum, Taylor polynomials of degree 17 when \(v<1\), or 16 when \(v\ge1\), give an outward upper bound. An acceptably bounded box ends the recursion; every other box splits into four equal children. Each upper expression used for (3)–(4) is monotone as required: in particular the bound for \((p_i+p_j)ES\) increases with \(A\) and decreases with the outside norm lower bound. At the boundaries, zero denominators use the trivial bound \(A\le1\).

The exact-arithmetic run certified 1,671 boxes and discarded seven boxes as infeasible. Its deepest path had 14 subdivisions. The largest upper endpoint over the retained boxes, rounded upward to eight decimal places, was 21.79991758. The checks include the strict rational Taylor lower bound on \(g_3\). Reproduce with `python -B fixed_ratio_check.py`; the saved output is `fixed_ratio_receipt.json`.
