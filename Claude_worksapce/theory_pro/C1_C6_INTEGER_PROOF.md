# Integer probability powering on an unknown countable alphabet

**Verdict.** The main draft's C1 constants survive. The proof below gives the stronger constants
\[
 \boxed{\quad \frac{1}{12}F_k(p)\ \le\ {\rm OPT}_k(p)
 \ \le\ \mathbb E_p T_{\rm batch}\ <\ 265F_k(p).\quad}                 \tag{1}
\]
This statement covers every probability law on a countable label universe with at least two possible labels and every integer \(k\ge2\). All constants are absolute, and one sampler depending only on \(k\) achieves the upper bound. For a point mass the exact optimum is \(k\). Internal randomness is free, and every oracle draw, including failed batches, costs one. The optimum ranges over algorithms that are exact and terminate almost surely on the entire input domain. Computation of integer weights is outside this cost model.

Define \(Z_t=\sum_i p_i^t\), \(s=Z_k^{1/k}\), \(m=\max_i p_i\), \(q_i=p_i^k/Z_k\), and \(a=\max_i q_i=(m/s)^k\). Write
\[
 F_k(p)=
 \begin{cases}
 k/(s-m),&a\le 1/2,\\
 m^{-1}\max\{k,k^2/(1+b)\},\quad b=\log(a/(1-a)),&1/2<a<1,\\
 k,&a=1 .
 \end{cases}
\]
A maximum atom exists since some atom has positive mass and at most finitely many atoms exceed half that mass. On a uniform distribution \(U_N\), \(N\ge2\),
\[
 F_k(U_N)=\frac{kN}{N^{1/k}-1}.
\]
C6's integer formula \(kN^{1-1/k}\) is uniformly valid up to constants when \(k\le\log N\). For \(k\ge\log N\) the expression is of order \(Nk^2/\log N\). At fixed \(N=2\) the two expressions have respectively linear and quadratic growth in \(k\).

**Provenance.** The batch rule, leave-out identity, stopped KL comparison, concentration split and original constants \((\log 2)/12,720\) come from the project's November 30 draft, main Git commit a18fd4ed05e7ff67bc3a38cbc6a8bee6b6c48b80, file experiments/pro_screen/theory_review_20261130/exact_powering_complete_theorem.md, blob 27f761c1eef1179ed60c25ba87d40195e71e2c05. The argument using a \(3k\)-th occupancy moment, the strengthened constants in (1), the collision-overhead deduction below, and the proofs in the companion note on multiple outputs were worked out in this audit. No literature priority is inferred from their derivation. The audit lines at the end use the pinned main file. The companion paper's publicly verifiable author discussion is [here](https://acceptodds.com/papers/iclr2027-31517). The project attributes its integer witness lower bound and CFTP fixed-\(k\) instance guarantee to that paper.

## 1. The sampler and its exact law — proved

For \(n=k,2k,4k,\ldots\), draw a fresh independent batch of \(n\) labels and let \(c_i\) be the counts. Set \(W(c)=\sum_i\binom{c_i}k\), with a binomial coefficient equal to zero if its top is smaller than \(k\). Reject the batch if \(W(c)=0\). Otherwise choose a uniform monochromatic \(k\)-subset of positions. If the subset has label \(i\), write \(r=c-k e_i\) and
\[
 D(r)=\max_j W(r+k e_j)
 =W(r)+\max_j\bigg\{\binom{r_j+k}k-\binom{r_j}k\bigg\}.
\]
Accept \(i\) with probability \(W(c)/D(r)\). The maximum can be found by evaluating the finitely many positive counts and the value for an unobserved label. Including a virtual zero count also gives the same maximum for finite fully observed universes, since the increment at each nonnegative count is at least one. Computation requires no unknown parameter.

Fix a set of \(k\) positions. When all carry \(i\), the product of its selection and acceptance probabilities is \(1/D(r)\), and the other positions form an independent residual \(R\) of \(u=n-k\) draws. The events of choosing the different subsets are disjoint. Hence
\[
 \Pr(\text{batch returns }i)=\binom nk p_i^k\,\mathbb E[D(R)^{-1}].   \tag{2}
\]
Each successful batch therefore has law \(q\). Its reaching event depends only on earlier, independent batches. Termination proved below makes the unconditional output exact.

Let \(M=\max_jR_j\), \(g(v)=\binom{v+k}k-\binom vk\), and
\[
 \rho_n=\frac{\mathbb E g(M)}{\binom nk s^k}.
\]
Pascal's identity gives \(g(v)=\sum_{t=0}^{k-1}\binom{v+t}{k-1}\), so \(g\) is nondecreasing. Counting residual matching subsets gives \(\mathbb E W(R)=\binom uk s^k\le\binom nk s^k\). By Jensen applied to (2), success is at least \(1/(1+\rho_n)\). If every batch of size at least \(n_0\) has failure probability at most \(f<1/2\) and \(n_0\) is a scheduled batch size, independence gives
\[
 \mathbb ET<n_0+n_0\sum_{j\ge0}(2f)^j
 =n_0\bigg(1+\frac1{1-2f}\bigg).                                  \tag{3}
\]
The first term bounds all earlier batches even if each failed. When \(f=\rho/(1+\rho)\), the multiplier is \(2/(1-\rho)\). A uniform tail bound \(f<1\) also yields almost-sure termination.

## 2. Upper bounds — proved

**2.1. All-input bound.** For any integer \(h\ge k-1\) and \(X_h=\sum_i (R_i)_{\underline h}\), counting ordered positions yields \(\mathbb E X_h=(u)_{\underline h}Z_h\), including \(u<h\) by the zero convention. Nonnegative sums justify countable alphabets. The largest cell satisfies \(M\le h-1+X_h^{1/h}\), because its falling factorial dominates \((M-h+1)^h\) whenever \(M\ge h\). Using the \(L^{k-1}\) triangle inequality with \(h=k\), then Jensen for the power \((k-1)/k\), gives \(\|M+k\|_{k-1}\le 2k+us\). The telescoping formula for \(g\) and \(\binom nk\ge u^k/k!\) give, for \(u>0\),
\[
 \rho_n\le\frac{k^2}{us}\left(1+\frac{2k}{us}\right)^{k-1}.
\]
For \(us\ge4k^2\), this is at most \(\tfrac14 e^{(1-1/k)/2}\). Convexity on \([0,1]\) and \(\sqrt e<5/3\) yield
\[
 \rho_n \le \frac{5}{12}-\frac{1}{6k}.
\]
For the numerical inequality, the exponential series gives \(e\le 5/2+(1/6)/(1-1/4)=49/18<25/9\). The first dyadic actual batch satisfying the condition has size \(n_0<2(k+4k^2/s)\). With \(x=1/k\), (3) and \(s\le1\) prove
\[
 \mathbb ET < \frac{48(4+x)}{7+2x}\frac{k^2}{s}
 \le \frac{192}{7}\frac{k^2}{s}.                                   \tag{4}
\]
This proves termination and finite expectation for every input, independently of the remaining estimates. If \(0<b\le8\), then \(k^2/s\le k^2/m\le 9F_k(p)\), so (4) gives a constant \(1728/7<247\) on this branch.

**2.2. No target atom exceeds one half.** Put \(R_0=k/(s-m)\), \(x=m/s\), \(v=x^{2/3}\). Use \(h=3k\) and the \(L^k\) triangle inequality in the preceding factorial moment argument. Since \(Z_{3k}\le m^{2k}s^k\), Jensen gives \(\|M+k\|_k\le4k+u m^{2/3}s^{1/3}\). Bounding \(g(M)\le\binom{M+k}k\le(M+k)^k/k!\) shows
\[
 \rho_n^{1/k}\le \frac{4k}{us}+v.
\]
When \(u\ge12R_0\) the first term is at most \((1-x)/3\). The concavity tangent at one gives \(x^{2/3}\le1-\tfrac23(1-x)\), hence \((1-x)/3\le(1-v)/2\). Convexity of the \(k\)-th power now yields
\[
 \rho_n\le(1+v^k)/2=(1+a^{2/3})/2
 \le (1+2^{-2/3})/2 <163/200.
\]
The last inequality follows from \((63/100)^3>1/4\). Also \(s\le\|p\|_2\le\sqrt m\), since \(\sum p_i^2\le m\) and \(\sum p_i^k\le(\sum p_i^2)^{k/2}\) by \(\max p_i\le\sqrt{\sum p_i^2}\). Thus \(s-m\le\sqrt m-m\le1/4\). The first scheduled batch with \(u\ge12R_0\) has \(n_0<2(k+12R_0)\le(49/2)R_0\). From (3),
\[
 \mathbb ET<\frac{9800}{37}R_0<265 R_0.                             \tag{5}
\]

**2.3. Strong target majority.** Take \(b\ge8\), fix a true maximum atom \(i\), and now work with the original, full batch counts \(C_j\). Put \(\nu=nm,\ Y=C_i,\ B=\sum_{j\ne i}\binom{C_j}k\). Because \(\sum_{j\ne i}p_j^k=m^ke^{-b}\),
\(\mathbb EB\le\nu^k e^{-b}/k!\). Suppose \(\nu\ge32\max(k,k^2/b)\). Chebyshev gives \(\Pr(Y<\nu-4\sqrt{\nu})\le1/16\). Set \(\epsilon=4/\sqrt{\nu}+2k/\nu\). Since \(\nu\ge64\) and \(k\ge2\),
\[
 \epsilon\le9/16,\qquad k\epsilon/b\le4/\sqrt{32b}+2/32\le5/16.
\]
On \([0,9/16]\), convexity bounds \(-\log(1-z)\) by its secant, hence by \(3z/2\). The endpoint inequality \(\log(16/7)<27/32\) follows already from the cubic partial sum of \(e^{27/32}\). On the Chebyshev event all \(k\) factors in \((Y-k)_{\underline k}\) exceed or equal \(\nu(1-\epsilon)\). Therefore
\[
 \binom{Y-k}k\ge G_0:=\nu^k e^{-b/2}/k!,
\]
because \((3/2)k\epsilon\le15b/32<b/2\). Markov gives \(\Pr(B>G_0/4)\le4e^{-b/2}\). On the two good events together, \(\binom Yk\ge G_0\), so the proposal returns the largest true atom with probability at least \(4/5\). Every other cell has size strictly below \(Y-k\), since such a cell of size at least \(Y-k\) would by itself contribute \(G_0>B\). After deleting the proposed \(k\) copies of \(i\), the maximum of \(g\) is still attained at \(i\); thus \(D=W(c)\) and this proposal is accepted with probability one. Consequently the unconditional success probability exceeds
\[
 \frac45(1-1/16-4e^{-4})>11/16.
\]
The second inequality follows from \(e^4>256/5\), using its series up to degree seven. The first scheduled qualifying batch has \(n_0<64\max(k,k^2/b)/m\). Substituting \(f=5/16\) in (3) and using \(1+1/b\le9/8\) gives
\[
 \mathbb ET < \frac{11}{3}\cdot64\cdot\frac98 F_k(p)=264F_k(p).       \tag{6}
\]
At a point mass the first \(k\) draws are identical and accepted, with cost exactly \(k\).

## 3. One-alternative lower bounds — proved

For a single label of mass \(t\) multiply its mass by \(e^z\) and normalize the entire input. Define
\[
 H_t(z)=\log(1+t(e^z-1))-tz .
\]
This is the input-to-alternative KL when the tilted atom has mass \(t\). For a maximum atom, the same normalized tilt on the powered target is \(kz\), so its output KL is \(H_a(kz)\). Internal randomization can be included as an independent seed. On each event \(T=t'\), the likelihood ratio of the seed and stopped observations is the product of input likelihood ratios through \(t'\). All single-step log ratios are bounded for a fixed \(z\). If \(\mathbb E_pT<\infty\), summing their expectations on the predictable events \(\{T\ge j\}\) gives stopped KL \(\mathbb E_pT\,H_m(z)\). Both inputs have common support and terminate almost surely, so this is the KL of two probability measures on finite stopped transcripts. Conditional Jensen for \(-\log\) applied to the inverse likelihood ratio given the output gives output KL at most this stopped KL. Infinite expected cost satisfies any finite lower bound. We conclude
\[
 \mathbb E_pT\,H_m(z)\ge H_a(kz).                                    \tag{7}
\]

**3.1. Nonmajority.** Suppose \(a\le1/2\), and write \(r=s/m-1>0,\ \xi=r/(1+r),\ L=\log(1/a)\). Choose \(z=\log(1+2r)\), so \(kz=L+k\log(1+\xi)\). From \(\log(1+w)\le w\) and \(\log(1+2r)\ge2r/(1+r)\),
\[
 H_m(z)\le m(2r-\log(1+2r))\le 2(s-m)\xi.                           \tag{8}
\]
The second logarithmic inequality follows by differentiation with a nonnegative derivative difference \(2r^2/[(1+2r)(1+r)^2]\).

The function \(H_a\) is nonnegative and convex, with derivative at \(L\) equal to \((1-a)^2/(2-a)\), decreasing in \(a\). We claim
\[
 H_a(kz)\ge k\xi/6.                                                  \tag{9}
\]
If \(a\le1/4\), the derivative is at least \(9/28\) and \(\log(1+\xi)\ge(\log2)\xi\). Here \(\log2\ge2/3\), for example by the tangent inequality \(-\log x\ge 2(1-x)/(1+x)\) for \(0<x\le1\), obtained by differentiation. Convexity at \(L\) proves (9).
If \(1/4\le a\le1/2\), the derivative is at least \(1/6\), \(r\le4^{1/k}-1\le1\), \(\xi\le1/2\), and \(k\xi\le k\log(1+r)=L\le\log4\). The function \(H_a(L)=\log(2-a)+a\log a\) is decreasing here since its derivative is \(1+\log a-1/(2-a)<0\). Thus
\[
 H_a(L)\ge\log\frac{3}{2\sqrt2}>\frac{\log 2}{12}
 \ge\frac{k}{6}[\xi-\log(1+\xi)] .
\]
The strict comparison is \(3^{12}>2^{19}\); the last uses \(\xi-\log(1+\xi)\le\xi^2/2\) and \(k\xi^2/12\le\log4/24\). The convex tangent at \(L\) again proves (9). Combining (7)–(9) gives \(\mathbb E_pT\ge k/[12(s-m)]\).

**3.2. Majority.** Take \(z=-2b/k\). The event that the output equals the tilted atom changes from probability \(a\) to \(1-a\), so \(H_a(kz)=b\tanh(b/2)\). For \(h\ge0\), \(e^{-h}-1+h\le\min(h,h^2/2)\) by integration of \(1-e^{-h}\le\min(1,h)\). From (7) we have
\[
 \mathbb E_pT\ge \frac{\tanh(b/2)}{2m}\max\{k,k^2/b\}.
\]
Using \(e^b\ge1+b\) gives \(\tanh(b/2)\ge b/(2+b)\). This lower bound is at least \(k^2/[4m(1+b)]\), since \((1+b)/(2(2+b))\ge1/4\). It is also at least \(k/(4m)\), since \(\max(b,k)\ge(2+b)/2\) for \(k\ge2\). Consequently
\[
 \mathbb E_pT\ge F_k(p)/4.                                          \tag{10}
\]

**3.3. Point mass and \(k=1\).** If at the point mass \(\delta_i\) a universal algorithm can output \(i\) with positive probability after a fixed \(t<k\), choose \(p_\epsilon(i)=\epsilon,\ p_\epsilon(j)=1-\epsilon\) for another possible label. The same stopping event and seed set, reached after \(t\) copies of \(i\), has probability at least \(c\epsilon^t\), while the target's \(i\)-probability is \(O(\epsilon^k)\). This contradicts universality. Countably many stopping times allow extraction of fixed \(t\). The case \(k=1\) needs exactly one call at every input: a positive zero-call output probability for any fixed label would remain positive on a different point mass. Taking one draw attains it. This finishes (1).

## 4. C6, and the minimax overhead over first collisions — proved

For \(N\ge2\), substituting \(s=N^{1/k}/N,\ m=1/N,\ a=1/N\) gives \(R=kN/(N^{1/k}-1)\). Put \(x=\log N/k\). If \(x\ge1\), then
\[
 kN^{1-1/k}\le R\le \frac{kN^{1-1/k}}{1-e^{-1}} .
\]
If \(0<x\le1\), \(x\le e^x-1\le(e-1)x\), whence
\[
 \frac{Nk^2}{(e-1)\log N}\le R\le \frac{Nk^2}{\log N}.
\]
The upper estimates combined with (1) and its lower estimates combined with \(1/12\) give explicit constants. The assertion that integers have strictly sublinear cost in growing support uses fixed \(k\) (or appropriate joint growth); it cannot be made uniformly in \(k\). This distinction is independent of the status of any fractional-power lower bound.

Let \(J_k\) be the first time a label has appeared \(k\) times, \(\mu_k(p)=\mathbb E_pJ_k\). On the first \(j\) draws the union bound on matching \(k\)-subsets gives \(\Pr(J_k\le j)\le\binom jk s^k\le(j/A)^k\), \(A=(k!)^{1/k}/s\). A decreasing nonnegative function's left sums dominate its integral, so
\[
 \mu_k(p)\ge\int_0^A(1-(t/A)^k)\,dt
 =\frac{k}{k+1}\frac{(k!)^{1/k}}s \ge\frac{k}{es}.
\]
Indeed \(\log k!\ge\int_1^k\log x\,dx=k\log k-k+1\) and \(e^{1/k}\ge1+1/k\). By (4) our single universal sampler satisfies \(\mathbb E_pT_{\rm batch}\le(192e/7)k\mu_k(p)\). Conversely take \(p=U_2\). In (7), \(H_{1/2}(z)=\log\cosh(z/2)\); its ratio \(H_{1/2}(kz)/H_{1/2}(z)\to k^2\) by Taylor expansion at zero. Pigeonholing gives \(J_k\le 2k-1\) on this input. Hence
\[
 \frac{k^2}{2k-1}\le
 \inf_{B\ {\rm universal}}\sup_p\frac{\mathbb E_pT_B}{\mu_k(p)}
 \le\frac{192e}{7}\,k.                                              \tag{11}
\]
The same bounds hold when \(\inf_B\) and \(\sup_p\) are interchanged, by the same test instance and common sampler. This determines the optimal *order in \(k\)* if one may choose the sampler. The sharp worst-input growth of collision-map CFTP itself concerns a specified algorithm; (11) supplies no improved upper bound for that one. Even a fair coin yields exponential overhead for that CFTP in the cited paper. This last distinction matters for associated claims of resolving a paper's open question.

## 5. Reconciliation with the pinned draft

| Original line(s) | Independent decision and check |
|---|---|
| 9–36 | Definitions and all three branches agree. The convention that a zero-cost decision is permitted does not invalidate point-mass optimality when the input universe has at least two possible labels. |
| 97–159 | The apparent factor \(W(c)\) cancels at fixed positions, and \(D\) depends only on the residual. Deleting a selected label is equivalent to selecting and deleting a uniform matching subset. Equation (2) gives the exact output law. |
| 161–185 | The degree bound and dyadic series are valid, including a possible first qualifying batch. Equations (3)–(4) independently give termination and finite cost on the full single-source domain. |
| 187–211 | The likelihood ratio identity requires a discrete stopped observation path and may include a general independent random seed. Bounded one-draw log ratios and finite baseline mean justify interchange, with no finite-mean assumption on the alternative. |
| 217–245 | AM–GM with source weights and the \(2k\)-th factorial witness are valid on common inputs. In the single-source case §2.2 uses \(3k\), proving a strictly smaller certified constant. |
| 247–261 | Original bound \(\rho\le(1+1/\sqrt2)/2<6/7\) gives \(f\le6/13\); the multiplier in (3) is 14 and \(n_0<26R\), yielding 364. |
| 263–289 | \(H'_a(\log(1/a))=(1-a)^2/(2-a)\), the input-side derivative sign and the normalization cancel as claimed. Retaining the nonnegative intercept for \(1/4\le a\le1/2\) strengthens the lower constant to \(1/12\). |
| 291–316 | The negative tilt flips the target bit. The bound \(H_m(-h)\le m\min(h,h^2/2)\) applies for all \(h\ge0\). Section 3.2 simplifies the small-\(b\) check, upgrading this branch to \(1/4\). |
| 318–335 | The factorial occupancy and telescoping identities apply also at \(k=2\). \(us\ge16k^2\) suffices for the original \(1/9\) bound. The uniform estimate (4) upgrades the original 80. |
| 337–378 | These lines correctly revert to **full** counts. Counts of other labels need no independence from the top count; a union bound suffices. The proposal and envelope are evaluated conditional on the full counts. Inequality (6) reproves the step with threshold 32. |
| 380–386 | The finite positive-probability seed set survives a two-label tilt of a deterministic input. The proof works even if the procedure tries to output labels it has never seen. |
| 388–411 | The two uniform regimes in the source are correct. The polish plan's unqualified \(kN^{1-1/k}\) formula loses the large-\(k\) regime. At \(N=2\), (7) gives \(k^2\) as a sharp lower in the known-binary submodel and a lower in the full model. |
| 503–525 | Fixed-order CFTP statements and its particular high-order obstruction concern a different upper algorithm from (1). The appendix B.1 runtime factor's unit is blocks or \(\mathbb EN/\mu_k\), with \(\mathbb EN\) measured in original draws. |

The exact finite checks in integer_verify.py compare every coefficient of the joint count/output subprobability with the fixed-position formula in finite batches, and also check the complete rational grid described in integer_receipt.json. They test the sampler identity, envelope and arithmetic, and do not estimate the unknown unrestricted optimum. The infinite-input and uniform-in-\(k\) claims depend on the analytic proofs above.
