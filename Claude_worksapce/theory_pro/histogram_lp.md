# Computing each level with partitions instead of ordered histories

**PROVEN.** The statistical linear programs in finite_lp_pointwise.md have an equivalent histogram formulation, including their finite-depth values. At depth \(b\) the number of variables is at most
\[
 \sum_{t=1}^b \lfloor\sqrt{2t}\rfloor\,\mathsf p(t),
\]
where \(\mathsf p(t)\) counts integer partitions. The formulation explicitly uses multinomial polynomials, deletion of one position, and linear inequalities; it never enumerates algorithms.

For each histogram \(c\) of mass \(t\le b\) let \(g_{t,i}(c)\) denote the cumulative probability of having output the observed label \(i\) by depth \(t\), given \(c\). Average over the uniform ordering of the multiset and the independent seed. Relabeling invariance means it depends only on the partition \([c]\) and the distinguished count \(c_i\), even if several cells have that count. Set entries at \(c_i<h\) and at \(t=0\) to zero. Let
\[
 (Dg)_{t,i}(c)=\sum_{j:c_j>0}(c_j/t)g_{t-1,i}(c-e_j).
\]
The necessary and sufficient finite stochastic constraints are
\[
              g_{t,i}(c)\ge (Dg)_{t,i}(c),\qquad \sum_i g_{t,i}(c)\le1. \tag{1}
\]
The first term on the right is the mass already assigned before the final draw, conditional on the full histogram. Indeed the last draw has label \(j\) with probability \(c_j/t\), and the preceding word is a uniform ordering of \(c-e_j\).

Conversely, on reaching histogram \(c\) without having delivered, assign each eligible \(i\) probability
\[
 \frac{g_{t,i}(c)-(Dg)_{t,i}(c)}{1-\sum_i (Dg)_{t,i}(c)} .
\]
The leftover probability continues. A zero denominator is never encountered on a reached state of positive probability. Induction shows that averaging over input order and seed gives exactly the prescribed cumulative probabilities. This is one rule for every input law. The denominator in this proof can be computed at runtime from the current histogram and a fixed table. Arbitrary equal-count labels each receive the same mass.

The law used in a finite dominance test gives
\[
 S_{t,i}(v)=\sum_{|c|=t}{t\choose c}\,v^c g_{t,i}(c).
\]
For the objective group histograms by partition \(\lambda\). With \(c\) any representative, their total probability is \({t\choose c}m_\lambda(p)\). The surviving mass at \(t\) is therefore
\[
 \sum_{\lambda\vdash t}{t\choose c}m_\lambda(p)
                [1-\sum_i g_{t,i}(c)] .
\]
Sum over \(0\le t<b\). These are exactly the same dominance tests and objective as before. Every original history rule induces (1); the converse construction induces a history rule with the same finite marginals. This proves equality of the two LP optima. A partition with \(s\) distinct positive part sizes has \(t\ge1+2+\cdots+s\), giving the displayed variable count. For computational restrictions, a computable absolute-history table can be averaged over finitely many permutations to obtain computable cumulative histogram entries. A reached positive denominator and a computable table implement the converse. The computable hierarchy may equivalently index descriptions of histogram tables.

The finite binary polynomial-envelope connection appears in Nacu and Peres, Proposition 3, including conditional deletion via a hypergeometric distribution. The present formulation records every possible output label on countable inputs and minimizes the pointwise mean. Global exactness of the limiting relaxed LP still requires the residual extension. [Nacu and Peres](https://arxiv.org/pdf/math/0309222) · [Proof of extension](finite_lp_pointwise.md)
