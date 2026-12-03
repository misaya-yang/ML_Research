# Sharing samples across exact integer-power outputs

**Verdict.** For an ordered vector of \(M\) independent exact outputs and unrestricted stopping time, the optimal expected cost is \(\Theta(MF_k(p))\) with universal constants on every input. For a fixed hard draw budget, the putative match to the disjoint-subset union bound fails by an exponential factor in \(M\). At the smallest nontrivial budget \(n=kM\), the *exact* maximal delivery probability is \(Z_k(p)^M\). Both results allow any adaptive universal sampler to share its entire input stream.

**Provenance and domain.** The disjoint-position shared batch and its hard-budget bound are in Claude_worksapce/A_STAR_Long/NextCard/REPORT.md, §3, polish commit f168e28d809570b23a8004ced4ca2581b073d2fe, blob 3b6c5c17156f92ecf8df3969fc073c9ae824283c. The multiple-copy witness is already noted there. The expected-cost tensorization, the sharp minimal-budget formula, the exponential counterexample, and its budget-slack extension were derived in this audit. All require \(k\ge2\) integral, \(M\ge1\), an unknown law \(p\) on an at-least-two-label countable universe, and \(q_i=p_i^k/Z_k(p)\). Algorithms may use independent auxiliary randomness. Every draw is paid. For the budget results, a run can abstain, and exactness means that
\[
 \Pr_p(\mathrm{deliver}\ y)=h(p)\prod_{j=1}^M q_{y_j}(p),             \tag{1}
\]
where \(h(p)\) is the probability of delivering the whole tuple. This also covers \(h(p)=0\). Exact marginals would be a weaker requirement.

## 1. Expected total draws for \(M\) independent outputs — proved

Write \(\mathcal C_{k,M}(p)\) for the infimum of expected total draws among universally exact, almost-surely terminating algorithms delivering law \(q(p)^{\otimes M}\). Let \(F_k\) be the explicit one-output scale in C1_C6_INTEGER_PROOF.md. Then
\[
 \frac{M}{12}F_k(p)\ \le\ \mathcal C_{k,M}(p)
 \ \le\ 265\,M F_k(p).                                               \tag{2}
\]
At any point mass the exact value is \(kM\).

For a nondegenerate input let \(i\) attain mass \(m\), and let \(a=q_i\). Tilt \(i\)'s mass by \(e^z\) and renormalize. As in §3 of the companion proof, the stopped transcript has KL \(\mathbb E_pT H_m(z)\), \(H_t(z)=\log(1+t(e^z-1))-tz\), when \(\mathbb E_pT<\infty\). Its product output has KL
\[
 \sum_{y_1,\ldots,y_M}\left(\prod_j q_{y_j}\right)
 \sum_{\ell=1}^M\log\frac{q_{y_\ell}}{\tilde q_{y_\ell}}
   =M H_a(kz).
\]
The log ratios are bounded for fixed \(z\), so finite \(M\) and countable support cause no exchange-of-limits issue. Output data processing therefore gives \(\mathbb E_pT\ge M H_a(kz)/H_m(z)\). On \(a\le1/2\) choose \(z=\log(1+2(s/m-1))\), \(s=Z_k^{1/k}\); companion (8)–(9) prove a ratio at least \(k/[12(s-m)]\). On \(1/2<a<1\), use \(z=-2\log(a/(1-a))/k\); companion (10) gives a ratio at least \(F_k(p)/4\). This proves the claimed lower bound. The point mass case follows from the witness below for the single possible output vector. \(M\) fresh independent runs of the universal single-output sampler prove the upper bound and cost exactly \(kM\) on a point mass.

In particular arbitrary joint processing cannot gain an unbounded factor over running the pointwise best one-output sampler \(M\) times in this expected-draw model: (2) and the one-output upper bound give an upper bound \(3180\) on their ratio. Equation (2) leaves room for constant-factor improvements and does not characterize throughput at a fixed deadline.

## 2. Multiple-copy witness — proved

Let \(t_i(y)\) count how often \(i\) occurs in the output word \(y\). On any positive-probability stopped history returning \(y\), the input count of every \(i\) is at least \(kt_i(y)\). This applies also to an algorithm with abstention obeying (1). Indeed paths and output words are countable. A violation with positive probability gives a fixed finite input path, fixed word \(y\), and an internal seed event of positive measure. Let \(h\) be a law on labels other than a violating \(i\) that assigns positive mass to every other label on this path, using any distinct label if there is none. Take \(p_\epsilon(i)=\epsilon\) and \(p_\epsilon(j)=(1-\epsilon)h_j\) elsewhere. If \(v_i\) is the input count, the path and seed event contribute \(c\epsilon^{v_i}(1-\epsilon)^{t-v_i}\) to output probability, \(c>0\). Yet \(q_i(p_\epsilon)=O(\epsilon^k)\), since \(Z_k(p_\epsilon)\ge(1-\epsilon)^k\sum_{j\ne i}h_j^k>0\) uniformly near zero. The unconditional probability of \(y\) is at most \(q_i^{t_i(y)}=O(\epsilon^{kt_i(y)})\). This is incompatible with \(v_i<kt_i(y)\). At \(\delta_i\), this directly proves the \(kM\) expected lower bound above.

## 3. The minimal hard budget — proved

If \(n<kM\), positive delivery is impossible on every input. If \(n=kM\),
\[
 \sup_{\rm universal}\Pr_p(\mathrm{deliver})=Z_k(p)^M
 \quad\text{simultaneously on all }p.                                \tag{3}
\]
The witness implies any delivery at this budget occurs at time \(kM\), with exactly \(kt_i(y)\) copies of each occurred output label and no other input. Thus
\[
 \Pr_p(\mathrm{deliver}\ y)=c_y\prod_i p_i^{kt_i(y)}
\]
for a coefficient \(c_y\) independent of \(p\). It is a *finite* sum over orderings of that multiset of the probabilities with which the seed delivers \(y\) on that history. For any two candidate words take a law with positive mass on their finite union of labels. Comparing (1) with these two identities forces their coefficients to be equal, even if the common delivery probability happens to be zero. Thus \(c_y=c\) for all words on the countable universe. On \(\delta_i\) the word \((i,\ldots,i)\) has delivery probability \(c\), hence \(0\le c\le1\). Summing the nonnegative monomials over ordered words gives \(h(p)=c Z_k(p)^M\). The sampler that takes \(M\) independent blocks of \(k\) draws and accepts only if every block is constant attains \(c=1\); given acceptance, its ordered vector is independent with law \(q^{\otimes M}\). This proves (3) without finite-alphabet regularity assumptions.

The actual shared leave-out construction also attains (3) at \(n=kM\). For any full counts, the number of valid ordered, disjoint monochromatic \(k\)-subsets is at most \(D=(kM)!/(k!)^M\), the number of *all* ordered, disjoint \(k\)-subsets. Equality is possible with a single input label, so this is its exact envelope at the empty residual. Given an ordered output word \(y\) with multiplicities \(t_i\), its only possible counts are \(c_i=kt_i\). Its favorable ordered position allocations number \(\prod_i(kt_i)!/(k!)^M\), divided by \(D\) after proposal and acceptance. Multiplying by the probability \((kM)!\prod_i p_i^{kt_i}/\prod_i(kt_i)!\) of those counts leaves precisely \(\prod_i p_i^{kt_i}\), proving \(c=1\).

## 4. Hard-budget counterexample and stability — proved

The earlier bound is \(h(p)\le U(n,k,M,p)=\min\{1,(n)_{\underline{kM}} Z_k(p)^M/(k!)^M\}\): jointly successful histories contain at least one ordered disjoint collection, each collection has match probability \(Z_k^M\) and there are \((n)_{\underline{kM}}/(k!)^M\) of them. It is a valid union bound.

For \(p=U_2,\ k=2,\ n=2M\), this is \(\min(1,(2M)!/4^M)=1\) for every \(M\ge2\), since at \(M=2\) it exceeds one and its untruncated expression subsequently increases. The exact optimum (3) is \(2^{-M}\). Thus the earlier bound can overstate *every* universal sampler's delivery rate by a factor \(2^M\), even when both the true support and the exponent are fixed. An input actually uniform on two labels is an allowed testing point of the full-domain problem. An algorithm promised uniformity would be a different comparison class.

The separation persists with sublinear slack. For \(p=U_2\), \(n=kM+\ell\) and \(\ell\ge0\), delivering a specified constant output word has probability \(2^{-M}h(p)\). It requires at least \(kM\) copies of its label by the witness. Of \(n\) fair input draws at most \(\ell\) may have the other label, so
\[
 h(p)\le 2^{M-n}\sum_{j=0}^{\ell}\binom nj.                          \tag{4}
\]
This remains valid for algorithms stopping before \(n\), by padding an independent stream to \(n\). At fixed \(k\), if \(\ell=o(M)\) the sum is \(\exp(o(M))\). Indeed for large \(M\), \(\ell<n/2\); if \(\ell\ge1\) then \(\sum_{j\le\ell}\binom nj\le(\ell+1)(en/\ell)^\ell\) from \(\ell!\ge(\ell/e)^\ell\), and \((\ell/M)\log(M/\ell)\to0\). Thus \(h(p)\le2^{-(k-1)M+o(M)}\), whereas using the first \(kM\) samples in fixed blocks always achieves \(2^{-(k-1)M}\). At \(k=2\) the union bound remains 1. This gives the exact exponential rate in that budget window. It leaves the optimum at other deadline ratios and the exact constant in (2) open.

**Finite cross-check.** integer_verify.py checks the actual shared algorithm by an independent enumeration of output multiplicities and full multiset weights at \(n=kM\), including four input laws, powers \(2,3,4\), and \(M\) through 8, and reports the rational fair-binary gaps through \(M=32\). All 72 grid checks pass in integer_receipt.json. The optimality proof is (3), independent of the enumeration.
