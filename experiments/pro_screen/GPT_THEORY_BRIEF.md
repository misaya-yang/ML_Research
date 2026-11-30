# Theory brief: exact sampling from monomials of sample-only sources

用户的话：本文件交给 GPT 做理论。请附上第 6 节列出的文件。

## 0 Ground rules

- Prove or disprove each claim. Mark every lemma as **proven**, **sketched** or **conjectured**. Do not write "by a standard argument" without a citation or a proof.
- Wherever a constant is claimed to be absolute, give it explicitly, or give an explicit expression in $k$.
- If a claim below is false, give a counterexample. Do not quietly change the problem or the model.
- Negative results and impossibility statements are welcome as *parts* of the answer. They do not replace the positive theorems asked for in Section 4.

## 1 Model

- **Sources.** There are sources \(j=1,\dots,k\) with unknown laws \(p_j\) on a countable label set. Each source has its own IID sampling oracle.
- **Target.** Fix integer multiplicities \(\alpha_j\ge1\). The target is
\[
\pi(\ell)=\frac{\prod_jp_j(\ell)^{\alpha_j}}{Z_\alpha},\qquad Z_\alpha=\sum_\ell\prod_jp_j(\ell)^{\alpha_j}>0 .
\]
- **Algorithms.** An algorithm queries oracles adaptively and uses internal randomness. It must terminate almost surely.
- **Universal exactness.** The output law must equal \(\pi\) for **every** admissible tuple \((p_1,\dots,p_k)\). The algorithm knows neither the probabilities nor the supports.
- **Cost.** \(T\) is the total number of oracle draws, including discarded ones.

**Special cases.**
- \(k=1,\ \alpha=(k)\): powering \(p^k\), the problem of the ICLR'27 submission below. With one oracle, this is the same as \(k\) sources with identical laws.
- \(k=2,\ \alpha=(1,1)\): two-source product sampling, called "A1".

## 2 The sampler (exact; verified)

**One batch.**
1. Draw \(n_j\) fresh samples from source \(j\). Let \(c_j(\ell)\) be the counts.
2. A *tuple* is, for each \(j\), an \(\alpha_j\)-subset of batch \(j\), with all chosen samples carrying the same label. The number of tuples is \(C=\sum_\ell\prod_j\binom{c_j(\ell)}{\alpha_j}\).
3. If \(C=0\), reject. Otherwise pick a uniform tuple and delete its samples. Let \(c'\) be the residual counts and \(C'\) the residual tuple count. Set
\[
D=C'+\max_{\ell}g_\alpha(c'(\ell)),\qquad g_\alpha(c)=\prod_j\binom{c_j+\alpha_j}{\alpha_j}-\prod_j\binom{c_j}{\alpha_j}.
\]
   The max runs over all labels; unseen labels have \(g=1\).
4. Accept the tuple's label with probability \(C/D\).

**Batch sizes.** Use sizes \(n\in\{1,2,4,\dots\}\) times \(\alpha_j\). Use fresh samples at every stage.

**Why it is exact.**
- Restoring the deleted samples gives back exactly \(C=C'+g_\alpha(c'(\ell^*))\le D\), so the acceptance probability is at most 1.
- A fixed set of positions is selected and accepted with probability \(\mathbf 1\{\text{equal labels}\}/D\).
- \(D\) depends only on the residual samples, which are independent of the labels at the chosen positions.
- Hence one batch outputs \(\ell\) with probability \(\prod_j\binom{n_j}{\alpha_j}\cdot\prod_jp_j(\ell)^{\alpha_j}\cdot\mathbb E[1/D]\).

This is an instance of Ensemble Rejection Sampling (Deligiannidis–Doucet–Rubenthaler, arXiv 2001.09188). It was verified by exact rational enumeration: 60 cases with \(p^2,p^3,pqr,p^2q\), and the total variation distance was exactly 0.

**Acceptance bound.** By Jensen's inequality, the success probability is at least
\[
\frac{\prod_j\binom{n_j}{\alpha_j}Z_\alpha}{\mathbb EC'+\mathbb E\max_\ell g_\alpha(c'(\ell))} .
\]

## 3 What is known

1. **Two-source class-wise theorem** (`two_source_product_complexity.md`). Let \(m=\max\|p_j\|_\infty\) and \(Z=\sum p_\ell q_\ell\). The minimax cost over the class with these parameters is \(\Theta(s/\sqrt Z)\), where \(s\) is the smallest \(u\ge\max(1,m/\sqrt Z)\) with \(u^2\log(eu\sqrt Z/m)\ge\log(e/m)\). The upper bound and the hidden-common-label lower bound have been checked once internally.
2. **Flat supports.** Two uniform supports of size \(N\) sharing \(k\) labels give \(\Theta(Nd/\sqrt k)\) with \(d^2\log(ed\sqrt k)\asymp\log N\).
3. **Two-source instance-optimality, draft** (`two_source_instance_optimality.md`). Let \(\tau=\min\{t:t^2Z\ge C_0(1+\mathbb EM_t)\}\), where \(M_t\) is the maximal total occupancy of a \(t\times t\) batch. The draft claims \(c\tau\le\inf_B\mathbb ET_B\le\mathbb ET_{\rm batch}\le10\tau\) on every input, and \(\tau\asymp\max\{1/\sqrt Z,m/Z,H_p,H_q\}\) with an explicit hiding scale \(H\). The draft has been self-checked once and not yet checked by anyone else. Numerics on 24 instances agree: \(\mathbb ET/\text{scale}\in[2.7,8.4]\), stable in \(N\).
4. **ICLR'27 submission** "Exact Probability Powering from Samples Alone at the Collision Scale" (OpenReview KegWkHURAG), single source \(p^k\).
   - Their Theorem 1: Collision-map CFTP has \(\mathbb EN\le C_k\mu_k\), where \(\mu_k=\mathbb EJ_k\) is the first \(k\)-fold collision time. \(C_2=691/64\), and \(C_k\) grows at least exponentially: on a fair coin \(\mathbb EN/\mu_k=2^{k-1}\).
   - Their Theorem 2: every universal exact sampler has returned a label already seen \(k\) times, so \(N\ge J_k\) almost surely.
   - They state: "The optimal dependence on the power is open." They also note that a gambler's-ruin walk that knows the two labels uses \(k^2\) samples on a fair coin.

## 4 Tasks, in priority order

### T1 Verify the two-source instance-optimality draft

Check it line by line, especially three points:
1. Lemma L3's averaging step. It uses only \(\sum_j\Pr_0(\text{out}=j)\le1\), so planted labels may be shared and carry target mass. Check adaptivity and the measurability of \(\{T\le t,\text{out}=j\}\) with respect to the length-\(t\) prefixes.
2. Lemma D, including the dyadic-level union bound and its constants.
3. Both sides of the corollary.

Return the errors with fixes, or state that it is verified. Improve the constants if that is easy.

### T2 Powering: the dependence on \(k\)

**(a) Sequential Cramér–Rao lower bound.** Prove that every universally exact sampler satisfies \(\mathbb E_pT\ge\mathrm{CR}_k(p)\), where
\[
\mathrm{CR}_k(p)=\max_\ell\frac{\nabla q_\ell^\top(\mathrm{diag}(p)-pp^\top)\nabla q_\ell}{q_\ell(1-q_\ell)}=\max_\ell k^2\frac{q_\ell}{1-q_\ell}\Big[\frac{1-2q_\ell}{p_\ell}+\sum_x\frac{q_x^2}{p_x}\Big],\qquad q=p^k/S_k .
\]
- The idea: \(\mathbf 1\{\text{out}=\ell\}\) is unbiased for \(q_\ell(p)\) on a neighbourhood, by universality. Then apply Wolfowitz's sequential Cramér–Rao inequality on a one-parameter submodel.
- Handle the regularity conditions and countable supports, for example through finite-dimensional perturbation submodels. Allow internal randomization.
- On a fair coin this gives \(k^2\).

**(b) Upper bound for the batch sampler at \(\alpha=(k)\).** Let
\[
\tau_k(p)=\min\{n:\tbinom nkS_k\ge K\,\mathbb E\max_\ell g_k(c_\ell(n))\},\qquad g_k(c)=\tbinom{c+k}k-\tbinom ck .
\]
- First show \(\mathbb ET_{\rm batch}\le C\tau_k\) with dyadic sizes. This is the analog of Section 1 of the two-source draft.
- Then bound \(\tau_k\) by \(\mathrm{poly}(k)\cdot\max\{\mu_k,\mathrm{CR}_k\}\), or identify the missing term. A useful identity is \(g_k(c)=\sum_{i\ge1}\binom ki\binom c{k-i}\).

**(c) The right complexity on diffuse supports.** Our numerics, \(\mathbb ET/\max(\mu_k,\mathrm{CR}_k)\), are:
- about 2 on a fair coin for all \(k\le16\);
- 2.5–2.75 on "1/2 on one label, the rest uniform on \(10^4\)";
- on uniform \(N=100\), growth from 7.6 at \(k=2\) to 39 at \(k=16\);
- on uniform \(N=10^6\), 9.5–14.3 for \(k\le6\).

Decide whether a third lower-bound term exists, for instance a hiding-type bound that boosts one of \(N\) labels and so moves \(q\) by a factor \((1+\varepsilon)^k\). Alternatively, decide whether the batch sampler is suboptimal there.

**Target theorem.** An explicit \(\Phi_k(p)\) with \(c\,\Phi_k\le\inf_B\mathbb ET_B\le\mathbb ET_{\rm batch}\le C(k)\,\Phi_k\), where \(C(k)\) is polynomial, ideally absolute. Even "polynomial instead of exponential" for the batch sampler, together with the CR lower bound, answers part of the ICLR'27 open question.

### T3 General monomials \(\alpha\)

- **(a) Witness lemma.** A universally exact sampler must have observed its output at least \(\alpha_j\) times in source \(j\). This generalizes both ICLR'27 Theorem 2 and the A1 witness lemma.
- **(b) Upper bound** through \(\tau_\alpha\), using the envelope \(g_\alpha\).
- **(c) Lower bounds:** repetition and witness, a multi-source CR bound, and hiding with planted spikes in heterogeneous sources.
- **(d) Goal:** an instance-optimal characterization, up to constants that depend only on \(|\alpha|=\sum_j\alpha_j\), or are absolute.

### T4 (optional) Algorithms

On large diffuse supports with \(k\le4\), CFTP beats the batch sampler by 2–4×. Two questions:
- Is there a single-output sampler that is within a constant of the better of the two? Note that racing two exact samplers and returning the first output is **not** exact in general.
- Alternatively, is there a lower bound for leave-out batch methods?

## 5 Deliverables

Three markdown files:
- `T1_review.md`
- `powering_k_dependence.md`
- `monomial_instance_optimality.md`

Each file should state its theorems first, then give proofs with numbered lemmas. Every lemma needs a status line, every constant must be explicit, and the file should end with a list of open gaps.

## 6 Files to attach

- `theory/proofs/two_source_product_complexity.md`
- `theory/proofs/two_source_instance_optimality.md`
- `experiments/pro_screen/a1/flat_intersection_proof.md`
- `experiments/pro_screen/explore/REPORT.md`, which holds the numerics
- the ICLR'27 PDF (OpenReview KegWkHURAG): Section 3 has their lower bound, and Appendix B.1 has the fair-coin constants
