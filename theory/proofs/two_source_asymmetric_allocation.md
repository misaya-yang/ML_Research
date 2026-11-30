# Separate oracle costs when one source is a point mass

Two independent sample oracles have unknown categorical laws \(p,q\) on a common countable alphabet. A sampler must terminate almost surely and return label \(i\) with probability \(p_iq_i/Z\) for every input with \(Z=\sum_jp_jq_j>0\). Write \(N_p,N_q\) for the numbers of queries, including pilot draws and rejected batches. The next oracle can be chosen adaptively. Internal computation and random bits are free.

Fix any set \(S\) of size \(N\) and any \(c\in S\). Evaluate the sampler at \(p=\operatorname{Unif}(S)\), \(q=\delta_c\). The algorithm receives neither this structural promise nor \(N,S,c\). Here \(Z=1/N\), and the exact output is always \(c\). All logarithms below are natural. Set \(L_x=\log(ex)\) and \(h(x)=\max\{1,L_x/\log(e+L_x)\}\) for \(x\ge1\).

## The two oracle budgets

**Theorem.** For an absolute constant \(c_0>0\), the expected costs of every universally exact sampler at each such input satisfy

\[
A=\frac{\mathbb E N_p}{N}\ge1,\qquad B=\mathbb E N_q\ge1,\qquad
A B\log(eB)\ge c_0 L_N.
\]

Conversely, for every integer \(b\ge1\), there is a universally exact sampler with finite expected cost on every admissible input and with

\[
\mathbb E N_p=O\!\left(N\max\left\{1,\frac{L_N}{b\log(eb)}\right\}\right),\qquad
\mathbb E N_q=O(b)
\]

at every uniform-source, point-mass input above. The constants are absolute and independent of \(b,N,S,c\). The integer \(b\) specifies a batch allocation and may be fixed without knowing either source. A single sampler with data-dependent batch sizes also achieves \(\mathbb E N_p=O(N)\), \(\mathbb E N_q=O(h(N))\) without a supplied budget.

Thus for fixed \(A_0\), the constraint \(\mathbb E N_p\le A_0N\) requires \(\mathbb E N_q=\Omega_{A_0}(h(N))\), where \(h(N)\asymp\log N/\log\log N\) as \(N\to\infty\). Keeping \(\mathbb E N_q\) bounded requires \(\mathbb E N_p=\Omega(N\log(eN))\), attained in order by \(b=1\). The optimal total cost has order \(N\). Its elementary lower bound \(N+1\) sharpens to \(N+\Omega(h(N))\) because either \(A\ge2\) or the first endpoint applies with \(A_0=2\).

**Extension to a concentrated source.** Keep \(p=\operatorname{Unif}(S)\) and let \(q_c\ge\gamma>0\) for some \(c\in S\). For each fixed \(\gamma\), the same two-budget curve holds up to constants depending on \(\gamma\), including both endpoints, even when the target has positive mass at many labels. The unknown value \(\gamma\) is absent from the sampler. More generally, the product inequality \(AB\log(eB)\ge c_0 L_N\) holds with an absolute constant for every \(q\) with \(q(S)>0\).

## A rectangular batch

Draw \(t\) fresh labels from \(p\) and \(s\) from \(q\), with \(t,s\ge1\). Let \(C=\sum_i a_i b_i\) count equal cross-source position pairs. Reject if \(C=0\). Otherwise select one of the \(C\) pairs uniformly, remove its two draws, and calculate the residual quantities

\[
C'=\sum_i a'_i b'_i,\qquad M'=\max_i(a'_i+b'_i),\qquad D=1+C'+M'.
\]

Take an empty maximum as zero. Accept the selected label with probability \(C/D\). Restoring a pair of label \(i\) adds \(1+a'_i+b'_i\) collisions, so \(C\le D\). For each designated pair of positions, the residual draws are independent of its two labels. That pair contributes \(p_iq_i\,\mathbb E[1/D]\) to the unconditional probability of outputting label \(i\). Summing over all \(ts\) pairs gives single-batch acceptance \(P(t,s)=tsZ\,\mathbb E[1/D]>0\), with conditional label distribution \(\pi\). This also holds given any independent pilot that selects \(t,s\). [Equal-size construction and provenance](two_source_product_complexity.md)

On the specified input let \(M_p\) be the largest count in the \(t-1\) residual uniform draws. Then \(M'\le M_p+s-1\), and \(\mathbb EC'=(t-1)(s-1)/N\). Jensen's inequality yields

\[
P(t,s)\ \ge\ \frac{ts/N}{1+(t-1)(s-1)/N+(s-1)+\mathbb E M_p}.
\tag{1}
\]

For every integer \(k\ge1\), the factorial-moment union bound on the uniform counts gives

\[
\Pr(M_p\ge k)\le N\left(\frac{et}{Nk}\right)^k.
\tag{2}
\]

In particular, suppose \(t/N\asymp u\), with \(u,s\ge1\) and \(us\log(es)\ge c_1 L_N\). The comparison constants here are absolute. Choose \(k_0=\lceil K us\rceil\) with a sufficiently large absolute \(K\). Then \(k_0/(et/N)\ge es\) and \(k_0\log(k_0/(et/N))\ge2L_N\). The bound in (2) decreases by at least a factor two at each integer after \(k_0\). Summing the tail gives \(\mathbb E M_p=O(us)\), and (1) gives an absolute positive lower bound for acceptance.

## Choosing the batch sizes from samples

At the start of each round, draw from \(p\) until seeing its first repeated label. Let \(T\) include the repeated draw. Set

\[
d_b(x)=\max\left\{1,\frac{L_x}{b\log(eb)}\right\},\qquad
t=T^2\lceil d_b(T^2)\rceil,\qquad s=b.
\]

Run one rectangular batch with fresh draws. Upon rejection, restart the whole round with a fresh pilot. For arbitrary countable \(p\), pick any atom of positive mass. The time to its second occurrence dominates \(T\) and has an exponential tail. Thus each round has finite expected cost. Its acceptance probability is positive for every \(Z>0\), and the accepted label has law \(\pi\). By independence of successive rounds the expected cost from each oracle equals its expected cost per round divided by the acceptance probability. In particular, both expected costs are finite.

For uniform \(p\), the probability of a collision in the first \(j\) draws is at most \(j(j-1)/(2N)\), and

\[
\Pr(T>j)=\prod_{i=0}^{j-1}(1-i/N)\le \exp[-j(j-1)/(2N)]
\quad (1\le j\le N+1).
\]

It follows that \(\mathbb ET^2=O(N)\) and \(T^2\in[\alpha N,\beta N]\) with absolute positive probability for suitable absolute \(0<\alpha<1<\beta\). Also \(T\le N+1\) deterministically. On the displayed event, \(t/N\asymp u=d_b(N)\) and \(ub\log(eb)\ge L_N\), so (1) and (2) give constant acceptance. The deterministic bound \(L_{T^2}\le C L_N\) gives \(\mathbb E[T+t]=O(Nd_b(N))\). The \(q\) cost per round is exactly \(b\). Dividing by the round's acceptance probability proves the claimed costs.

For the endpoint without a supplied budget choose instead \(t=T^2\), \(s=\lceil h(T^2)\rceil\). On the same pilot event, \(t/N\asymp1\) and \(s\asymp h(N)\). Since \(h(N)\log(eh(N))\asymp L_N\), equations (1) and (2) again give constant acceptance. The per-round costs satisfy \(\mathbb E[T+t]=O(N)\) and \(s\le C h(N)\), using \(T\le N+1\) for the latter estimate. The same restart construction is universally exact and has finite expected cost at every input.

Batch sizes can be chosen using integer arithmetic. Let \(\ell(x)\) be the binary bit length of the positive integer \(x\). The fixed-budget multiplier can be taken as \(\max\{1,\lceil\ell(T^2)/(b\ell(b))\rceil\}\). For the endpoint use the least positive \(s\) with \(s\ell(s)\ge\ell(T^2)\). These choices differ from the displayed sizes by at most absolute constant factors, and the same estimates apply. Within a batch, the edge choice and the rational acceptance coin both use uniform integer draws.

For arbitrary \(q\) with \(\rho=q(S)>0\), the peak bound \(M'\le M_p+s-1\) still holds pathwise. The residual mean is \((t-1)(s-1)\rho/N\) and the numerator of (1) becomes \(ts\rho/N\). Hence the same good pilot event guarantees acceptance at least a constant times \(\rho\). If \(q_c\ge\gamma\) for a label in \(S\), both upper cost bounds increase by at most a constant times \(1/\gamma\).

## Why both marginal lower bounds cannot hold at once

Universal exactness requires every output label to have occurred in each oracle. A finite transcript missing the output on one side stays possible after that side excludes the label and both laws receive positive mass at a different common label. The alternative assigns zero target probability to the proposed output. Each \(p\)-draw hits \(c\) with probability \(1/N\) conditional on the decision to take it. Summing over draw indices gives \(\mathbb EN_p/N\ge\Pr(\text{output }c)=q_c/q(S)\). This is one for a point mass and at least \(\gamma\) in the stated extension. Each oracle must be queried at least once.

Prove the product inequality for general \(q(S)>0\) and finite expected costs. Put \(n=\lceil32 A N\rceil\), \(v=\lceil32 B\rceil\), and \(k=64v\). We may assume \(N\) is sufficiently large and \(k\le N/2\). For bounded \(N\), the elementary bounds \(A\ge1/N\) and \(B\ge1\) suffice after decreasing the absolute constant. For \(k>N/2\) and large \(N\), one already has \(B=\Omega(N)\), so \(AB\log(eB)=\Omega(L_N)\) by \(A\ge1/N\).

Let \(H\) contain the \(\lceil3N/4\rceil\) labels of \(S\) with greatest \(q\) masses, breaking ties arbitrarily. The base output belongs to \(H\) with probability \(q(H)/q(S)\ge3/4\). Choose \(J\) uniformly among the \(M=\lfloor N/4\rfloor\) labels of \(S\setminus H\). Write \(e_j\) for a point mass and define

\[
\delta=k/N,\qquad \eta=1/k,\qquad
p^j=(1-\delta)p+\delta e_j,\qquad q^j=(1-\eta)q+\eta e_j.
\]

At each alternative, \(j\) has product weight at least \(\delta\eta=1/N\). The entire set \(H\) has product weight \((1-\delta)(1-\eta)q(H)/N\le1/N\). Thus the probability of outputting a label in \(H\) under each alternative is at most \(1/2\).

To compare the first \(n\) draws from \(p\), let \(L_j=d(p^j)^{\otimes n}/dp^{\otimes n}\). The only positive contribution to the one-draw relative entropy is at \(j\), which gives

\[
nD_{\rm KL}(p^j\Vert p)
\le n\frac{1+k}{N}\log(1+k)
\le C A B\log(eB).
\tag{3}
\]

Under the base law, distinct \(j,h\) satisfy \(\mathbb E_0[L_jL_h]=(1-\delta^2)^n\le1\), as follows by multiplying the one-draw likelihood ratios \(1-\delta+N\delta\,\mathbf1_{\{X=j\}}\). Truncate each likelihood to \(\widetilde L_j=L_j\mathbf1_{\{L_j\le\sqrt M\}}\). The discarded mass is at most

\[
\varepsilon=\frac{2(nD_{\rm KL}(p^j\Vert p)+1/e)}{\log M},
\]

because \(\mathbb E_j[(-\log L_j)_+]\le1/e\). The average truncated likelihood has mean at least \(1-\varepsilon\). Its second moment is at most \(1+M^{-1/2}\), using \(\mathbb E_0\widetilde L_j^2\le\sqrt M\) on the diagonal and the preceding cross-moment bound elsewhere. By Cauchy–Schwarz, the total variation distance of the full \(p\)-mixture from the base on this tape is at most

\[
\tfrac12\left(\varepsilon+\sqrt{M^{-1/2}+2\varepsilon}\right).
\]

If \(AB\log(eB)\le a L_N\) for sufficiently small absolute \(a\), this distance is at most \(1/8\) for all sufficiently large \(N\). The first \(v\) draws of \(q^j\) can be coupled to a base \(q\) tape with error at most \(v\eta=1/64\) uniformly in \(j\). Applying this coupling conditionally on \(J\) bounds the distance between the joint mixture of both tapes and their joint base law by \(9/64\).

Consider the event that the algorithm stops and outputs a label in \(H\) using at most \(n\) queries to \(p\) and \(v\) to \(q\). The two finite tapes and its internal randomness determine this event even under adaptive source selection. Its base probability is at least \(3/4-1/32-1/32=11/16\) by Markov's inequality. Its alternative probability is at most \(1/2\) by exactness. Their difference is at least \(3/16>9/64\), a contradiction. This proves \(AB\log(eB)\ge c_0L_N\).
