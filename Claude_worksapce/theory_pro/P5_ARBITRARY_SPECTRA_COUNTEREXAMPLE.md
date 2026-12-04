# A nonuniform family separates fractional and upper-integer instance complexity

Let an algorithm see IID draws from an unknown probability law on a countable set, compare labels for equality and use independent random bits. It must terminate almost surely and return law $q_a(i)=p_i^a/Z_a$ on every input, where $Z_a=\sum_i p_i^a$. Its cost is the number of oracle draws. Write $\mathrm{OPT}_a(p)$ for the infimum of its expected cost at $p$ over such algorithms.

## The result

For every integer $h\ge32$, let $a=h-1/2$, $N=h^h$, $m=(1+h^{h-1})^{-1}$, and let $p^{(h)}$ have one atom of mass $m$ and $N$ atoms of mass $m/h$. Neither the name of the largest atom nor the support is supplied to the sampler. With absolute constants,
\[
 \mathrm{OPT}_a(p^{(h)})\asymp\frac{h^2}{m\log(1+\sqrt h)}.
 \tag{1}
\]
For the same law, the integer instance functional and fractional witness term are
\[
 F_h(p^{(h)})=\frac{h}{m(2^{1/h}-1)},\qquad
 R=\frac{Z_{a-1}}{Z_a}
   =\frac{1+h^{3/2}}{m(1+\sqrt h)}.
 \tag{2}
\]
In particular, $\mathrm{OPT}_a(p^{(h)})/[F_h(p^{(h)})+(h-a)R]\to0$. The proposed all-spectrum absolute-constant equivalence fails in its lower-bound direction. All its finite- and geometric-family statements with their original quantifiers are compatible with (1). The positive mass ratio of the present family is $h$.

At exponent $h$, the atom of mass $m$ and the collection of smaller atoms each carry half of the output. At $h-1/2$, the smaller atoms have $\sqrt h$ times the powered mass of the largest atom. The instance is easier at the fractional exponent by a factor of order $\log h$.

## An exact batch with a separate clock rate for each label

This construction works on every countable input. Fix $h\ge2$, $0<d<1$, $k=h-1$, $a=h-d$, a batch size $n\ge h$ and positive rates $c_i$. A pilot independent of the batch may choose the rates. In the application they consist of one distinguished label and one finite, positive default rate for all other labels. Write $(v)_j=v(v-1)\cdots(v-j+1)$ for the falling factorial, with value zero at nonnegative integers $v<j$, and set $\gamma=1/\Gamma(d)$.

In the histogram $C$ of $n$ fresh observations the total ticket weight is
\[
 W(C)=\sum_i c_i^{-d}(C_i)_h
     +(n-k)\gamma\sum_i c_i^{1-d}(C_i)_k .
\]
The first tickets are ordered $h$-tuples all equal to $i$. The second are ordered $h$-tuples whose first $k$ positions equal $i$, with an unrestricted final position. If $W(C)=0$, the attempt fails. Otherwise select a ticket proportionally to its weight and remove all its $h$ positions. Write $V$ for the remaining histogram and
\[
 D(V)=\max_{H:\ |H|=h}W(V+H).
\]
The maximum in this application can be computed by trying each observed cell, the pilot's distinguished cell, and a fresh cell at its default weight. For a fixed residual each single-cell weight is a nonnegative combination of falling factorials with nondecreasing first differences. Consequently an allocation of $h$ new observations cannot exceed its largest increment from putting all $h$ in one cell. Pass the selected ticket with probability $W(C)/D(V)$.

After a passed first ticket, generate a gamma clock of shape $d$ and rate $c_i$, then accept if no mark $i$ occurs in a fresh unit-rate Poisson process marked by fresh oracle draws through the clock. This has acceptance probability $A(w)=(1+w)^{-d}$, $w=p_i/c_i$, and mean query cost at most $d/c_i$. After a passed second ticket, observe a fresh marked process until its first $i$, at time $T_i$, and accept with probability $(1-e^{-c_iT_i})(c_iT_i)^{d-1}$. This belongs to $[0,1]$ by $1-e^{-s}\le\min(1,s)$. Since $c_i T_i$ has exponential law of rate $w$, its acceptance probability is
\[
 B(w)=w\Gamma(d)\left[w^{-d}-(1+w)^{-d}\right],
\]
and its mean query cost is $1/p_i$. For each positive-mass label,
\[
 c_i^{-d}p_i^h A(p_i/c_i)
  +\gamma c_i^{1-d}p_i^k B(p_i/c_i)=p_i^a. \tag{3}
\]

Conditional on the pilot, a designated ordered list of $h$ distinct positions contributes its ticket weight times the indicator of its match condition divided by $D(V)$, before the corresponding clock is run. Its residual is independent of the removed observations. Both kinds of ticket remove the same number of positions. The probability of outputting $i$ on this attempt is exactly
\[
 (n)_h\,\mathbb E[D(V)^{-1}\mid\mathrm{pilot}]\,p_i^a. \tag{4}
\]
All quantities are finite in the two-rate construction. Each attempt has positive success probability on every input, since an $h$-match at any fixed positive-mass atom can pass and its first-clock test has positive success probability. The two clocks terminate almost surely. Independent repetition with a fresh pilot on each attempt yields a universally exact sampler. Fixed choices of rates and sample sizes affect only the cost. In the family above they are explicit functions of the supplied exponent $h-1/2$.

## An occupancy bound for weighted tickets

On the event that the pilot identifies the true largest atom, set $c_i=p_i$ on every positive atom. Outside the support the default rate is $m/h$. Write $u=n-h$ and let $V$ be an IID residual of $u$ draws. For $j=k,h$ put
\[
 v_{ij}=c_i^{(a-j)/j},\quad s_j=Z_a^{1/j},\quad M_j=m^{a/j},\quad v_{*,j}=\sup_i v_{ij}.
\]
The identity $v_{ij}p_i=p_i^{a/j}$ holds on the support. On its complement both sides are zero. The definition of $v_{ij}$ in the two terms removes the factor $\gamma$, which will be restored after bounding both terms.

For each cell,
\[
 V_i+h\le 3h+[(V_i)_{2j}]^{1/(2j)}.
\]
This follows directly from the smallest factor in the falling factorial when $V_i\ge2j$; for smaller counts the bound holds as well. From the triangle inequality in $L^j$, Jensen's inequality and the multinomial factorial moments,
\[
 \begin{aligned}
 \left\|\max_i v_{ij}(V_i+h)\right\|_{L^j}
 &\le3h v_{*,j}
   +\left(\sum_i v_{ij}^{2j}\mathbb E (V_i)_{2j}\right)^{1/(2j)}\\
 &\le3h v_{*,j}+u\left(\sum_i(v_{ij}p_i)^{2j}\right)^{1/(2j)}
 \le3h v_{*,j}+u\sqrt{M_j s_j}.
 \end{aligned} \tag{5}
\]
The last inequality uses $(v_{ij}p_i)^j\le M_j^j$ and $\sum_i(v_{ij}p_i)^j=Z_a$.

In this family,
\[
 \frac{s_j}{M_j}=(1+\sqrt h)^{1/j},\qquad
 \frac{v_{*,h}}{M_h}=\frac{h^{1/(2h)}}m\le\frac2m,\qquad
 \frac{v_{*,k}}{M_k}=\frac1m .
\]
Take
\[
 u=\left\lceil\frac{12h^2}{m\log(1+\sqrt h)}\right\rceil,
 \qquad n=h+u .
\]
Since $(s_j-M_j)/M_j\ge\log(1+\sqrt h)/j$, the inequality $u(s_j-M_j)\ge6h v_{*,j}$ holds for both orders. Also $s_j-\sqrt{M_j s_j}\ge(s_j-M_j)/2$. Thus (5) is at most $u s_j$.

The largest increment after restoring $h$ observations in the order-$j$ sum is bounded by $\max_i[v_{ij}(V_i+h)]^j$ because the maximum occurs in one cell. Its expectation is at most $u^j Z_a\le(n)_j Z_a$. The expected residual order-$j$ sum is $(u)_j Z_a\le(n)_j Z_a$. Combining the two orders and using $(n-k)(n)_k=(n)_h$ gives
\[
 \mathbb E D(V)\le 2(n)_h(1+\gamma)Z_a .
\]
Equations (4) and Jensen's inequality now give single-attempt success at least $1/[2(1+\gamma)]$ conditional on a correct pilot.

## Learning the distinguished label and charging failed attempts

Use $b=\lceil8h/m\rceil$ independent pilot draws. Choose a most frequent observed label, breaking ties by first appearance. Give this label rate $m$ and every other label rate $m/h$. This requires only equality comparisons. The expected count of the largest atom is between $8h$ and $9h$. By Chebyshev the probability that this count is below $4h$ is at most $9/(16h)$. Each smaller atom has mean count at most (9). The binomial factorial moment bound $\Pr(C_i\ge L)\le(e\mathbb E C_i/L)^L$ and a union bound give
\[
 \Pr(\max_{i\ne0} C_i\ge4h)
 \le h^h\left(\frac{9e}{4h}\right)^{4h}
 \le\left(\frac{7^4}{h^3}\right)^h<\frac18\qquad(h\ge32).
\]
Thus the pilot is correct with probability at least $1/2$. The unconditional success probability on this input is at least $1/[4(1+\gamma)]$. On every pilot outcome the first-clock cost is at most $d h/m$ in expectation and the second-clock cost is at most $h/m$, since every proposed atom has mass at least $m/h$. At most one clock is invoked. The expected attempt cost is at most $b+n+h/m$. Summing over independent reached attempts, including every failed batch, gives
\[
 \mathbb E T\le4(1+1/\sqrt\pi)(b+n+h/m)
 =O\!\left(\frac{h^2}{m\log(1+\sqrt h)}\right).
 \tag{6}
\]
On laws outside this family the same program is universally exact, although the cost analysis (6) uses this family's masses. It does not need access to $p$, to a list of names, or to the identity of the head.

## Matching lower bound

For completeness let $q=m^a/Z_a=(1+\sqrt h)^{-1}\le1/2$. Tilt the largest input atom by a factor $e^z$ and normalize the input. Writing $H_t(z)=\log(1+t(e^z-1))-tz$, the one-draw KL is $H_m(z)$, and the target KL on the output indicator of the largest atom is $H_q(az)$. For a finite mean under the original input, Wald's identity for the bounded per-observation log likelihood gives transcript KL $(\mathbb E T)H_m(z)$. Data processing for the output yields $(\mathbb E T)H_m(z)\ge H_q(az)$; an infinite mean already satisfies the lower bound.

Put $s=Z_a^{1/a}$, $r=s/m-1$, $v=r/(1+r)$, $z=\log(1+2r)$ and $L=\log(1/q)$. The inequalities $\log(1+x)\le x$ and $\log(1+2r)\ge2r/(1+r)$ imply $H_m(z)\le 2(s-m)v$. Also $az=L+a\log(1+v)$, $H_q(L)\ge0$, and $H'_q(L)=(1-q)^2/(2-q)\ge1/6$. Convexity of $H_q$ and $\log(1+v)\ge v\log2$, $0\le v\le1$, imply $H_q(az)\ge a v\log2/6$. We obtain
\[
 \mathbb E T\ge\frac{\log2}{12}\frac{a}{s-m}
 =\frac{\log2}{12}\frac{a}{m[\exp(\log(1+\sqrt h)/a)-1]}.
\]
Here $\log(1+\sqrt h)/a\le1$, so $e^x-1\le(e-1)x$ and $a\ge h/2$ give the matching lower bound in (1). Finally $q_h(0)=1/2$ yields (2) from the diffuse branch of the integer theorem. The bound $2^{1/h}-1\le2\log 2/h$ shows $F_h\ge h^2/(2m\log2)$. Dividing (6) by this bound proves the asserted separation.

The result excludes $F_h+(h-a)R$ as an all-spectrum two-sided formula under simultaneous variation of $h,a,p$. It leaves the all-spectrum optimal expression and the fixed-$h$, $d\downarrow0$ question open.
