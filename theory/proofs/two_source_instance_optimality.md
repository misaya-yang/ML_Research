# Instance-optimal cost of exact two-source product sampling

**Status:** Claude draft, 2026-11-30. Re-checked line by line by the author once; constants corrected. Not yet checked by anyone else. Numerical consistency check passed (last section). It strengthens the class-wise result in [two_source_product_complexity](two_source_product_complexity.md) and the flat-family result. The batch sampler is shown to be optimal on **every** input, up to absolute constants.

## Model

The model is the same as in the main theorem. There are two independent IID oracles with unknown laws \(p,q\) on a countable alphabet, and \(Z=\sum_ip_iq_i>0\). The target is \(\pi_i=p_iq_i/Z\). A universally exact sampler terminates almost surely and returns \(\pi\) on every admissible pair. Its cost \(T=N_p+N_q\) counts every query.

**Notation.**
- \(m=\max(\|p\|_\infty,\|q\|_\infty)\).
- For an integer \(t\ge1\), draw \(t\) labels from each source. Let \(a_i,b_i\) be the counts and \(M_t=\max_i(a_i+b_i)\). Write \(\Lambda_t=\mathbb EM_t\).
- \(N_p(\mu)=\#\{i:p_i\ge\mu\}\), and likewise \(N_q(\mu)\). Both are finite for \(\mu>0\).

Fix an absolute constant \(C_0\ge 16\) and define
\[
\tau(p,q)=\min\{t\in\mathbb N:\ t^2Z\ge C_0(1+\Lambda_t)\}.
\]
This minimum exists because \(\Lambda_t\le2t\). The proof of the theorem shows \(\tau\le4C_0/Z+1\).

**Theorem.** There are absolute constants \(0<c<C\) such that for every admissible \((p,q)\):
\[
c\,\tau(p,q)\ \le\ \inf_{B\ \text{universally exact}}\mathbb E_{p,q}T_B\ \le\ \mathbb E_{p,q}T_{\rm batch}\ \le\ C\,\tau(p,q).
\]
Here \(T_{\rm batch}\) is the parameter-free equality-matching batch sampler with dyadic sizes from the main theorem.

**Corollary (explicit scale).** Up to absolute constants,
\[
\tau(p,q)\asymp\max\Big\{\frac1{\sqrt Z},\ \frac mZ,\ H_p,\ H_q\Big\},
\]
where
\[
H_p=\sup\Big\{t:\ \exists\,\mu\in(0,1],\ t^2Z\log\!\big(e+\tfrac{tZ}{\mu}\big)\le\log N_p(\mu)\Big\},
\]
and \(H_q\) is defined the same way.

The three terms have plain meanings:
- \(1/\sqrt Z\): the time until a cross-source collision appears.
- \(m/Z\): the per-source witness frequency.
- \(H\): the *hiding scale*, set by the largest batch at which a planted spike of the necessary size can still hide among the \(N_p(\mu)\) labels of mass at least \(\mu\).

On two uniform supports of size \(N\) with \(k\) shared labels, take \(\mu=1/N\). The corollary then reduces to \(t=Nd/\sqrt k\) with \(d^2\log(ed\sqrt k)\asymp\log N\), which is the flat-family result. In the single-source powering problem the instance cost is the collision scale alone. Here the hiding scale can exceed both elementary terms by an unbounded factor.

## 1 Upper bound

Let \(P_t\) be the success probability of one \(t\times t\) batch. As in the main theorem, Jensen's inequality gives
\[
P_t\ \ge\ \frac{t^2Z}{1+(t-1)^2Z+\Lambda_{t-1}}\ \ge\ \frac{t^2Z}{1+t^2Z+\Lambda_t}.
\]

**Subadditivity.** \(\Lambda_t\) is nondecreasing in \(t\), and \(\Lambda_{2t}\le2\Lambda_t\): split the \(2t\) draws on each side into two independent halves, and the maximum of a sum is at most the sum of the maxima. Hence \(\Lambda_{t'}\le2\Lambda_t\) for every \(t'\in[t,2t]\).

**The first dyadic size.** Let \(t_0\) be the first dyadic size with \(t_0\ge\tau\). Then
\[
t_0^2Z\ge\tau^2Z\ge C_0(1+\Lambda_\tau)\ge\tfrac{C_0}2(1+\Lambda_{t_0}).
\]
Substituting this into the Jensen bound gives \(P_{t_0}\ge1/(1+2/C_0)\ge 8/9\).

**Every later dyadic size.** If \(t^2Z\ge\frac{C_0}2(1+\Lambda_t)\), then \((2t)^2Z\ge2C_0(1+\Lambda_t)\ge\frac{C_0}2(1+\Lambda_{2t})\). So every later dyadic size also succeeds with probability at least \(8/9\).

**Total cost.** The sizes before \(t_0\) cost at most \(2t_0\) in total. From \(t_0\) on, each stage costs twice the previous one and is reached with at most \(1/9\) of the previous probability. So \(\mathbb ET\le2t_0+2t_0\sum_{j\ge0}(2/9)^j\le5t_0\le10\tau\).

**The bound \(\tau\le4C_0/Z+1\).** At \(t=\lceil4C_0/Z\rceil\) we have \(t^2Z\ge16C_0^2/Z\ge C_0(1+2t)\ge C_0(1+\Lambda_t)\).

## 2 Three lower bounds

**L1 (witness).** Every output label must have been observed in both streams. This is the witness lemma of the main theorem. Hence \(\Pr(T\le t)\le t^2Z\). Taking \(t=\lfloor1/(2\sqrt Z)\rfloor\) gives \(\mathbb ET\ge\frac1{4\sqrt Z}\) whenever \(Z\le1/16\); for larger \(Z\) the bound \(T\ge2\) suffices.

**L2 (marginal).** \(\mathbb EN_q\ge\|p\|_\infty/Z\) and \(\mathbb EN_p\ge\|q\|_\infty/Z\). These follow from Wald's identity and the \(\epsilon\)-contamination limit in the main theorem. Hence \(\mathbb ET\ge m/Z\).

**L3 (hidden plant).** Absolute constants \(a>0\) and \(L_0<\infty\) exist with the following property. Let \(\mu\in(0,1]\) and \(n=N_p(\mu)\) satisfy \(\log n\ge L_0\). Let \(t\ge1\) satisfy \(32tZ\le1/2\) and
\[
64\,t^2Z\,\log\!\Big(1+\frac{32tZ}{\mu}\Big)\ \le\ a\log n .\tag{H}
\]
Then every universally exact sampler has \(\mathbb E_{p,q}T\ge t/4\). The same holds with the roles of \(p\) and \(q\) exchanged.

*Proof of L3.*

*Alternatives.* Let \(G=\{j:p_j\ge\mu\}\), so \(|G|=n\). Set \(\eta=1/(32t)\) and \(\delta=Z/\eta=32tZ\le1/2\). For each \(j\in G\) define
\[
p^j=(1-\delta)p+\delta e_j,\qquad q^j=(1-\eta)q+\eta e_j .
\]
Label \(j\) has product weight at least \(\delta\eta=Z\) under \((p^j,q^j)\). All other labels together have weight at most \((1-\delta)(1-\eta)Z\le Z\). Exactness therefore forces \(P_j(\text{output}=j)\ge1/2\).

Unlike the earlier proofs, \(j\) may be a shared label and may carry target mass under the base input.

*Coupling the \(q\) tape.* Couple the first \(t\) draws of the \(q^j\) tape with the base \(q\) tape. They differ with probability at most \(t\eta=1/32\). Write \(\widetilde P_j\) for the law with tapes \((p^j,q)\).

Let \(L_j\) be the likelihood ratio of the first \(t\) draws of \(p^j\) against \(p\). The event \(\{T\le t,\ \text{output}=j\}\) is determined by the first \(t\) draws of each tape and the internal randomness, even under adaptive source selection. Therefore
\[
P_j(T\le t,\ \text{output}=j)\le\tfrac1{32}+\mathbb E_0\big[L_j\,\mathbf 1\{T\le t,\ \text{output}=j\}\big].
\]

*Averaging the output likelihood.* Truncate \(\widetilde L_j=L_j\mathbf 1\{L_j\le\sqrt n\}\). Averaging over \(j\in G\),
\[
\frac1n\sum_{j\in G}\mathbb E_0\big[L_j\mathbf 1\{T\le t,\text{out}=j\}\big]
\le\frac{\sqrt n}{n}\sum_j\Pr_0(\text{out}=j)+\frac1n\sum_j\Pr_j(L_j>\sqrt n)
\le n^{-1/2}+\varepsilon .
\]
Here \(\varepsilon=\max_j\Pr_j(L_j>\sqrt n)\). This step uses only that the output is a single label. It needs no event that is independent of \(j\).

*Bounding the truncation mass.* One draw has
\[
D_{\rm KL}(p^j\Vert p)\le2\delta\log(1+\delta/p_j)\le2\delta\log(1+\delta/\mu).
\]
If \(\delta\le p_j\), use \(\chi^2(p^j,p)=\delta^2(1-p_j)/p_j\) and \(\log(1+x)\ge x/2\) on \([0,1]\). If \(\delta>p_j\), keep only the positive term at \(j\). Condition (H) then gives \(t\,D_{\rm KL}\le a\log n\). Since \(\mathbb E_j[(-\log L_j)_+]\le1/e\), Markov's inequality on \((\log L_j)_+\) gives
\[
\varepsilon\le\frac{a\log n+1/e}{\log n/2}\le2a+\frac{2}{eL_0}.
\]

*Lower bound on the alternatives.* From \(P_j(\text{out}=j)\ge1/2\) and the two displays above,
\[
\frac1n\sum_{j\in G}P_j(T>t)\ \ge\ \frac12-\frac1{32}-n^{-1/2}-\varepsilon .
\]

*Transfer to the base.* Let \(P_{\rm mix}\) be the uniform mixture of the alternatives on the length-\(t\) prefixes. The \(q\) coupling contributes at most \(1/32\) to the total variation. On the \(p\) tape, distinct \(j\ne h\) satisfy
\[
\mathbb E_0[L_jL_h]=\Big(\sum_x p^j_xp^h_x/p_x\Big)^t=(1-\delta^2)^t\le1 .
\]
Also \(\mathbb E_0\widetilde L_j^2\le\sqrt n\) and \(\mathbb E_0\widetilde L_j\ge1-\varepsilon\). So the averaged truncated likelihood has second moment at most \(1+n^{-1/2}\). By Cauchy–Schwarz, the mixture is within total variation \(\tfrac12(\varepsilon+\sqrt{n^{-1/2}+2\varepsilon})\) of \(p^{\otimes t}\).

*Conclusion.* The event \(\{T>t\}\) is determined by the prefixes. Hence
\[
\Pr_0(T>t)\ \ge\ \frac12-\frac1{16}-n^{-1/2}-\varepsilon-\tfrac12\big(\varepsilon+\sqrt{n^{-1/2}+2\varepsilon}\big)\ \ge\ \frac14 .
\]
The last inequality holds for, e.g., \(a=1/400\) and \(L_0=400\): then \(\varepsilon\le0.007\), and the right side is at least \(0.5-0.0625-0.011-0.06>1/4\). Therefore \(\mathbb E_0T\ge t/4\). \(\square\)

## 3 Dichotomy: a large maximum forces one of the lower bounds

**Lemma D.** Let \(t\ge1\) and \(h=\lceil t^2Z/C_1\rceil\ge3\) with \(C_1=4C_0\). Suppose two conditions hold.
- **(A)** \(t\,m\le h/(8e)\).
- **(B)** For every \(\mu\le h/(4et)\), both \(\log N_p(\mu)\) and \(\log N_q(\mu)\) are at most \(\frac h4\log\frac h{et\mu}\).

Then \(\Lambda_t\le2h\).

*Proof.* We bound \(\mathbb E\max_ia_i\). The same argument applies to \(b\), and \(M_t\le\max_ia_i+\max_ib_i\).

*Union bound by levels.* For integers \(h'\ge h\), the factorial-moment union bound gives
\[
\Pr(\max_ia_i\ge h')\le\sum_i\frac{(tp_i)^{h'}}{h'!}\le\sum_i\Big(\frac{etp_i}{h'}\Big)^{h'} .
\]
Group the labels into dyadic levels \(\mu_k<p_i\le2\mu_k\), with \(\mu_k=2^{-k-1}\), \(k\ge0\). By (A), every nonempty level has \(\mu_k<p_i\le m\le h/(8et)\). So \(x_k:=h/(et\mu_k)>8\), and (B) applies at \(\mu_k\), because every label of level \(k\) is counted by \(N_p(\mu_k)\).

*One level.* Level \(k\) has at most \(N_p(\mu_k)\) labels. By (B), and because \(y\mapsto y\log(y/c)\) is increasing for \(y\ge c/e\), its contribution is at most
\[
\exp\Big(\tfrac{h'}4\ell_k-h'(\ell_k-\log2)\Big),\qquad \ell_k=\log\frac{h'}{et\mu_k}\ge\log8 .
\]
Since \(\log 2\le\ell_k/3\), this is at most \(\exp(-\tfrac5{12}h'\ell_k)=(et\mu_k/h')^{5h'/12}\).

*All levels.* The \(\mu_k\) of nonempty levels are dyadic and below \(h/(8et)\), so the largest term is below \(8^{-5h'/12}\) and consecutive terms shrink by \(2^{-5h'/12}\le\frac12\) (as \(h'\ge3\)). Hence \(\Pr(\max_ia_i\ge h')\le2\cdot2^{-5h'/4}\) for every \(h'\ge h\), and
\[
\mathbb E\max_ia_i\le(h-1)+\sum_{h'\ge3}2\cdot2^{-5h'/4}<h-1+0.26<h .
\]
With the same bound for \(b\), \(\Lambda_t<2h\). \(\square\)

**Proof of the theorem's lower bound.** Fix constants \(K\) and \(T_0\) as specified below. Let \(t=\tau-1\), the largest integer at which the defining inequality of \(\tau\) fails. Then \(t^2Z<C_0(1+\Lambda_t)\). We show \(\inf_B\mathbb ET_B\ge c\,t\), which proves the claim since \(t\ge\tau/2\) once \(\tau\ge2\).

1. **Small batches.** If \(t^2Z<T_0\), then \(t<\sqrt{T_0/Z}\le2\sqrt{T_0}\,\mathbb ET\) by L1.

2. **Lemma D applies.** Suppose \(t^2Z\ge T_0\ge12C_0\), so \(h\ge3\), and suppose (A) and (B) both hold. Lemma D and \(h\le t^2Z/C_1+1\) give
\[
C_0(1+\Lambda_t)\le C_0(1+2t^2Z/C_1+2)=3C_0+\tfrac12t^2Z\le t^2Z ,
\]
which contradicts the choice of \(t\). Hence (A) or (B) fails.

3. **(A) fails.** Then \(tm>h/(8e)\ge t^2Z/(8eC_1)\). So \(t<8eC_1m/Z\le8eC_1\,\mathbb ET\) by L2.

4. **(B) fails.** Then some \(\mu\le h/(4et)\) has, say,
\[
\log N_p(\mu)>\frac h4\log x,\qquad x=\frac h{et\mu}\ge4 .
\]
Apply L3 with \(n=N_p(\mu)\) at \(t'=\lfloor t/K\rfloor\). Its conditions hold as follows.
   - **Size of the host set.** \(\log n>\frac h4\log4\ge\frac{T_0\log 4}{4C_1}\ge L_0\) when \(T_0\ge 4C_1L_0/\log 4\).
   - **Small plant.** \(32t'Z\le32(4C_0+1)/K\le1/2\) when \(K\ge64(4C_0+1)\). This uses \(tZ<\tau Z\le4C_0+1\).
   - **Condition (H).** From \(h\ge t^2Z/C_1\) we get \(tZ/\mu\le eC_1x\). So \(32t'Z/\mu\le x\) once \(K\ge32eC_1\), and then \(\log(1+32t'Z/\mu)\le\log(1+x)\le1.2\log x\) (as \(x\ge4\)). The left side of (H) is at most \(77\,(t^2/K^2)Z\log x\). The right side exceeds \(\frac a4\cdot\frac{t^2Z}{C_1}\log x\). So (H) holds once \(K^2\ge320C_1/a\).
   - **A nonempty budget.** \(t'\ge t/(2K)\ge1\) when \(T_0\ge4K^2\).

   L3 gives \(\mathbb ET\ge t'/4\ge t/(8K)\).

Combining the four cases gives \(\inf_B\mathbb ET_B\ge c\,t\) with an absolute \(c\). \(\square\)

**Proof of the corollary.**
- **The lower side.** Since \(10\tau\ge\mathbb ET_{\rm batch}\ge\inf_B\mathbb ET_B\), it suffices that each of the four terms is \(O(\inf_B\mathbb ET_B)\). For \(1/\sqrt Z\) and \(m/Z\) this is L1 and L2. For \(H_p\): first, \(H_p<1/Z\), because at \(t\ge1/Z\) the left side \(t^2Z\log(e+tZ/\mu)\ge\frac1Z\log(1/\mu)\ge\log N_p(\mu)\) for every \(\mu\). Take \(t\le H_p\) and its \(\mu\). If \(\log N_p(\mu)<L_0\), then \(t\le\sqrt{L_0/Z}\), which L1 covers. Otherwise apply L3 at \(t''=\lfloor t/K''\rfloor\) with \(K''\ge64\): then \(32t''Z\le1/2\), and since \(\log(e+32y)\le(1+\log32)\log(e+y)\), condition (H) holds once \(K''^2\ge 64(1+\log 32)/a\).
- **The upper side.** Let \(t\ge C'\max\{1/\sqrt Z,m/Z,H_p,H_q\}\) with \(C'\) large. Then \(t^2Z\ge C'^2\ge12C_0\), so \(3\le h\le2t^2Z/C_1\). (A) holds once \(C'\ge8eC_1\). For (B), take \(\mu\le h/(4et)\) and put \(y=tZ/\mu\); then \(y\ge2eC_1\) and \(h/(et\mu)\ge y/(eC_1)\). Because \(t/K_1>H_p\) for \(K_1\le C'\), the defining inequality of \(H_p\) fails at \(t/K_1\):
\[
\log N_p(\mu)<\frac{t^2Z}{K_1^2}\log\!\Big(e+\frac y{K_1}\Big)\le\frac{t^2Z}{K_1^2}\,R\,\log\frac y{eC_1},\qquad R=\frac{2\log(eC_1)+1}{\log2},
\]
using \(\log(e+y)\le R\log(y/(eC_1))\) for \(y\ge2eC_1\). The right side of (B) is at least \(\frac{t^2Z}{4C_1}\log\frac y{eC_1}\), so (B) holds once \(K_1^2\ge4C_1R\). Lemma D and the computation in step 2 then give \(t^2Z\ge C_0(1+\Lambda_t)\), that is \(t\ge\tau\). \(\square\)

## What changed relative to the earlier proofs

The earlier lower bounds compared the base with alternatives through the event “output lies in the old shared set”. That event works only when the hiding labels carry no target mass. In L3, the averaged likelihood of the *returned* label is bounded by \(n^{-1/2}+\varepsilon\). So any \(N_p(\mu)\) labels can serve as hiding places, whatever their \(q\) masses are. Lemma D shows that the expected maximum occupancy \(\Lambda_t\), which governs the sampler's acceptance, is large only when one of the three lower bounds applies.

## Numerical consistency check

Script: [instance_scale_check.py](../../experiments/pro_screen/review/instance_scale_check.py). Output: `results/local_runs/a1-instance-scale-20261130/` (`instance_scale.json`, `run.log`, `SHA256SUMS`). The script computes \(\tau\) from a Monte Carlo \(\Lambda_t\) with \(C_0=16\), the explicit scale \(S=\max\{1/\sqrt Z,m/Z,H_p,H_q\}\), the elementary scale \(E_0=\max\{1/\sqrt Z,m/Z\}\), the class-wise bound \(s/\sqrt Z\), and the mean cost \(\mathbb ET\) of the batch sampler over 300 outputs. There are 6 families and 24 instances in all.

| Family | \(N\) | \(\mathbb ET/S\) | \(\mathbb ET/\tau\) | \(\mathbb ET/E_0\), smallest → largest \(N\) | \(\mathbb ET/(s/\sqrt Z)\), smallest → largest \(N\) |
|---|---|---|---|---|---|
| flat, 1 shared label | \(2^8\)–\(2^{14}\) | 7.09–7.39 | 0.43–0.53 | 14.07 → 17.89 | 7.13 → 7.48 |
| flat, \(\sqrt N\) shared | \(2^8\)–\(2^{14}\) | 6.16–6.88 | 0.68–0.96 | 9.99 → 11.43 | 6.54 → 6.92 |
| two-level host (\(N\) heavy + \(N^2\) light labels) | \(2^6\)–\(2^{12}\) | 7.39–8.41 | 0.42–0.47 | 10.35 → 12.39 | 7.44 → 7.15 |
| heavy shared peak (\(m/Z\) dominates) | \(2^8\)–\(2^{14}\) | 2.69–3.03 | 0.17–0.19 | 3.03 → 2.69 | 3.03 → 2.69 |
| reversed Zipf(1.1) | \(2^8\)–\(2^{14}\) | 3.71–4.57 | 0.23–0.27 | 4.57 → 4.07 | 4.57 → 4.07 |
| sparse peak (one shared label of mass \(1/N\), rest on \(N^3\) private labels) | \(2^8\)–\(2^{14}\) | 5.91–6.34 | 0.21–0.23 | 7.69 → 7.66 | 3.90 → 3.20 |

**Reading the table.**
- Over all 24 instances, \(\mathbb ET/S\in[2.69,8.41]\) and \(\mathbb ET/\tau\in[0.17,0.96]\).
- Within each family, \(\mathbb ET/S\) varies by at most 15% across a 64-fold change in \(N\).
- The elementary scale misses the hiding factor: on the flat family with one shared label, \(\mathbb ET/E_0\) rises by 27%. The predicted growth of \(d\), with \(d^2\log(ed)=\log(eN)\), is 21% over this range.
- The class-wise bound overestimates the sparse-peak family. There \(\mathbb ET/(s/\sqrt Z)\) falls by 18%, as predicted, because no heavy labels are available to hide a plant.
- \(\tau/S\) lies in 6.7–27.5. It drifts down slowly on the flat families. This is a finite-size effect of \(C_0=16\): at these \(N\) the defining batch is in the high-load regime, where \(\Lambda_t\) is close to the mean load per label and the \(\log N\) correction is subleading. The sampler's cost itself tracks \(S\).
- These checks can only reveal gross errors. Logarithmic factors move by about 20% over feasible \(N\).

## Checks still to do

- An independent line-by-line check by someone other than the author, especially L3's averaging step and the constants in Section 3.
