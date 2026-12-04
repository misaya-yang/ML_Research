# A fixed-order bound for a dominant atom and a flat tail

Let $h\ge2$, $0<d<1$, $a=h-d$, $k=h-1$, and suppose the input has one atom of mass $m$ and $N$ atoms of mass $u$, where
\[
 r=m/u\ge16,\qquad S_h=N r^{-h}\le1,\qquad R=Z_{a-1}/Z_a .
\]
In the countable-domain model with all IID draws charged,
\[
 \mathrm{OPT}_a(p)\ \le\
 200(1+e)h(1+2^h)\left(\frac{r^{d/h}}m+dR\right).
 \tag{1}
\]
This is a pointwise upper bound. Each fixed choice of the numerical rates and budgets used below is universally exact. The pilot discovers the head label using only equality. The rate for a single procedure simultaneously adapting to all $m,u$ is not asserted here.

The elementary witness lower bounds are $\mathrm{OPT}_a\ge dR$ and $\mathrm{OPT}_a\ge h/(e\|p\|_h)\ge h/(2em)$ since $S_h\le1$. Hence (1) gives $\mathrm{OPT}_a\asymp_{h,C}m^{-1}+dR$ uniformly whenever $r^{d/h}\le C(1+dmR)$. The example below satisfies this condition despite the previous weighted logarithmic upper term being of order $R$.

## Weighted batch and occupancy factor

Use the [two-rate collision batch](P5_ARBITRARY_SPECTRA_COUNTEREXAMPLE.md), with $\gamma=1/\Gamma(d)\le ed$. A type-I ticket for label $i$ has weight $c_i^{-d}$ and removes $h$ matched observations. A type-II ticket has weight $\gamma c_i^{1-d}$ and removes $k$ matched observations and one unrestricted observation. The complete weight is
\[
 W(C)=\sum_i c_i^{-d}(C_i)_h+(n-k)\gamma\sum_i c_i^{1-d}(C_i)_k .
\]
After deleting the selected positions, pass with probability $W(C)/D(V)$, where $D(V)=\max_{H:|H|=h}W(V+H)$. Conditional on the independent pilot, set $J=(n)_h\mathbb E[1/D(V)]$. The clock invocation masses at $i$ are $Jc_i^{-d}p_i^h$ and $J\gamma c_i^{1-d}p_i^k$. The two Poisson clock identities combine to give per-attempt output mass $Jp_i^a$, hence $JZ_a\le1$. Stop the type-I clock at the first match if it precedes gamma-clock expiry. Its mean cost is at most $\min(d/c_i,1/p_i)$. Type II has mean cost $1/p_i$. Independent restarts preserve exactness on every countable law.

First consider the ideal rates $c_i=p_i$ on the support, with rate $u$ on unseen labels outside the support. Put $b_0=n-h$ and $v_{ij}=c_i^{(a-j)/j}$ at $j=k,h$. The largest multiplier satisfies
\[
 \frac{\sup_i v_{ih}}{Z_a^{1/h}}\le\frac{r^{d/h}}m,\qquad
 \frac{\sup_i v_{ik}}{Z_a^{1/k}}\le\frac1m ,
\]
by $Z_a\ge m^a$. Since $V_i+h\le3h+[(V_i)_{2j}]^{1/(2j)}$, the triangle inequality in $L^j$, followed by the multinomial factorial moments, gives
\[
 \left\|\max_i v_{ij}(V_i+h)\right\|_{L^j}
 \le 3h\sup_i v_{ij}+b_0
       \left(\sum_i(v_{ij}p_i)^{2j}\right)^{1/(2j)}
 \le3h\sup_i v_{ij}+b_0 Z_a^{1/j}.
\]
Indeed $\sum_i(v_{ij}p_i)^j=Z_a$ and the $2j$ norm is at most the $j$ norm. Thus at $b_0\ge3h r^{d/h}/m$ the displayed norm is at most $2b_0Z_a^{1/j}$.

The single-cell increments of each weighted falling factorial are nondecreasing. The largest increment from reinserting $h$ observations is therefore achieved by putting all $h$ in one cell, and is bounded at order $j$ by $\max_i[v_{ij}(V_i+h)]^j$. Its expectation is at most $2^j(n)_jZ_a$. The residual order-$j$ weight has expectation $(b_0)_jZ_a\le(n)_j Z_a$. Using $(n-k)(n)_k=(n)_h$ in the two orders gives
\[
 \mathbb E D_{\rm ideal}(V)\le (1+2^h)(1+\gamma)(n)_h Z_a .
\]
Jensen's inequality gives the occupancy factor $g_h=1/(1+2^h)$ and per-attempt success at least $g_h/(1+\gamma)$ for the ideal rate assignment.

## Finding the head and charging all trials

For efficiency at the specified input choose rational constants $7m/8\le M\le m$ and $7u/8\le U\le u$. Such a choice defines an ordinary algorithm without real-valued advice at run time. Take $b=\lceil32h/M\rceil$ pilot draws, and assign rate $M$ to a most frequent observed label and $U$ to all others. On an independent batch choose $n=h+\lceil4h(M/U)^{d/h}/M\rceil$. Any computable upward rounding with overshoot at most two works. Then $3h r^{d/h}/m\le n-h$, $b\le38h/m$ and $n\le8h r^{d/h}/m$. For the last two bounds use $h\ge2$, $m\le1$ and $(8/7)^{1+d/h}<3/2$.

The head's pilot count has mean between $32h$ and $38h$. Chebyshev bounds its probability of falling below $16h$ by $38/(256h)$. Each other count has mean at most $38h/r$. A binomial factorial-moment bound and $N\le r^h$ give
\[
 \Pr(\text{some other count reaches }16h)
 \le r^h [38e/(16r)]^{16h}
 \le [16(8/16)^{16}]^h=4096^{-h}.
\]
The pilot therefore chooses the true head with probability at least $1/2$. On this event each actual type-I weight is at most $8/7$ times its ideal value, and each actual type-II weight at most its ideal value. This bound also holds on the virtual default cell. Hence $D(V)\le(8/7)D_{\rm ideal}(V)$ and the unconditional chance of success is at least $g_h/[4(1+e)]$.

For every pilot outcome, labels assigned their correct rate class have $c_i/p_i\in[7/8,1]$. Their total clock cost per attempt is bounded by
\[
 J\sum_{i\ {\rm correctly\ classified}}
       [d c_i^{-1-d}p_i^h+\gamma c_i^{1-d}p_i^{h-2}]
 \ \le\ (2+e)dR ,
\]
using $JZ_a\le1$ and $(8/7)^{1+d}<2$.

On a wrong pilot only two labels are misclassified. For the true head both available clocks stop no later in draw count than its first match, so its two mutually exclusive invocations cost at most $1/m$ in expectation on that attempt. For the wrongly designated tail label the type-I cost is at most $d/M\le2d/m$. Its type-II contribution, including the probability of invocation, is at most
\[
 J\gamma M^{1-d}u^{h-2}\le
 \gamma m^{1-d}u^{h-2}/Z_a\le ed/m ,
\]
since $h\ge2$, $u\le m$ and $Z_a\ge m^a$. Thus misclassification costs at most $6/m$ on every attempt. The total mean per attempt is at most $50h[r^{d/h}/m+dR]$. Fresh restart and the success bound prove (1).

## A gray-tail sequence near the upper integer

Take $h=3$, $m=t=\exp(-1/d^2)$, $v=2+d/2$, $N=\lceil t^{-v}\rceil$ and $u=(1-t)/N$, as $d\downarrow0$. Write $S_j=N(u/t)^j$. Because $N/t^{-v}\to1$, uniformly over the bounded orders used here $S_j\sim t^{v(j-1)-j}$. Consequently
\[
 S_3\sim t^{1+d}\to0,\quad S_2\sim t^{d/2}\to0,\quad
 S_a\sim t^{1-d^2/2}\to0,\quad
 S_{a-1}\sim t^{-(d+d^2)/2}\to\infty .
\]
In particular the hypotheses of (1) hold eventually and
\[
 mR=\frac{1+S_{a-1}}{1+S_a}\sim \exp[(1+d)/(2d)],\qquad
 \frac{r^{d/3}}{dmR}\sim
 \frac{1}{d}\exp[-1/(6d)-1/3]\longrightarrow0 .
\]
Thus $\mathrm{OPT}_{3-d}\asymp dR$ along this sequence with absolute constants.

To compare the earlier logarithmic bound, its scale is $M_{\rm old}=Z_2/Z_3=t^{-1}(1+S_2)/(1+S_3)\sim t^{-1}$. The combined tail probability under $q_{a-1}$ tends to one and $d\log[1/(M_{\rm old}u)]\to\infty$. Its weighted logarithmic term is therefore asymptotic to $R$. The new estimate improves that upper certificate by a factor of order $1/d$ on this example. The proof covers the stated dominant-head condition and does not resolve all fixed-order spectra.
