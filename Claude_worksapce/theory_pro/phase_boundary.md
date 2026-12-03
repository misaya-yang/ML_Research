# A discrete fractional sampler at the upper integer

Let \(h\ge2\), \(k=h-1\), \(0<\delta<1\) and \(a=h-\delta=k+\beta\), so \(\beta=1-\delta\). Put \(Z_b=\sum p_x^b\), \(\lambda_s=Z_s^{1/s}\), \(m=\max p_x\), \(R=Z_{a-1}/Z_a\), \(M=Z_k/Z_h\). Only IID draws, equality tests and independent randomness are available. No distributional parameter is an algorithm input.

## Theorem

A single universally exact sampler satisfies, if \(R<\infty\),
\[
 E_pT\le C_h\left[\lambda_h^{-1}+\delta R+
 \sum_{p_x>0}{q_a(x)\over p_x}
       \min\left\{1,\delta\log_+{1\over Mp_x}\right\}\right]. \tag{1}
\]
For every universally exact algorithm,
\[
 E_pT\ge\max\{3/(8\lambda_h),\delta R\}. \tag{2}
\]
The sampler stops almost surely even where \(R=\infty\). Every universal sampler then has infinite mean. Constants depend only on \(h\), uniformly in \(\delta,p\). Explicit conservative constants follow.

If \(E_{q_{a-1}}\log_+(1/(Mp_X))\le B\), the pointwise optimum is \(\Theta_{h,B}(\lambda_h^{-1}+\delta R)\). This includes unknown nearly uniform finite supports and infinite-support spectra with bounded weighted log spread. If each of \(N\) positive masses lies in \([1/(BN),B/N]\), then \(M\ge1/m\ge N/B\), the weighted log spread is at most \(2\log B\), \(\lambda_h^{-1}\asymp_{h,B}N^{1-1/h}\) and \(R\asymp_B N\). In particular, for each fixed \(h\) and all \(N,\delta\),
\[
 {\rm OPT}_{h-\delta}(U_N)\asymp_h N^{1-1/h}+\delta N. \tag{3}
\]
For example \(\delta=N^{-1/h}\) precludes a uniform \(\Omega(N)\) lower even with \(h=2\). At integer \(h\), the fixed-\(h\) scale is \(N^{1-1/h}\); the existing integer theorem gives the joint scale \(Nh/(N^{1/h}-1)\) for \(N\ge2\). Equation (1) is a restricted P5 answer and an explicit all-input upper bound. The general absolute-constant P5 characterization remains open here.

## One attempt

All random blocks, internal coins and attempts are independent apart from the stated dependencies.

1. At orders \(s=h,k\) take the maximum \(n_s\) of two independent times to the first \(s\)-fold collision, charging both pilot lengths. At \(s=1\) set \(n_1=1\), charging no pilot draws. Put
\[
 A_s=\binom{n_s}s,\quad L=\lceil A_h/A_k\rceil,\quad
 \rho={\delta A_h\over L A_k},\quad \eta=(1+\rho)^{-1}.
\]
2. The integer batch \(H_s\) on \(n_s\) draws returns \(x\) or fails. With counts \(c_z\), let \(C=\sum\binom{c_z}s\). A zero \(C\) fails. Otherwise select a tuple uniformly among all \(C\) monochromatic subsets of \(s\) positions, delete it, and obtain counts \(d\). Put
\[
 D_s(d)=\sum_z\binom{d_z}s+
 \max\left(1,\max_{z:d_z>0}
 [\binom{d_z+s}s-\binom{d_z}s]\right).
\]
Accept the selection with probability \(C/D_s(d)\). A distinct *residual coin* \(B_s\) draws \(n_s-s\) independent labels and succeeds with probability \(1/D_s(d)\). Write \(b_s=E[1/D_s(d)\mid n_s]\).
3. Define \(a_0=1,\ a_j=(\delta)_j/j!\), \(S_L=\sum_{j=0}^{L-1}a_j\). With probability \(\eta\) run \(H_h,B_k\), in either order. Fail unless both succeed. For their candidate \(x\), draw \(J<L\) with probabilities \(a_j/S_L\). Accept if all \(J\) new draws differ from \(x\), failing at the first match.
4. Otherwise run \(H_k,B_h\) and fail unless both succeed. Test \(L\) fresh draws, failing at the first match to the returned \(x\). If all miss, start at \(j=L\). Draw one fresh label, accept \(x\) on a match, else continue with probability \(a_{j+1}/a_j=(j+\delta)/(j+1)\), incrementing \(j\). Otherwise fail. After a failure restart from step 1.

Auxiliary coins can be made exact for rational exponents, or via uniform bits and successively tighter enclosures for computable exponents. A fresh uniform hits a fixed comparison threshold with probability zero.

## Exactness

Reinsertion of a tuple changes the count by the corresponding summand in the maximum, so \(C\le D_s(d)\). The probability of selecting and accepting one designated tuple is its monochromatic indicator divided by \(D_s\). Its residual is independent of its labels. Summing positions gives
\[
 \Pr(H_s=x\mid n_s)=A_s b_s p_x^s.
\]
This is a one-batch subprobability.

Write \(v=1-u\). Induction and the binomial series give
\[
 \sum_{j\ge0}a_jv^j=u^{-\delta},\quad
 S_L=\prod_{i=1}^{L-1}(1+\delta/i),\quad a_L=\delta S_L/L,\quad
 {\sum_{j<L}j a_j\over S_L}={\delta(L-1)\over1+\delta}.
\]
For the last identity induct on \(L\) using \(a_L=\delta S_L/L\). For the infinite sum the power series satisfies \((1-v)f'(v)=\delta f(v),f(0)=1\).

Conditional on pilots let \(W=\eta A_h b_h b_k/S_L\). At \(u=p_x>0\) the short route contributes \(Wu^h\sum_{j<L}a_jv^j\). Following the \(L\) initial misses on the long route, the probability of needing its \((j-L+1)\)st additional draw is \((a_j/a_L)v^{j-L}\). The long route consequently contributes
\[
 (1-\eta)A_k b_h b_k u^k v^L
 {u\over a_L}\sum_{j\ge L}a_jv^{j-L}
 =Wu^h\sum_{j\ge L}a_jv^j.
\]
Their sum is \(Wp_x^a\). The success probability is \(Z_aEW>0\). Each pilot stops almost surely as any atom eventually appears \(s\) times. Each continuation terminates since \(u>0\). Fresh restarts give exactness and almost-sure termination. Expected total cost equals expected attempt cost divided by success probability: the event of reaching an attempt depends only on preceding attempts, and all terms are nonnegative.

## Pilot and denominator estimates

Explicit constants:
\[
 H=2h(4\cdot 2^h+1),\quad
 K=3+2h^h+6(2h)!(2h2^h)^{2h},\quad
 b_0=(2h)^{-h},\quad V=1+H^h/b_0,\quad
 D_*=2(2h+H)^h,\quad d_h={b_0\over4e V D_*^2}.
\]
Let \(X_s=n_s\lambda_s,\ U_s=A_s Z_s\). For \(s\ge2\) the union bound on monochromatic tuples gives \(\Pr(\lambda_s\tau_s\le u)\le u^s/s!\) for a single pilot, hence \(\Pr(X_s\le u)\le u^{2s}\) for the maximum.

For an upper tail, make \(s\) independent blocks of \(b=\lceil1/\lambda_s\rceil\) draws each and count \(C\), the monochromatic tuples with one position per block. \(EC=(b\lambda_s)^s\). Two tuples sharing \(j\ge1\) positions require the same value at all \(2s-j\) positions, contributing at most \(\binom{s}{j}b^{2s-j}Z_{2s-j}\) to \(EC^2\). Disjoint tuples contribute at most \((EC)^2\). Since \(Z_{2s-j}\le\lambda_s^{2s-j}\), \(EC^2/(EC)^2\le(1+1/(b\lambda_s))^s\le2^s\). Cauchy–Schwarz gives success probability at least \(2^{-s}\) per independent group, of size \(sb\le2s/\lambda_s\). Thus \(\Pr(X_s>2st)\le2\exp[-2^{-s}\lfloor t\rfloor]\).

Hence \(\Pr(X_s<1/2)\le1/16\), \(\Pr(X_s>H)<1/16\) for \(s\ge2\), and \(X_1=1\). Since \((X_s/s)^s\le U_s\le X_s^s\), \(EU_s^t\le K\) for \(-1\le t\le2\), and \(En_s\le K/\lambda_s\). Explicitly \(E X_s^{-s}\le1+\int_1^\infty t^{-2}dt=2\), while \(EX_s^{2s}\le2e(2s)!(2s2^s)^{2s}\) by integrating the exponential tail. Use \(U_s^t\le1+U_s^{-1}+U_s^2\).

The event \(G=\{1/2\le X_h,X_k\le H\}\) has probability at least \(1/2\). On \(G\), \(b_0\le U_s\le H^h\), \(L\le1+M U_h/U_k\le VM\). A residual histogram of maximum \(M_0\) satisfies \(M_0\le s-1+[\sum_z(d_z)_{\underline{s}}]^{1/s}\); the expected sum is at most \((n_s\lambda_s)^s\). Thus, on \(G\),
\[
 E[D_s\mid n_s]\le(n_s\lambda_s)^s+(2s+n_s\lambda_s)^s\le D_*,
\]
using \(\binom{M_0+s}s\le(M_0+s)^s\) and the \(L^s\) triangle inequality. Jensen gives \(b_s\ge1/D_*\). Also \(\eta\ge1/2\) and \(L^\delta\le S_L\le eL^\delta\), by \((1+1/i)^\delta\le1+\delta/i\) below and the harmonic sum above. Hence
\[
 \bar W:=EW\ge d_hQ,\qquad Q={1\over Z_h M^\delta}. \tag{4}
\]
Further \(EW\le K^2Q\), since \(W\le A_h^{1-\delta}A_k^\delta\). Also \(E[W\log_+(M/L)]\le2K^2Q\). Use \(\log_+z\le2z^{1/2}\), \(M/L\le M A_k/A_h\), independence between the pilots, and their moments at exponents \(1/2-\delta,\delta+1/2\in[-1,2]\).

## Cost of every oracle draw

Write \(D=\sum (q_a(x)/p_x)\min(1,\delta\log_+(1/(Mp_x)))\). When \(R<\infty\), \(M\le R\) and
\[
 M^\delta Z_k\le Z_{k-\delta}=Z_{a-1}. \tag{5}
\]
For the latter apply convexity of \(U^{-\delta}\) with \(U=p_X,X\sim q_k\). For the former, weighting further by \(U^{-\delta}\) can only decrease \(EU\), since \(E[(U-U')(U^{-\delta}-{U'}^{-\delta})]\le0\) for an independent copy. So \(Z_a/Z_{a-1}\le Z_h/Z_k\).

*Setup.* The four charged pilots and both batch operations use at most \(3(n_h+n_k)\) draws pathwise. With (4), their per-output cost is at most
\[
 (6K/d_h)\lambda_h^{-1}M^\delta Z_h/Z_a
 \le(6K/d_h)(\lambda_h^{-1}+\delta R).
\]
Indeed \(Z_h/Z_a\le m^\delta\) and \((mM)^\delta\le1+\delta mM\). Use \(m\le\lambda_h,\ M\le R\).

*Short verification.* Test at most \(J\) draws after the batch. Its per-attempt mean given the pilots is at most \(\delta A_h L Z_h\). Independence and \(L\le1+A_h/A_k\) give \(E[A_hL]\le(K+K^2)M/Z_h\). Divide by \(Z_a\bar W\) and apply (4),(5) to bound this contribution by \(\delta(K+K^2)R/d_h\).

*Long initial verification.* Since \(1-\eta\le\delta\), the per-attempt mean is at most \(\delta Z_k E[A_kL]\le2\delta KM\). The per-output cost is at most \(2\delta KR/d_h\) by (4),(5).

*Long continuation.* Once reached, the expected extra draws equal its conditional success probability divided by \(p_x\), because a match stops immediately. The exact per-attempt cost is
\[
 \sum_{x:p_x>0}p_x^{a-1}E[Wg_L(p_x)],\qquad
 g_L(u)=u^\delta\sum_{j\ge L}a_j(1-u)^j .
\]
Clearly \(g_L\le1\). For \(j\ge1,\ a_j\le e\delta j^{\delta-1}\). Bounding the decreasing summand by its first term plus its integral gives
\[
 g_L(u)\le e\delta\left[u^\delta L^{\delta-1}e^{-uL}
       +\int_{uL}^\infty t^{\delta-1}e^{-t}dt\right]
 \le4\delta(1+\log_+(1/(uL))).
\]
The first term is at most 1, the integral below 1 is at most \(\log_+(1/(uL))\), and that above 1 is at most \(e^{-1}\). Since \(\log_+(1/(uL))\le\log_+(1/(uM))+\log_+(M/L)\), the upper estimates following (4) yield
\[
 E[Wg_L(u)]\le K^2Q[12\delta+4\min(1,\delta\log_+(1/(uM)))].
\]
Divide by \(Z_a\bar W\) to get \((K^2/d_h)(12\delta R+4D)\). These bounds prove (1), for instance with \(C_h=30(K+1)^2/d_h\).

## Lower bound and endpoints

A finite stopping transcript returning \(x\) after only \(r<h\) occurrences of \(x\) has zero stopping probability. Otherwise give \(x\) mass \(u\downarrow0\) and the remaining mass in fixed positive amounts to every other label in the transcript and at least one alternative. Its contribution is of positive order \(u^r\) although the exact output mass is \(O(u^a)\). Countability gives the pathwise witness. Thus \(T\ge\tau_h\); the union bound at real time \(1/(2\lambda_h)\) gives \(ET\ge(1-2^{-h}/h!)/(2\lambda_h)\ge3/(8\lambda_h)\).

For \(t>1\), multiply \(p_x=u>0\) by \(t\) and renormalize by \(d=1+(t-1)u\). The stopped likelihood ratio is \(t^j d^{-T}\) on a record with \(j\) occurrences of \(x\). The output probability ratio at \(x\) is \(t^a/[1+(t^a-1)q_a(x)]\). Conditional on returning \(x\), \(j\ge h\) and Jensen give
\[
 E[T\mid X=x]\log d\ge \delta\log t+\log[1+(t^a-1)q_a(x)].
\]
Infinite conditional means are immediate. Taking \(t\downarrow1\) gives \((\delta+a q_a(x))/u\). Sum with weights \(q_a(x)\) to prove (2); a point mass also satisfies the inequality directly. This does not differentiate a stopping time.

At integer \(a=k\), substituting \(\beta=0\) into \((1-\beta)R\) is false. At \(p=U_{1024}, k=2\), the original paper's Theorem 1 gives \(ET_{\rm CFTP}\le(691/32)\sqrt{1024}=691<1024=R\). At fixed positive fractional part, \(U_N\) costs \(\Theta_a(N)\); at \(\delta=N^{-1/h}\), (3) gives sublinear cost.

If a fixed \(p\) obeys \(Z_{h-1-\delta_0}<\infty\) for some \(\delta_0>0\) small enough, the right side of (1) has \(\limsup_{\delta\downarrow0}\le C_h\lambda_h^{-1}\). Apply dominated convergence with \(p_x^{h-1-\delta_0}\) for the weighted numerators; \(Z_a\to Z_h>0\). This covers every countable law when \(h\ge3\). At \(h=2\), the fixed law \(p_j\propto 1/[j(\log j)^2], j\ge2\), has \(Z_{1-\delta}=\infty\) for every \(\delta>0\), while exact squaring has finite mean. Left continuity of finite expected cost therefore fails on the unrestricted infinite-support domain at two. These bounds do not identify the limiting optimal mean with the exact integer optimum.

## C4 and the CALM distinction

Take \(a=k+\beta>2,\ 0<\beta<1,\ d=(a-1)/(a-2)+1,\ n=\lceil m_0^d\rceil,\ m_0>3\). Let \(p=(2/m_0,1/m_0,(1-3/m_0)/n,\ldots)\). For \(s\in\{a-1,k,a\},\ B_s=2^s+1\),
\[
 B_sm_0^{-s}\le Z_s\le(B_s+1)m_0^{-s}.
\]
The tail is at most \(m_0^{-d(s-1)}\le m_0^{-s}\), since \(s/(s-1)\) decreases. Head odds are exactly \(2^a:1\), and the target mass on both heads is at least \(B_a/(B_a+1)\). A stopped count of head sightings, each with input probability \(3/m_0\), and the witness give \(ET\ge m_0 B_a/[3(B_a+1)]\).

For identical fresh restarts with exact \(q_k\) proposal of mean \(T_k\), and fresh Mendo gate accepting with probability \(p_X^\beta\), the exact mean is \(R+T_k Z_k/Z_a\): the gate mean is \(p_X^{\beta-1}\), and each restart succeeds with probability \(Z_a/Z_k\). For Collision-map CFTP, \(3/(8\lambda_k)\le T_k\le kC_k/\lambda_k\). Thus on this family the mean is between
\[
 {3B_k\over8(B_a+1)(B_k+1)^{1/k}}m_0^{1+\beta}
\quad\hbox{and}\quad
 {B_{a-1}+1\over B_a}m_0+
 {kC_k(B_k+1)\over B_a B_k^{1/k}}m_0^{1+\beta}.
\]
An arbitrarily slow universal proposal only inherits the lower side. Original CALM's fresh all-\(k\)-equal groups give \(T_k=k/Z_k\) and total \(R+k/Z_a=\Theta_a(m_0^a)\). The early-abort variant gives \(R+[2+\sum_{j=2}^{k-1} Z_j]/Z_a\). The independent fractional acceptance is common; the integer proposals differ. At \(k=1,\ T_1=1\) and \(R+1/Z_a\le2R\) because \(Z_{a-1}\ge1\); no superlinear separation applies there.

An explicit full-label upper at fixed \(k\ge2\) uses one \(k\)-collision Wald coin per Mendo flip. With \(\mu_k=E\tau_k\) its success probability is \(\mu_kp_x/k\) by stopped counts, yielding exact cost \(kR+(k/\mu_k)^\beta T_k Z_k/Z_a\). Substitute \(\mu_k\ge3/(8\lambda_k), T_k\le k C_k/\lambda_k\), and \(Z_{a-1}\ge\lambda_k^{a-1}\). This is at most \([k+kC_k(8k/3)^\beta]R\). Combined with head sightings this proves \(\Theta_a(m_0)\) in the unrestricted class.

## Limitation of the matching argument

The weighted log-spread assumption is substantive. For \(k=2,h=3\), one atom of probability \(t\downarrow0\), spread the remaining mass over \(\lceil t^{-v}\rceil\) labels, with \(2<v<(2-\delta)/(1-\delta)\). The gray scale is \(t^v\). Then \(Z_2,Z_3\) are dominated by the head, \(M\asymp1/t\), and \(Z_{2-\delta}\) is dominated by gray labels with \(Mp_x\asymp t^{v-1}\to0\). The weighted log spread diverges. An unbounded last factor in (1) does not prove a lower bound against all samplers.

Comparator: Exact Probability Powering from Samples Alone at the Collision Scale, OpenReview 31517, Theorems 1–2, Section 7 and Appendices B.1, C.2. The fresh-gate identity also appears in experiments/a1_fractional/THEOREM.md. The discrete split, adaptive calibration, weighted spread bound and endpoint consequences in this note were derived independently for this turn.
