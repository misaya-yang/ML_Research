# First-order oracle costs at rare overlap with persistent modal masses

Two independent oracles sample unknown laws \(p,q\) on a common countable alphabet. Write \(Z=\sum_i p_iq_i>0\), \(a=\|p\|_\infty\), and \(b=\|q\|_\infty\). The required output law is \(\pi_i=p_iq_i/Z\). Let \(N_p,N_q\) count all draws used for a single output, including preliminary draws and rejected batches.

**Theorem.** One universally exact sampler with finite expected cost on every admissible input satisfies

\[
Z\mathbb E N_p=b+o(1),\qquad Z\mathbb E N_q=a+o(1)
\]

along every sequence with \(Z\to0\) and \(\min(a,b)\ge c>0\). The errors are uniform for each fixed \(c\). The sampler receives neither the modal masses, their labels, the support, \(Z\), nor \(c\). The theorem concerns an adaptive sampler derived after the frozen \(3\times2\) experiment. Its guarantees follow from the argument below.

## The sampler

In round \(k=1,2,\ldots\), draw fresh, independent pilots of \(\ell_k=\lceil\sqrt{k}\rceil\) samples from each oracle. Let \(\widehat a,\widehat b\) be their respective largest empirical frequencies. Set

\[
\widehat x=\frac{\widehat b}{\widehat a+\widehat b},\qquad n=\min\{k+1,\max\{1,\lfloor (k+2)\widehat x+1/2\rfloor\}\},\qquad m=k+2-n.
\]

Draw a fresh rectangular batch of \(n\) samples from \(p\) and \(m\) from \(q\). Let \(C\) count all equal cross-source position pairs. When \(C>0\), choose one such pair uniformly, remove its two samples, and compute the residual collision count \(C'\) and largest combined label count \(M'\). Accept the selected label with probability \(C/D\), with \(D=1+C'+M'\). A zero collision count or a failed acceptance coin advances to the next round. Each pilot is used only to set the batch sizes. Fresh randomness is independent across rounds.

Restoring a pair of label \(i\) to residual counts \(u,v\) adds \(1+u_i+v_i\) collisions, so \(C\le D\). For each designated pair of positions its two labels are independent of the residual samples. Thus the unconditional probability of outputting \(i\) at fixed \(n,m\) is \(nm p_iq_i\,\mathbb E[1/D\mid n,m]\). Here and below residual counts have the law of \(n-1,m-1\) independent fresh samples. The conditional output law given acceptance is \(\pi\) for every choice of sizes, including mixtures determined by an independent pilot. The unconditional acceptance probability of round \(k\), denoted by \(s_k\), is

\[
s_k=Z\,\mathbb E[nm/D]. \tag{1}
\]

The implementation rounds the full width \(k+2\) using integer arithmetic and samples the acceptance coin with an integer ticket. [Adaptive sampler](../../experiments/pro_screen/rare_efficiency/adaptive.py) · [Rectangular batch identity](two_source_asymmetric_allocation.md)

## Acceptance in the rounds that determine the cost

Put \(x_*=b/(a+b)\), \(y_*=a/(a+b)\), and \(d_*=ab/(a+b)\). For a sample of size \(l\) with law \(p\), the empirical vector obeys

\[
\mathbb E\|\widehat p-p\|_\infty^2\le \mathbb E\|\widehat p-p\|_2^2
=\frac{1-\|p\|_2^2}{l}\le\frac1l.
\]

This also bounds the squared error of its largest frequency. The normalized ratio satisfies \((a+b)|\widehat x-x_*|\le|\widehat b-b|+|(\widehat a+\widehat b)-(a+b)|\), since \(0\le\widehat x\le1\). Before clipping, full-width rounding moves \(n-1\) from \(k\widehat x\) by at most \(|2\widehat x-1|+1/2\le3/2\). Projection onto \([0,k]\) can only reduce this distance. Hence \(x=(n-1)/k\) converges to \(x_*\) in mean square, uniformly for \(a,b\ge c\). Write \(y=(m-1)/k=1-x\).

Conditional on the sizes, the residual combined count vector has mean \(k(xp+yq)\). The expected squared \(\ell_2\) norm of its centered count vector is at most \(k\), by independence and summing the coordinate variances. Consequently

\[
\mathbb E\left[\left|M'/k-\max_i(xp_i+yq_i)\right|\mid n,m\right]\le k^{-1/2}.
\]

Every label has \(\min(p_i,q_i)\le\sqrt Z\). It follows that

\[
\max(xa,yb)\le\max_i(xp_i+yq_i)\le\max(xa,yb)+\sqrt Z.
\]

Also \(\mathbb E[C'/k\mid n,m]=kxyZ\le kZ/4\). As \(k\to\infty\), \(Z\to0\), and \(kZ\to0\), these estimates give \(\mathbb E|D/k-d_*|\to0\) uniformly for \(a,b\ge c\).

To invert the denominator, at least one residual side contains \(k/2\) draws or more. Its count of a modal label is binomial with mean at least \(ck/2\) and is bounded by \(M'\). A Chernoff bound gives \(\Pr(D<ck/4\mid n,m)\le\exp(-ck/16)\) for every allocation. On this event \(k/D\le k\). On its complement inversion is Lipschitz for \(D/k\ge c/4\) and \(d_*\ge c/2\). Thus \(\mathbb E|k/D-1/d_*|\to0\) in the same regime, and \(\sup_{k,p,q:\,a,b\ge c}\mathbb E[k/D]<\infty\).

Since \(n/k=x+1/k\), \(m/k=y+1/k\) are bounded, (1) gives the local acceptance rate

\[
\frac{s_k}{k Z}=\frac{x_*y_*}{d_*}+o(1)=\frac1{a+b}+o(1). \tag{2}
\]

The error tends to zero for every sequence in the stated regime. For an allocation fraction \(x\), the limiting expression under negligible cross-collisions is \(x(1-x)/\max(xa,(1-x)b)=\min(x/b,(1-x)/a)\). The two terms coincide at \(x_*\), which maximizes the expression.

## Summing the stopped experiment

The reciprocal bound implies \(s_k\le C_c kZ\) for all \(k\). For large enough \(k\) depending only on \(c\), the pilot estimates give \(n,m\ge c k/4\) with probability at least \(1/2\), since \(x_*,y_*\ge c/2\). For each such allocation, \(M'\le k\) pathwise, and Jensen's inequality gives

\[
\mathbb E[nm/D\mid n,m]\ge\frac{nm}{1+k+(n-1)(m-1)Z}.
\]

It follows that \(s_k\ge h_c\min(kZ,1)\) for a constant \(h_c>0\) and all sufficiently large \(k\). In particular, for any fixed admissible input one can take \(c=\min(a,b)>0\). The acceptance probability is eventually bounded below, so the sampler terminates almost surely with finite expected costs. This proves universal exactness together with (1).

Write \(R_k=\prod_{j<k}(1-s_j)\) for the probability of reaching round \(k\). Then \(\sum_{k\ge1}R_k s_k=1\). Let \(K_-=\lceil Z^{-1/4}\rceil\) and \(K_+=\lfloor Z^{-3/4}\rfloor\). Before \(K_-\), both the total success probability and \(Z\sum R_k k\) are \(O_c(ZK_-^2)=o(1)\). For small \(Z\) the lower acceptance bound on \([K_+/2,K_+)\) gives

\[
R_{K_+}\le \exp(-h'_c ZK_+^2)=o(1).
\]

Every later acceptance probability is at least \(h=h_c K_+Z\). Summing a geometric tail gives

\[
Z\sum_{k\ge K_+}R_k k\le ZR_{K_+}\left(K_+/h+1/h^2\right)=o(1).
\]

On \([K_-,K_+)\), (2) holds uniformly because \(K_-\to\infty\) and \(K_+Z\to0\). The success probability accumulated there is \(1-o(1)\). Substituting (2) in this sum proves

\[
Z\sum_{k\ge1}R_k k=a+b+o(1). \tag{3}
\]

Reaching a round is independent of its pilot. Its expected \(p\)-side cost when reached is \(\ell_k+\mathbb E n\). Throughout the central interval, \(\ell_k/k=o(1)\), \(\mathbb E n/k=x_*+o(1)\) and \(\mathbb E m/k=y_*+o(1)\). The costs on each side are \(O(k)\) in all rounds, so the preceding early and late bounds apply to them as well. Multiplying (3) by the respective central fractions gives the asserted limits \(b\) and \(a\).

The stopping round \(K\) also has an explicit scale. For each fixed \(u\ge0\), \(\Pr(K>u\sqrt{(a+b)/Z})\to e^{-u^2/2}\). Indeed, through this index (2) makes the sum of the acceptance probabilities converge to \(u^2/2\), after the negligible initial segment. Their maximum is \(O_c(\sqrt Z)\), so the logarithm of the survival product converges to \(-u^2/2\).

## Optimality, pilot costs, and the boundary of the result

Every universally exact sampler needs \(Z\mathbb E N_p\ge b\) and \(Z\mathbb E N_q\ge a\). For example, if \(p_i>0\), outputting \(i\) requires a witnessed \(p\)-draw of that label. The expected number of such draws is \(p_i\mathbb E N_p\), at least \(p_iq_i/Z\). For \(p_i=0\), perturb \(p\) to \((1-\varepsilon)p+\varepsilon e_i\). Its probability of outputting \(i\) is \(\varepsilon q_i/[(1-\varepsilon)Z+\varepsilon q_i]\), whereas the base assigns zero. In a coupling the chance that any queried \(p\) position changes before the base stops is at most \(\varepsilon\mathbb E N_p\). Letting \(\varepsilon\downarrow0\) proves the same lower bound for this label, and taking the supremum gives the result. Exchanging sources yields the other inequality. [Witness and marginal frequency](two_source_product_complexity.md)

The pilot lengths can differ. For any fixed deterministic schedules \(\ell_{p,k},\ell_{q,k}\to\infty\) with \((\ell_{p,k}+\ell_{q,k})/k\to0\), the same proof gives both leading constants. More generally, if the two lengths diverge and \(\ell_{p,k}/k\to\theta_p\), \(\ell_{q,k}/k\to\theta_q\) with finite nonnegative limits, (2) and (3) still hold. The scaled expected costs of the main batches are \(b+o(1)\) and \(a+o(1)\). The separate pilots add \(\theta_p(a+b)+o(1)\) and \(\theta_q(a+b)+o(1)\), respectively. These terms quantify the cost of discarding a positive fraction of samples as pilots.

For independent pilots of size \(\lceil k^\alpha\rceil\), \(0<\alpha<1\), the same estimates give an upper bound on the finite-overlap excess. The absolute error in (2) is bounded by \(C_c(k^{-\alpha/2}+k^{-1/2}+\sqrt Z+kZ)\), by the empirical frequency bound, the residual count estimate, and the exponentially small lower tail of \(D\). For each fixed \(c,\alpha\), the lower acceptance bound gives \(R_k\le C\exp(-h Zk^2)\) up to \(k=1/Z\), followed by a geometric tail starting at \(O(\exp(-h'/Z))\). Thus \(Z\sum_k R_k k^d=O_{c,\alpha}(Z^{(1-d)/2})\) for each fixed \(0\le d\le2\). Summing the error in (2) against \(Z R_k k\), and using \(\mathbb E|n/k-x_*|=O_c(k^{-\alpha/2})\) and the per-round pilot cost, gives

\[
\max\{Z\mathbb E N_p-b,\ Z\mathbb E N_q-a\}
=O_{c,\alpha}\!\left(Z^{\alpha/4}+Z^{(1-\alpha)/2}\right).
\]

This bounds each excess by \(O_c(Z^{1/8})\) for the implemented square-root pilots. Within this bound the exponents balance at \(\alpha=2/3\), giving \(O_c(Z^{1/6})\) for that alternative independent-pilot schedule.

With sublinear pilots, coordinatewise efficiency gives the optimal weighted leading cost \((w_p b+w_q a)/Z\) for nonnegative query prices \(w_p,w_q\) with positive sum. Even if prices vary along the sequence, the relative error is \(o(1)\), since \(a,b\ge c\).

For \(q=\delta_c\) and \(p\) uniform on \(N\) labels including \(c\), the peak \(a=Z=1/N\) vanishes. In that regime a sampler spending \(O(N)\) queries on \(p\) needs \(\Omega(\log N/\log\log N)\) queries on \(q\). A point-mass \(q\) also admits a different rare-overlap limit in which \(p_c=Z\to0\) and a different \(p\)-atom retains positive mass. The theorem applies in this latter case and both marginal lower bounds grow on the order of \(1/Z\). [Uniform-source budget frontier](two_source_asymmetric_allocation.md)

Candidate selection and removal in each rectangular batch follow the ensemble rejection sampling principle of Deligiannidis, Doucet and Rubenthaler, Algorithm 4. For equal-label pairs, restoring the same label in both slots yields the occupancy envelope \(1+C'+M'\). The result proved here gives the first-order cost of each sample oracle for the adaptive allocation in the rare-overlap limit. [Ensemble rejection sampling](https://arxiv.org/abs/2001.09188)
