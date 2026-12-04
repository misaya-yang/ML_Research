# Source audit and quantifiers

The proofs use the December 3 main tree at 23f0cd799d729bb7df8fb43de9059873f4896a09, and the comparison plan on claude/polish-plan-20261203 at f168e28d809570b23a8004ced4ca2581b073d2fe. The integer and fractional manuscripts were also inspected in the earlier main snapshot a18fd4ed05e7ff67bc3a38cbc6a8bee6b6c48b80. The two later Wald manuscripts are present on the final main snapshot. The November 30 research pack is a secondary project source. Conditions and verdicts below concern a single source of IID labels.

The author-supplied revised PDF has 32 pages and SHA-256 0cb7b763a7fa2bf81134621271d4da4193d80745b03f9c27c08cc45fedc00d24. In that version Theorem 1 is on p. 3, lines 154–161, and Theorem 2 is on p. 4, lines 162–165. Lemma 3 on p. 7 uses the stopped-count identity at lines 339–340. The open questions are on p. 10, lines 529–535. Appendix B.1, Proposition 12, is on p. 21, lines 1098–1104. Appendix B.3, Proposition 14, is on pp. 25–26, lines 1327–1377. Appendix C.3, p. 28, lines 1469–1480, distinguishes CALM's exact group-rejection integer stage from CFTP. The prior authors' uniform fractional cost analysis is in a public response; the revised conclusion itself states the construction and the open problem. The source PDF is excluded from the deliverables.

## C1

The integer manuscript's line-by-line ledger is §5 of [the integer proof](C1_C6_INTEGER_PROOF.md). The two concentration cases, stopped likelihood comparison, and the point-mass endpoint survive. Numerical wording in the plan's table needs a qualification. On a fair coin, $F_k/k^2\to2/\log2$. The actual algorithm has a different cost expression. For a batch of size $n$, its exact success probability is
\[
 \binom nk 2^{1-k}\,E\!\left[\big\{\binom{\max(B,n-k-B)+k}k+
                   \binom{\min(B,n-k-B)}k\big\}^{-1}\right],
 \quad B\sim {\rm Binomial}(n-k,1/2).
\]
This follows by conditioning the leave-out formula on the number of heads in the residual. Sum each dyadic batch size times the product of previous failure probabilities. Outward rational enclosures, including the infinite expected-cost tail, give the following intervals. The asymptotic coefficient of the actual algorithm remains undetermined by this calculation.

| $k$ | Certified interval for mean draws divided by $k^2$ |
|---|---|
| 2 | [1.3115010, 1.3115011] |
| 4 | [1.7905294, 1.7905295] |
| 8 | [2.0793207, 2.0793208] |
| 16 | [2.1930711, 2.1930712] |
| 32 | [2.2424346, 2.2424347] |

[Exact verification code](verification/fair_batch_verify.py) · [Output](verification/fair_batch_receipt.json)

## C2 and C4

The source is experiments/a1_fractional/THEOREM.md. Its opening line 5 expressly requires $0<\beta<1$; it is the broader interpretation of the prompt that fails at integers.

| Source lines | Verdict and reason |
|---|---|
| 5–15 | **PROVEN** in the stationary independent-restart model defined there. Finite $\Theta$ comparisons refer to $R<\infty$. A factor depending on $\alpha$ can be arbitrarily large as the power varies. |
| 17–25 | **PROVEN.** The finite-cylinder witness applies to an arbitrary free random seed by taking the measure of seeds conditional on that word. The tilt ratio integrates over finite stopped words; almost-sure termination under both laws ensures no missing mass. Jensen applies to $D^{-T}$ on the event of that output. The stronger term $\alpha\sum q_\alpha^2/p$ from the displayed conditional bound survives summation. See [full derivation](phase_boundary.md). |
| 27–33 | **PROVEN** for the stated countably infinite label universe. Universality on laws with at least three possible labels forces a common acceptance multiplier. A proposal of any cost preserves the lower bound; an upper bound needs an efficient proposal. |
| 35–51 | **PROVEN for the fixed-power rate.** The deletion in the coin makes its denominator independent of the designated position. The simpler stopped gate gives an independent proof of the same upper theorem including the case $k=1$, with every sample charged. See [gate proof](gate_theory.md). |
| 53–57 | **PROVEN** for the fixed-pilot alternative and the stated two-head exponents. On the two-head family one needs $\alpha>2$ and tail multiplicity growing fast enough, for instance the integer ceiling specified in [the C4 proof](phase_boundary.md). The alternative with one pilot per output first conditions on that pilot and then averages the ratios. |
| 59–78 | The router, approximate/capped delivery and regenerative-mixture variants are separate statements. C1–C6 and the reported constants use neither routing performance nor truncated empirical outputs. |

**Match-only infimum, with proof.** Let a fresh match-only gate for a proposed $x$ accept with probability $f_x(u)$ on IID bits of bias $u$. Exactness of repeated rounds requires $f_x(p_x)/p_x^\beta$ to agree across positive atoms. For any two distinct labels at masses $u,v\in(0,1)$, join them via a third label of mass $w<\min(1-u,1-v)$ using two different probability laws. Fill each remaining mass on an unused label. The two ratios therefore agree. The same intermediate label treats two biases of one label. Thus $f_x(u)=c u^\beta$ with $0<c\le1$. At $u=1$, continuity follows from a.s. halting there: choose a finite truncation whose all-head stopping probability exceeds $1-\varepsilon$. Every fixed stopped decision probability up to that truncation is continuous; the omitted mass is at most $2\varepsilon$ near 1.

A finite accepting sequence with no match would have nonzero limiting probability as $u\downarrow0$. Consequently all acceptances require at least one match. The expected number of matches in a gate is $uE[T_{\rm gate}]$ by summing over requested bits. Thus $E[T_{\rm gate}]\ge cu^{\beta-1}$. With a proposal of mean $K_k$, divide its mean round cost by success $cZ_\alpha/Z_k$ to obtain
\[
 E[T]\ge R+K_k Z_k/(cZ_\alpha).
\]
The Mendo gate accepts on its first match and attains the bound at $c=1$. Taking infima over universal integer proposals yields $R+(Z_k/Z_\alpha){\rm OPT}_k(p)$. The direct two-stage comparison in [the separation proof](phase_boundary.md) uses only the specified fresh match gate, so it also works without proving this broader optimization statement. The third-label argument does not claim optimality in a promised known binary alphabet.

## C3 and C5

The source for C3 is Claude_worksapce/A_STAR_Long/core/WALD_STOPPED.md.

| Source lines | Verdict and reason |
|---|---|
| 3–11 | **PROVEN.** Each factory request starts a fresh independent block. Its count is bounded by $r$, including the terminal observation. |
| 13–24 | **PROVEN** with the qualification that the bare stopped block has a *linear* coin bias. The powered coin uses the full outer factory. A single positive-mass label bounds $\mu_r$ by a negative-binomial mean. |
| 26–34 | **PROVEN.** Reach of a new block is independent of its cost. The decision within that block can be correlated with its cost. The nonnegative sum over reached blocks and then over attempts gives the raw cost even at infinite mean. |
| 36–47 | **PROVEN** with a rate-optimal integer proposal. The union bound supplies a lower collision scale, and $\|p\|_k^{\alpha-1}\le Z_{\alpha-1}$. The word “optimal” in the source must allow a constant depending on the fixed exponent here. |
| 49–52 | **PROVEN** for the uniform family only. Its threshold is $\lceil k\beta\rceil$. The all-law minimal fixed order is $k$. |

For the all-law statement C5 and the constants manuscript, [the fixed-order proof](gate_theory.md) ends with a separate line audit of WALD_FIXED_ORDER.md and WALD_CONSTANTS.md. An arbitrary exact sampler has no intrinsic order $r$ in this sense. The quantified worst case is the supremum of the displayed gate cost over laws with $R\le u$, as $u\to\infty$. Constants of its exponent depend on the fixed $\alpha,r$, and finite constants for the entire supremum at every $u\ge4$ are given in [the finite-order bounds](finite_order_constants.md).

## C6, the comparison plan and the paper's open questions

**PROVEN** with fixed $k$ and fixed $0<\beta<1$ on growing uniform supports. **FALSE** with constants uniform in the power. Even at $N=2$ the cost of integer powering grows quadratically in $k$. At $h=3$, $N\to\infty$ and $\alpha=3-1/N$, the noninteger cost grows on the $N^{2/3}$ scale. The [uniform theorem](uniform_phase.md) proves both statements with absolute constants.

The comparison plan correctly identifies the independent match-only stage and the known-alphabet qualification to the binary random walk. The author responses already give a uniform-input fractional cost. A worst-case block-count constant of a named CFTP algorithm in Appendix B.3 and the best achievable by any universal sampler are different optimization problems. The former has an exact worst-uniform-support exponential rate and an unresolved small interval on general inputs. The latter grows linearly in $k$. The [CFTP comparison](CFTP_EXPONENTIAL_RATE.md) gives the two respective exponential bases. Expected-total-draw and conditional delivery at a fixed budget are distinct batch objectives. [The product theorem](P6_JOINT_OUTPUTS.md) treats both. Approximate sampling appears among the submission's open problems but is outside the six exact-sampling tasks here.

For the auxiliary monotonicity statement in §6 of uniform_phase.md, the derivative of $z\log(1+1/(z-1))$ is $\log(1+1/(z-1))-1/(z-1)\le0$ for $z>1$. This gives $(h/(h-1))^h\le4$ for $h\ge2$.
