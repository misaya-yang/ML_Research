# Bounding the cost of the recorded exact baselines

Fix \(p,q\), \(Z=\sum_i p_iq_i>0\), and the algorithms used in the frozen-model experiments. These bounds price the actual implementations without having to finish a very long Monte Carlo replay.

## Marked mixture CFTP

Let \(r=(p+q)/2\) and \(S=\sum_i r_i^2\). The square-CFTP proposal has law \(r_i^2/S\). Its choice of label uses the unmarked tape. The two marked occurrences of its selected label therefore lead to cross-source acceptance with probability \(Z/(2S)\). Attempts use independent fresh tapes and the cost includes complete rejected attempts. By a renewal equation, the expected product cost is \(2S/Z\) times the expected cost of one square proposal. This identity permits dependence between the cost and acceptance in the same attempt. [Recorded sampler](../../experiments/pro_screen/a1/baselines.py)

Let \(U\) count the draws in a collision block, including the first repeated label. The construction pays for the first block in full. With probability \(1-S\) its first two labels differ, which leaves at least one nondefault entry in the first map; then it pays for a second, independent block. Thus the square proposal costs at least \((2-S)\mathbb E U\) on average. The survival probabilities through three draws give
\[
\mathbb E U\ge 3-S+\Pr(\text{three distinct})
=3-S+1-3S+2\sum_i r_i^3
\ge 3-S+\max(0,1-3S+2S^2).
\]
The last inequality uses \(\sum_i r_i^3\ge S^2\). Multiplication by \(2S(2-S)/Z\) yields the marked baseline lower bound. Its two factors in \(S\) have opposite monotonicity over \([0,1]\). The numerical calculation uses a lower endpoint for \(S(2-S)\) and an upper endpoint for \(S\) in the block-length bound.

## Growing fresh batches

Let \(s_t\) be the unconditional success probability of one \(t\)-by-\(t\) batch. On success it returns \(i\) with mass \(s_t p_iq_i/Z\); that label must occur at least once in each independent batch. Thus
\[
s_t\le Z h_t(p_i)h_t(q_i),\qquad h_t(x)=\frac{1-(1-x)^t}{x},\quad h_t(0)=t.
\]
For a one-sided private label this follows by adding an \(\epsilon\) contamination on the missing side and passing to the limit. Coupling the finite tape costs at most \(t\epsilon\), so its acceptance probability is continuous. The bound can be minimized over any subset of individual labels. It applies to the fresh-batch samplers here; they cannot carry witnesses from a failed batch to a later batch.

For the joint envelope \(s_1=Z\) and \(s_2=Z(2-Z)\). The generic ERS envelope additionally gives \(s_t\le t^2 Z/(2t-1)\). For either doubling schedule, if \(\bar s_t\) is a valid upper bound, charging every reached trial gives
\[
\mathbb E T\ge\sum_{j=0}^{J}2^{j+1}\prod_{k<j}(1-\min(1,\bar s_{2^k})).
\]
Truncation at any finite \(J\) drops only nonnegative cost. A lower survival estimate can also be rounded downward after each multiplication. All three algorithms have equal expected query counts across sources on each input (fair source choice until stopping in the marked algorithm). The previously proved balanced floor is also valid for each. [Per-source witness bound](two_source_product_complexity.md)

## One-sided numerical certificates

For binary64 weights \(w_i\), the program forms \(a_i=\lfloor 2^{30} w_i\rfloor\) and \(a_i^+=a_i+1_{\{w_i>0\}}\). Power-of-two scaling is exact. If \(A=\sum_i a_i\) and \(A^+=\sum_i a_i^+\), then \(a_i/A^+\le p_i\le a_i^+/A\) for the normalized law. Apply the same construction to \(q\). All second-order integer dot products are checked to fit in signed 64 bits. The remaining calculations use rational arithmetic.

The witness bound uses the indices of the largest \(p_i,q_i,p_iq_i\). Since \(h_t\) decreases, lower endpoints for the atom probabilities give upper endpoints for their factors. The minimum of \(t\), \(1/x\), and valid odd-order Bonferroni bounds further bounds \(h_t(x)\) rationally. For the routed rule, the code bounds its moments and event probabilities from the same integer intervals. It bounds \(Z\mathbb E T=2+u(5Z/s_p-2)+v(5Z/s_q-2)\) from above, using the correct endpoint of \(u,v\) according to the sign of each coefficient. Each baseline lower bound is rounded down, and the new sampler's upper bound up, to a millionth of a query before summing across articles.

A positive comparison therefore certifies an expectation gap on the fixed input panel. If intervals overlap, the certificate makes no ordering claim. The analysis is supplementary to the predeclared comparisons and applies to the specified implementations. [Certificate program](../../experiments/pro_screen/a1_gpu_confirmation/baseline_bounds.py)
