# The worst-law exponential rate of collision-map CFTP

For the integer collision map in Algorithm 1, let \(B_{p,k}\) be the number of maps used to draw its first exact output. The supremum is over all discrete laws on a countable label space, including laws that depend on \(k\). Let \(a_*\in(1/3,1/2)\) be the unique solution of \(3a-2-2\log a-\log3=0\), and let \(L=2a_*-1-\log a_*=(a_*+\log3)/2=0.734283751574\ldots\). Then
\[
 \lim_{k\to\infty}\left(\sup_p E B_{p,k}\right)^{1/k}
 =e^L=2.08398880412\ldots . \tag{1}
\]
The matching lower bound was proved for uniform supports in `CFTP_EXPONENTIAL_RATE.md`, §§3–5. In particular one may take \(N_k=\lceil\exp(k I(a_*))\rceil\), where \(I(a)=a-1-\log a\). We prove the all-law upper bound. Equation (1) also applies to the ratio of expected raw-draw cost to the expected first collision length, by the existing stopped-block identity. It leaves finite-\(k\) prefactors undetermined.

## Conditional law of a map

Poissonize the IID marks at total rate one. Put \(q_i=p_i^k/Z_k\), \(\lambda=Z_k^{1/k}\), \(P(z)=\sum_{l=0}^{k-1} z^l/l!\), \(r_i(t)=1/P(p_it)\), and \(V(t)=\sum_i q_i r_i(t)\). Let \(T\) be the first \(k\)-collision time in the whole Poisson stream, with survival \(G(t)=\prod_i e^{-p_it}P(p_it)\). The joint density of \(T\) and winner \(i\) is
\[
 q_i\lambda^k\,t^{k-1}G(t)r_i(t)/(k-1)!.
\]
Indeed the winner has its \(k\)-th arrival at \(t\) and the other labels have fewer than \(k\) arrivals. Conditional on \(T=t\), the winner has law \(\nu_i=q_i r_i/V\). Given also the winner, the other label counts are independent Poisson variables truncated to \(\{0,\ldots,k-1\}\). Each label \(i\) therefore maps to the winner with probability \(r_i\), independently for the nonwinners, and otherwise stays at \(i\). The winner itself stays at the winner under either choice. All statements extend to countable laws by independence of finite coordinate restrictions; the density sums are nonnegative with \(0<V\le1\).

For a set \(A\) of positive-mass labels with \(z=q(A)\in(0,1)\), put \(B=A^c\), \(V_A=\sum_{i\in A}q_i r_i\) and \(W_A=\sum_{i\in A}q_i^2r_i(1-r_i)\), and define \(V_B,W_B\) likewise. Set \(X=q(F^{-1}A)\). A winner in \(A\) adds Bernoulli-selected mass from \(B\). A winner in \(B\) removes Bernoulli-selected mass from \(A\). The conditional mean of \(X\) at every \(t\) is \(z\), and its conditional variance is
\[
  V_A V_B+(V_A W_B+V_B W_A)/V. \tag{2}
\]
Divide by \(z(1-z)\). As \(V\) is a weighted mean of \(V_A/z\) and \(V_B/(1-z)\), the result is at least \(\min\{W_A/z,W_B/(1-z)\}\). It is also exactly the mean conditional merger probability of two distinct labels drawn independently from \(q(\cdot\mid A),q(\cdot\mid B)\). Indeed for distinct \(i,j\) conditional merger has probability
\[
 r_i r_j\{1+[q_i(1-r_i)+q_j(1-r_j)]/V\}.
\]
These identities hold for every \(t\). Let \(d(p,A)={\rm Var}(X)/[z(1-z)]\) and \(d_k=\inf_{p,A}d(p,A)\), omitting inputs with no proper positive-mass split. The infimum is positive for each \(k\) by the unconditional pair bound in the next section (take the rate ratio at most one).

## From stationary mass to the entire CFTP image

In backward composition the mass of each output class evolves by an independent fresh map's preimage. For a class of mass \(z\), equation (2) implies \(E[X(1-X)]\le(1-d_k)z(1-z)\); trivial classes satisfy it as well. Sum over the countable classes and iterate. If \(g\) is a composition of \(s\) maps,
\[
 E\left[1-\sum_y q(g^{-1}y)^2\right]\le (1-d_k)^s.
\]
To convert this mass estimate to global coalescence, let \(I_k\) be the forward image of all labels after \(k\) earlier independent maps. A label in \(I_k\) either won in one of the last \(k-1\) maps, or appeared in all \(k\) blocks. For the latter event the probability is at most \((p_i E J_k)^k\le k^k q_i\), by the stopped count and \(EJ_k\le k/\lambda\). For winners the survival comparison \(G(t)\le e^{-\lambda t}P(\lambda t)\), proved in `CFTP_EXPONENTIAL_RATE.md`, §2, gives
\[
 \Pr(i\text{ wins})\le q_i\sum_{l=0}^{k-1}\binom{k+l-1}l
  =q_i\binom{2k-1}{k-1}\le 4^k q_i.
\]
Thus \(\Pr(i\in I_k)\le D_k q_i\) with \(D_k=k^k+(k-1)4^k\). All images after one map have positive mass. For fixed \(g\), let \(y\) maximize \(q(g^{-1}y)\). Such an atom exists for every discrete output distribution. A union bound yields
\[
 \Pr(|g(I_k)|>1\mid g)\le D_k[1-\max_y q(g^{-1}y)]
 \le D_k[1-\sum_y q(g^{-1}y)^2].
\]
The fixed-time reversal of IID maps and absorption of backward constancy give \(\Pr(B_{p,k}>k+s)\le\min(1,D_k(1-d_k)^s)\). Summing from \(s=\lceil\log(D_k)/d_k\rceil\) gives \(E B_{p,k}\le(k+2+\log D_k)/d_k\). The numerator is subexponential in \(k\).

## Concentration of the two rate classes

We show \(\limsup_k[-\log d_k]/k\le L\). If this fails, there are \(\epsilon>0\) and a sequence \(k\to\infty,p,A\) with \(d(p,A)\le e^{-(L+\epsilon)k}\). Exchange the names of the two parts so that \(q(B)\ge1/2\). In what follows probabilities of pairs use independent sampling from the two conditional laws on \(A,B\).

For a fixed pair of positive masses \(u,v\), let \(S\) be the earliest \(k\)-th arrival off the pair, with \(S=\infty\) allowed. Integrating the two within-pair arrival densities gives its mean merger probability
\[
 E[e^{-(u+v)S}+\theta\,\psi_k((u+v)S)],\quad
 \theta=(u^k+v^k)/(u+v)^k,\quad\psi_k(t)=\Pr(\mathrm{Pois}(t)\ge k).
\]
This is equation (2) of the companion proof. The scalar integrand is minimized at \(z=[(k-1)!/\theta]^{1/(k-1)}\) and there it is at least \(e^{-z}\). If \(\min(u,v)/\max(u,v)<.99\), then \(\theta\ge(1.99)^{-k}\). Stirling's formula yields a merger probability at least \(\exp[-k(1.99/e+o(1))]\), uniformly over these pairs. Here \(1.99/e<L\). Since \(d(p,A)\) is the averaged merger, the conditional product mass of such pairs is \(O(e^{-\gamma k})\) for some fixed \(\gamma>0\).

Choose one \(i_0\in A\) for which at least half of the conditional \(B\)-mass has rates in \([.99p_{i_0},p_{i_0}/.99]\); otherwise the product estimate fails. Partition this interval into \(O(k)\) multiplicative bins of width at most \(e^{1/k}\), choosing one \(B'\) of conditional mass \(\Omega(1/k)\). Take its lower rate endpoint \(y>0\). Its absolute \(q\)-mass is \(\Omega(1/k)\). Conditioning the product estimate on \(B'\) costs only \(O(k)\); hence at least half the conditional \(A\)-mass lies in \([.99 y,e^{1/k}y/.99]\). Bin this interval as before and choose an \(A'\) of conditional mass \(\Omega(1/k)\), with lower rate endpoint \(xy\). For all sufficiently large \(k\), \(.98\le x\le1.02\). Write
\[
 q_0=y^k/Z_k,\qquad c=-\log(q_0)/k\ge0,\qquad a=y\,\mathrm{median}(T)/k.
\]
Since at least one label in \(B'\) has rate at least \(y\), \(q_0\le1\). Binned rates in \(B'\) have \(q_i\in[q_0,e q_0]\), so \(|B'|\ge \Omega(e^{ck}/k)\). The corresponding range on \(A'\) is \([x^kq_0,e x^kq_0]\). Each bin's rate distortion \(e^{1/k}\) only costs \(e^{o(k)}\) factors throughout the compact normalized-time estimates below. In particular the argument does not require a bound on how many different rate scales exist globally.

## Three bounds on the same split

Pass to a subsequence where \(x\to x_0\in[.98,1.02]\), \(a\to a_0\in[0,\infty]\), and \(c\to c_0\in[0,\infty]\). In exponent bounds below, write \(x,a,c\) for the subsequential limits and \(D=\limsup[-\log d(p,A)]/k\), taking a further subsequence realizing the limsup if necessary. For \(t\) in compact subsets of \((0,1)\), \(\psi_k(kt)\ge (ek)^{-1}e^{-kI(t)}\) uniformly, by the single Poisson mass at \(k\). For \(t\ge1\) use \(\psi_k(k)\ge1/(ek)\).

First \(.35<a<.40\) may be assumed. If \(a\le.35\), on the probability-one-half event \(T\le\mathrm{median}(T)\) a binned pair's conditional merger is at least \(r_i r_j\ge e^{-(p_i+p_j)T}\). Its averaged contribution has exponent at most \((1+x).35\le.707<L\). If \(a\ge.40\), then \(S\ge T\) on every realization, so with probability at least one half the within-pair term may be bounded below using normalized time \(.40-o(1)\). Its exponent is at most \(\log2+I(.792)<L\), since \(.40(1+.98)=.792\) and \(I\) decreases below one. The argument also covers \(a=0,\infty\). For \(.35<a<.40\) the same within-winner estimate, now at the actual median, gives
\[
 D\le F(x,a):=(1+x)a-1-\log(a\max(1,x)). \tag{3}
\]
Here \((1+x)a<1\). The probability that a random pair falls in \(A'\times B'\) is \(\Omega(k^{-2})\) in each averaged pair calculation.

Second, put \(s=1/(2+x)\). For each binned pair, exclude the two marked labels. If \(c>0\), at least \(\exp(ck-o(k))\) labels of \(B'\) remain when \(c\) is finite. Each independent clock collides by time \(ks/y\) with probability at least \((ek)^{-1}e^{-kI(s)}\). The elementary inequality \(1-(1-z)^n\ge(1-e^{-1})\min(1,nz)\) thus gives
\[
 D\le\begin{cases}
 \max\{(1+x)/(2+x),\log(2+x)-c\},&0<c<\infty,\\
 (1+x)/(2+x),&c=\infty.
 \end{cases} \tag{4}
\]
Use the term \(e^{-(p_i+p_j)S}\) on this early collision event, and \((1+x)s+I(s)=\log(2+x)\). When \(c=\infty\), first bound the logarithmic multiplicity below by any fixed constant greater than \(I(s)\). When \(c=0\), the general pair lower bound at rate ratio one already gives \(D\le2/e<\log(2+x)\), which is (4) at \(c=0\). The term \((1+x)/(2+x)<.67<L\) rules out \(c=\infty\) and gives \(D\le\log(2+x)-c\) on a purported countersequence.

Third, restrict to \(T\le\mathrm{median}(T)\). When \(Ty<1\), the binned pairs give \(r_i r_j\ge e^{-3}\) for all large \(k\). When \(Ty\ge1\), every binned label has \(1-r_i\ge p_iT/(1+p_iT)\ge .48\), using \(P(t)\ge1+t\). Also \(r_i\ge e^{-p_i T}\). In (2) the normalized variance is at least the smaller of \(W_A/z,W_B/(1-z)\). Keeping the mass of the corresponding bin in each gives at every such \(t\)
\[
  \frac{{\rm Var}(X\mid T=t)}{z(1-z)}\ge e^{-k[c+w(x,a)+o(1)]},\qquad
  w(x,a)=\max\{a,xa-\log x\}.
\]
For \(Ty<1\) the same conclusion follows using the two bin probabilities in the constant bound. The median event has probability at least one half. Thus \(D\le c+w(x,a)\). Combining with (3) and (4) gives
\[
 D\le \min\{F(x,a),G(x,a)\},\qquad G(x,a)=[\log(2+x)+w(x,a)]/2. \tag{5}
\]
The same \(c\) appears in both bounds because it is defined from the single \(B'\) bin with nonnegligible absolute mass.

## Scalar maximization

On the stated rectangle \(F_a=1+x-1/a<0\), while \(G_a>0\). For each \(x\), their crossing lies between \(.35\) and \(.40\). At \(x\le1\), \(F(x,.35)\ge1.98(.35)-1-\log(.35)>.742\) and \(G(x,.35)\le[\log3+.35-\log(.98)]/2<.735\). At \(x\ge1\), \(F(x,.35)\ge2.02(.35)-1-\log(.35\cdot1.02)>.737\) (it decreases in \(x\)), and \(G(x,.35)\le[\log3.02+.35]/2<.728\). At \(.40\), \(F(x,.40)\le F(1,.40)<.717\), and \(G\ge[\log2.98+.40]/2>.745\). These elementary comparisons are also checked in the CPU receipt.

The maximum of (5) at fixed \(x\) is its common value at the crossing. The derivative of that value has the sign of \(F_xG_a-F_aG_x\). For \(1\le x\le1.02\), \(w=a\), since \(a<1/x\), and twice this derivative numerator times \((2+x)\) is
\[
 (2+x)a+1/a-(2/x+2+x)<0.
\]
Indeed the positive part is at most \(3.02(.40)+1/.35<4.07\), and the subtracted quantity exceeds \(2/1.02+3>4.96\). For \(.98\le x\le1\), \(w=xa-\log x\), and twice the derivative numerator is
\[
 xa-(1+x-1/a)\,[1/(2+x)+a-1/x]>0.
\]
The first term is at least \(.98(.35)=.343\); the two factors have absolute values less than \(.88,.338\) on this rectangle. Thus the largest crossing value occurs at \(x=1\). There (3) and (5) are equal exactly at \(a=a_*\), with common value \(L\). This contradicts \(D\ge L+\epsilon\), and proves the desired upper bound. Together with the uniform-support construction it establishes (1).
