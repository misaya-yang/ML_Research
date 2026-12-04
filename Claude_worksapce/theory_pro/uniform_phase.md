# The uniform phase diagram, including the boundary layer

**PROVEN.** Write $h=\lceil\alpha\rceil\ge2$, $d=h-\alpha\in[0,1)$, and
$$
 H_h(N)=\frac{hN}{N^{1/h}-1},\qquad N\ge2.
$$
For full-domain exact algorithms evaluated on the uniform law on an unknown set of size $N$,
$$
 \frac{H_h(N)+dN}{145}\le {\rm OPT}_\alpha(U_N)
 \le 64 H_h(N)+4dN.                                      \tag{1}
$$
A single algorithm with no knowledge of $N$ achieves $60000[H_h(N)+dN]$ simultaneously. At $N=1$, the optimum is exactly $h$. The constants are absolute. For computable exponents everything below is an algorithm with independent fair bits and equality queries. For arbitrary real parameters use the usual free parameter-dependent auxiliary randomness, or specify an oracle for the parameter and supply its integer branch. The only cost counted is IID oracle labels. No claimed Lean build.

**Consequences.** For fixed $h$, the scale on the left of the integer is $N^{1-1/h}+(h-\alpha)N$. For example $\alpha=3-1/N$ has complexity of order $N^{2/3}$. At fixed nonintegral exponent it is linear in $N$. As $h$ grows past $\log N$ the integer term becomes comparable to $Nh^2/\log N$. These statements concern unknown laws, including when the evaluating law happens to be uniform. The upper bound uses no promise concerning the law.

## 1. Lower bound

Every finite output cylinder with output $x$ has at least $h$ appearances of $x$. Otherwise change $p_x$ to a positive $u\downarrow0$, hold the conditional law off $x$ fixed with positive mass on every other transcript label, and give another label positive limiting mass. The cylinder's probability is at least a positive constant times $u^j$ where $j<h$, whereas its containing event has probability of order $u^\alpha$. Aggregate random seeds giving that stopping decision before comparing. Countability lets a positive-probability violation be reduced to one cylinder. The conditional-tilt proof in the fractional audit gives the independent lower bound $dN$ when $d>0$.

Put $z=\log(N)/h$, $s=N^{1/h-1}$. If $z\ge1$, a union bound over position subsets gives $\Pr(T\le t)\le (ts)^h/h!$. At $t=\lfloor(h!/2)^{1/h}/s\rfloor$, $ET\ge(t+1)/2\ge h/(4es)$. We used $\log h!\ge\int_1^h\log u\,du\ge h\log h-h$. Since $1/s=(1-e^{-z})H_h(N)/h$, this gives at least $H_h(N)/144$.

If $z\le1$, use the single-atom log-likelihood tilt in the integer audit. Its diffuse lower bound applies verbatim for real power $a=\alpha$: at $U_N$, $ET\ge (\log 2/12)aN/(N^{1/a}-1)$. For clarity, put $b=1/N$, $t=N^{1/a}-1$, $v=t/(1+t)$, $w=\log(1+2t)$ and $K_b(w)=\log(1+b(e^w-1))-bw$. Stopped KL gives $ET K_b(w)\ge K_b(aw)$. Using $w\ge 2t/(1+t)$ gives $K_b(w)\le2btv$. At $\log(1/b)$, $K_b'$ equals $(1-b)^2/(2-b)\ge1/6$, and $aw=\log(1/b)+a\log(1+v)$. Hence $K_b(aw)\ge a v\log2/6$ by convexity. Now $h/a\le2$, and $(e^{(h/a)z}-1)/(e^z-1)\le e^z+1\le e+1$. The result is $ET\ge[\log2/(24(e+1))]H_h(N)>H_h(N)/144$. Combining the two lower bounds gives (1).

## 2. Two bounded coins

Assume $0<d<1$. Fix a positive number $c$, a label $x$ with $p=p_x>0$, and write $w=p/c$. A unit-rate Poisson process marked with IID source labels can be generated from independent unit exponentials and source calls. Its first $x$-mark time has survival $e^{-pt}$, by the Poisson series for zero hits. Define two coins.

* Draw a gamma clock $G$ of shape $d$ and rate $c$. Query all marks through $G$, and accept if none is $x$. Its mean is $A(w)=(1+w)^{-d}$ by integrating the gamma density. Its mean raw cost is $d/c$.
* Run until the first $x$-mark, with time $T_x$. Put $S=cT_x\sim\mathrm{Exp}(w)$ and accept with probability $f_d(S)=(1-e^{-S})S^{d-1}$. This lies in $[0,1]$, since $1-e^{-s}\le\min(s,1)$. This coin has mean $B(w)=E f_d(S)$ and mean raw cost $1/p$. Only a positive-mass label can be proposed. The waiting time is finite almost surely on every input.

Direct integration gives
$$
 B(w)=w\Gamma(d)\{w^{-d}-(1+w)^{-d}\}.
$$
With $b=c/\Gamma(d)$ and $k=h-1$, the identity needed by the sampler is
$$
 p^h A(w)+ b p^k B(w)=c^d p^{h-d}.                       \tag{2}
$$
Both weights are positive. Long waits in the second coin will be charged only on rounds where it is actually called. Independently sampling $S\sim\mathrm{Exp}(w)$ from a known rate would require $p_x$; the marked-process construction above uses only equality with $x$.

## 3. One fixed batch with two kinds of tuples

Take $n\ge h$ fresh draws, and write $(a)_j=a(a-1)\cdots(a-j+1)$ for falling factorials, zero when $a<j$. Use ordered lists of $h$ distinct positions. A type I ticket of weight 1 requires all $h$ labels equal to $x$. A type II ticket of weight $b$ requires only the first $k$ equal to $x$. Its last position is unrestricted, even when it also equals $x$. A tuple may give a ticket of both types. At full histogram $C$ their total weight is
$$
 W(C)=\sum_i(C_i)_h+b(n-k)\sum_i(C_i)_k.
$$
If $W=0$, restart. Otherwise pick a ticket proportional to weight. Remove **all $h$ positions** of that ticket, leaving histogram $V$. Define $D(V)=\max W(V+H)$ over histograms of any $h$ added labels. This depends only on the residual. It is positive and finite. The maximum exists and can be computed by considering the observed labels and $h$ fresh symbols, or by putting all $h$ at a largest residual cell. The latter maximizes each sum of falling factorials since its single-unit increments $j(t)_{j-1}$ are nondecreasing. Thus $W(C)\le D(V)$. Pass with probability $W(C)/D(V)$, then run the ticket's coin from §2 and output $x$ on success. Otherwise restart with independent input.

For a particular ordered tuple, the probability of selecting and passing a valid ticket, given all input positions, is its weight divided by $D(V)$. Outside those positions the residual has the same IID histogram law for either ticket. Write $J=(n)_h E[1/D(V)]$. Hence the probability of running coin I for $x$ equals $J p_x^h$, and that of running coin II equals $J b p_x^k$. Equation (2) gives per-round output mass $Jc^d p_x^\alpha$. The success probability $P=Jc^dZ_\alpha>0$. Fresh independent rounds are exact, including on countably infinite support. If $n,c$ are drawn from a fresh pilot on each round, conditioning gives the same law on every successful round. Averaging the *unnormalized* masses only changes the common multiplier.

## 4. Occupancy bound with absolute constants

At $U_N$, let $u=n-h$, $m=1/N$, $s=\|p\|_h$, and $M_0=\max_i V_i$. Suppose $u\ge6H_h(N)=6h/(s-m)$. Put $Y=\sum_i(V_i)_{2h}$. Deterministically $M_0\le2h-1+Y^{1/(2h)}$, by looking at the largest cell. Counting ordered positions gives $EY=(u)_{2h}Z_{2h}$. The $L^h$ triangle inequality and Cauchy–Schwarz give
$$
 \|M_0+h\|_h\le3h+u\|p\|_{2h}\le3h+u\sqrt{ms}\le us.
$$
Here $s-\sqrt{ms}\ge(s-m)/2$. For $j=k,h$, adding $h$ atoms increases the $j$-tuple sum by at most $(M_0+h)^j$ using the maximization rule above. As $\|p\|_j\ge s$, its expectation is at most $u^j Z_j\le(n)_j Z_j$, and the expected original residual sum is $(u)_jZ_j\le(n)_jZ_j$. Therefore
$$
 ED\le 2(n)_h[Z_h+bZ_k].
$$
Jensen gives $P\ge t^d/[2(1+t/\Gamma(d))]$, $t=cN$, since $Z_k/Z_h=N$ and $c^d Z_\alpha/Z_h=t^d$.

## 5. Pointwise upper, counts including failures

Set $c=1/N$, $n=h+\lceil6H_h(N)\rceil\le8H_h(N)$. Each such fixed choice defines a universal sampler; this particular bound is on the pointwise infimum. The total cost per output is the per-round mean divided by $P$, since the event of reaching a round is independent of its cost. The batch contributes at most $2(1+1/\Gamma(d))n$. The respective coin invocation probabilities divided by $P$ are exactly 1 and $1/\Gamma(d)$. As $\Gamma(1+d)\ge\int_1^\infty e^{-v}dv=1/e$, $1/\Gamma(d)\le ed$. Total cost is at most $16(1+e)H_h(N)+(1+e)dN\le64 H_h(N)+4dN$. For $d=0$ just take type I without its clock; §4 gives success at least $1/2$ and the same bound.

## 6. One algorithm for all unknown support sizes

Redraw the following pilot each round. Make two independent first-repeat blocks of lengths $L_1,L_2$, put $K=\max(L_1,L_2)^2\ge4$, set $c=1/K$ and $n=h+\lceil12H_h(K)\rceil$. For $d=0$ use only type I. Each pilot finishes almost surely for every discrete $p$, since the second arrival of any fixed positive-mass label suffices.

At $U_N$ write $L$ for a first repeat. The next-draw repeat hazard after $j$ distinct draws is $j/N$, so $1=N^{-1}\sum_j j\Pr(L>j)=E[L(L-1)]/(2N)$. Since $L\le N+1\le2N$, $EL^2\le4N$, and $EK\le8N$. A union bound gives $\Pr(L\le v)\le v^2/(2N)$. By independence, $\Pr(K<N/y)\le1/(4y^2)$ for $y\ge1$. Hence $E[N/K]\le5/4$, and by Markov $\Pr(N\le K\le32N)\ge1-1/4-1/4=1/2$.

The function $H_h(x)$ increases on $x\ge4$: the sign of its derivative is that of $(1-1/h)x^{1/h}-1$, and $(h/(h-1))^h\le4$ $the real function (z\log(1+1/(z-1))) decreases for (z>1) by (log(1+v)\le v)$. On $[2,4]$ the maximum is at an endpoint, and $H_h(2)/H_h(4)=(1+2^{1/h})/2<2$. Thus on the good event $n-h\ge6H_h(N)$, $t\in[1/32,1]$ and $P\ge1/[64(1+e)]$. The unconditional success probability is at least $1/[128(1+e)]>1/512$. The same bound holds for the integer branch.

Also $H_h(K)\le H_h(N)\max(1,K/N)$: for $K\ge N$ this follows from the denominator and for $N>K\ge4$ from monotonicity. Thus $En\le110 H_h(N)$, since $h+1\le2H_h(N)$. The pilot costs at most $4\sqrt N\le4H_h(N)$ in expectation. For any fixed pilot, the ratio of the two invocation probabilities is $bZ_k/Z_h=t/\Gamma(d)$, hence the chance of invoking coin II is at most that ratio. The per-round additional expected cost is at most $dEK+N E[N/K]/\Gamma(d)\le(8+5e/4)dN$. Independent restarts give $512[114H_h(N)+(8+5e/4)dN]\le60000[H_h(N)+dN]$. This is a single adaptive universal procedure. The finite constant in (1) refers to the pointwise infimum. 

At a point mass the witness lower bound is $h$. For an integer, the elementary $h$-agreement sampler uses exactly $h$ there. For a fractional exponent, take $k$ agreeing fresh samples and apply the raw match Mendo factory; at the point mass the first gate bit is a match, so exactly $h$ samples suffice. This proves the endpoint entry without a promise.

## What is left on general spectra

For a general law the construction yields an exact numerator $c^d Z_\alpha$, whereas the batch envelope involves $Z_h+(c/\Gamma(d)) Z_k$. The cancellation at uniformity uses $Z_k=N Z_h$. Plugging in an estimate of support size on a highly nonuniform law does not establish an absolute instance bound. Section 6 guarantees a.s. exactness there; its complexity proof is specifically for uniform evaluations.
