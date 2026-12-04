# The upper-integer formula can also underestimate the optimal mean

Let $h\ge32$, $0<d<1$, $a=h-d$, $L=1+d\log h$. Take
\[
 N=\lceil h^a\rceil,\qquad m=(1+N/h)^{-1},\qquad
 p_0=m,\quad p_i=m/h\ (1\le i\le N).
\]
Then, with absolute constants uniform in $h,d$,
\[
 \mathrm{OPT}_{a}(p)\asymp \frac{h^2}{m},\qquad
 F_h(p)+dR(p)\asymp\frac{h^2}{mL}.
 \tag{1}
\]
In particular a purported all-spectrum algorithm with mean $O(F_h+dR)$ cannot exist. This conclusion needs only a one-atom information lower bound and the exact spectrum. The matching constructive upper in (1) determines the actual fractional optimum up to absolute constants.

Together with the companion family $N=h^h$, this permits both
\[
 \frac{\mathrm{OPT}_{h-d}}{F_h+dR}\asymp 1+d\log h
 \quad\text{and}\quad
 \frac{\mathrm{OPT}_{h-d}}{F_h+dR}\asymp \frac1{1+d\log h}
\]
using the same two positive masses up to normalization. At $d=1/2$ and square $h$, one can take the exact real-power expression $N=h^{h-1/2}$. On either sequence the discrepancy diverges whenever $d\log h\to\infty$, including some approaches $d\downarrow0$ to the integer boundary.

## Exact scale on the reverse family

Write $B=N/h^a\in[1,1+h^{-a}]\subset[1,2]$. The relative powered sums over all smaller atoms are $S_a=B$ and $S_h=Bh^{-d}\le1$. The last inequality follows from $\lceil h^a\rceil\le h^h$. Thus the fractional top mass is $1/(1+B)\in[1/3,1/2]$, while its integer counterpart is $1/(1+B h^{-d})$. In the diffuse real-power branch,
\[
 F_a=\frac{a}{m[\exp(\log(1+B)/a)-1]}\asymp h^2/m .
\]
The real-power stopped-KL inequality $\mathrm{OPT}_a\ge(\log2/12)F_a$ gives the lower half of (1).

When $S_h<1$, the integer majority parameter is $b_h=d\log h-\log B\ge0$. Since $B\le2$, we have
\[
 (1-\log2)L\le1+b_h\le L.
\]
Also $L\le h$. The definition $mF_h=\max(h,h^2/(1+b_h))$ therefore gives $F_h\asymp h^2/(mL)$. When $S_h=1$ instead, $d\log h=\log B\le\log2$, so $L$ is bounded and the diffuse formula $F_h=h/[m(2^{1/h}-1)]$ gives the same order. Finally
\[
 mR=\frac{1+Bh}{1+B}\le h,\qquad dR\le h/m\le h^2/(mL).
\]

For the matching upper, use the explicit two-rate collision batch in the companion [construction](P5_ARBITRARY_SPECTRA_COUNTEREXAMPLE.md). Use pilot size $\lceil8h/m\rceil$ and batch size $h+\lceil12h^2/[m\log(1+B)]\rceil$. The pilot proof only used $N\le h^h$, and still identifies the top label with probability at least $1/2$. On a correct pilot the weighted occupancy proof applies with $s_j/M_j=(1+B)^{1/j}$ for $j=h-1,h$. Its two other rate ratios are $v_{*,h}/M_h=h^{d/h}/m\le2/m$ and $v_{*,h-1}/M_{h-1}=1/m$. Hence each attempt has success probability at least $1/[4(1+1/\Gamma(d))]$ on this input. Each of the two possible clocks costs at most $h/m$ in expectation there, even when the pilot chooses the wrong label. This gives total mean $O(h^2/m)$. The sampling rule uses $h,d$ and internal constants only. The sum of the two ticket types gives the required output law on all countable inputs after independent restarts.

## A two-level phase diagram

In fact the entire transition is determined. For $0\le\theta\le d$, take $N=\lceil h^{h-\theta}\rceil$ and $m=(1+N/h)^{-1}$, with the same masses $m,m/h$. Then
\[
 \mathrm{OPT}_{h-d}(p)\asymp
 \frac{h^2}{m[1+(d-\theta)\log h]},\qquad
 F_h(p)+dR(p)\asymp
 \frac{h^2}{m[1+\theta\log h]} .
 \tag{2}
\]
Indeed writing $B=N/h^{h-\theta}\in[1,2]$ gives $S_a=B h^{d-\theta}\ge1$ and $S_h=B h^{-\theta}\le1$. In the previous argument the fractional logarithm now equals $\log(1+B h^{d-\theta})\asymp1+(d-\theta)\log h$, and the integer majority parameter becomes $b_h=\theta\log h-\log B$. Its equality endpoint is handled as above. One still has $mR\le h$, and the same two-rate proof with $N\le h^h$ applies. Each $\theta$ specifies one numerical choice of the sampler's clocks and budget. Such a choice is universally exact, which suffices for the upper bound on the pointwise infimum in (2).

## Comparing the two candidate functions on every spectrum

Define $F_a$ by the integer functional's two formulas with real order $a$ throughout. On every countable input with finite $R$,
\[
 F_a+dR\le 5L(F_h+dR),\qquad
 F_h+dR\le 137L(F_a+dR).
 \tag{3}
\]
Both factors of order $L$ are attained by the two specified families. No upper bound on unrestricted $\mathrm{OPT}_a$ is used to prove (3). In particular this comparison does not assert $\mathrm{OPT}_a\asymp F_a+dR$ on all spectra.

For the first comparison, if the order-$h$ top atom has powered mass at most $1/2$, the same is true at $a$ and $\|p\|_a\ge\|p\|_h$, giving $F_a\le F_h$. A point mass is immediate. Otherwise let $i$ be the largest atom, $S_t=\sum_{j\ne i}(p_j/m)^t$, $b_t=-\log S_t$, $\rho=mR$ and $b_a^+=\max(b_a,0)$. Then $b_h>0$. Applying log convexity to the tail sum and using $S_{a-1}/S_a\le\rho(1+1/S_a)$ gives
\[
 b_h\le b_a+d\log[S_{a-1}/S_a]
 \le (1+d)b_a^+ +d\log(2\rho).
\]
The first inequality uses $0\le\log S_a-\log S_h\le d\log(S_{a-1}/S_a)$. If $d\rho\ge h^2$, the general upper bound $F_a\le a^2/(m\log2)$ shows $F_a\le dR/\log2$. If $d\rho<h^2$, then $d\log\rho\le2d\log h+1/e$ and
\[
 1+b_h\le 3(1+b_a^+)L.
\]
When $b_a>0$, comparing both pieces of the majority maximum yields $F_a\le3LF_h$. When $b_a\le0$, we have $F_a\le h^2/(m\log2)\le(3/\log2)LF_h$. Since $3/\log2<5$, the first statement in (3) follows. At $d=0$ the comparison is an equality, so the division by $d$ used here can be omitted in that case.

For the second comparison write $D_t=\log\sum_j(p_j/m)^t$. The collision functional itself satisfies
\[
 \frac h{\|p\|_h}\le 4(F_a+dR).
\tag{4}
\]
Indeed if $dR\ge h/\|p\|_h$ this holds. If $q_a(i)>1/2$, then $F_a\ge a/m\ge h/(2\|p\|_h)$. Otherwise assume $dR<h/\|p\|_h$ and $q_a(i)\le1/2$. From $D_a-D_h\le d\log\rho$,
\[
 \frac{D_a}{a}-\frac{D_h}{h}
 \le\frac d a\left(\frac{D_h}{h}+\log\rho\right)
 \le\frac d a\log(h/d)\le\log2 .
\]
For the last step $\log y/(y-1)$ decreases on $y\ge2$ and $y=h/d\ge2$. Thus $F_a\ge a\,m^{-1}e^{-D_a/a}\ge h/(4\|p\|_h)$. At $d=0$ the same claim follows from the two integer formulas.

Now repeat the deterministic case bounds of the [distortion proof](P5_SHARP_UNIFORM_DISTORTION.md), before its one-atom KL inequality is applied. For $h=2$, $F_2\le7/\|p\|_2$ and (4) supplies the result. For $h\ge3$, $d\rho\ge h^2$ gives $F_h\le dR/\log2$. If $D_h\ge h$, then $F_h\le h/[(1-e^{-1})\|p\|_h]$, controlled by (4). All other cases give $F_h\le(27e^3/4)LF_a$, with $27e^3/4<136$. Adding $dR$ completes the second inequality.
