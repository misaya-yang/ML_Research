# Exact delivery under an arbitrary fixed sample budget

**PROVEN.** Fix a countably infinite label universe, integer power \(k\ge2\), word length \(M\ge1\), and draw budget \(n\). A universal equality-only procedure returns an ordered word or abstains. Write \(H(p)\) for its delivery probability. The required unconditional word probabilities are \(H(p)\prod_{j=1}^M q_k(y_j)\), including when \(H(p)=0\). Independent bits are free. At a fixed input the maximal delivery probability has the finite formula below. This complements the expected-cost theorem in P6_JOINT_OUTPUTS.md. Stopping a variable-time exact algorithm at a deadline generally changes its conditional output law. The models must be specified separately.

## The finite formula

If \(n<kM\), the maximum is zero. Otherwise put \(l=n-kM\). For any finite count vector \(v\), let \([v]\) be its positive coordinates in decreasing order, \(|v|=\sum v_i\), and \(B(v)=|v|!/\prod v_i!\). For each partition \(\lambda\vdash l\), put
\[
 m_\lambda(p)=\sum_{[r]=\lambda}\prod_i p_i^{r_i}.
\]
Here the sum ranges over distinct finitely supported histograms indexed by labels, including the empty histogram when \(l=0\). Define a finite polytope with one nonnegative coordinate \(g_\lambda\) per partition of \(l\). For each partition \(c\vdash n\) impose
\[
 \sum_{|t|=M,\;kt\le c} B(t)g_{[c-kt]}\le B(c).                  \tag{1}
\]
The **sharp pointwise maximum** over universal procedures is
\[
 H^*(p)=Z_k(p)^M\max_{g\ \mathrm{satisfies}\ (1)}
                  \sum_{\lambda\vdash l} g_\lambda m_\lambda(p).    \tag{2}
\]
All dimensions and coefficients in (1) depend only on \(k,M,n\). Any one feasible vector, once fixed, defines a valid rule on every input. For a known finite universe of at least two labels and size \(s\), retain only partitions of length at most \(s\) and use that universe throughout the proof.

**Necessity.** Pad unused draws to length \(n\). Fix a word \(y\) and let \(t_i\) be its multiplicities. Its unconditional return probability is a homogeneous series \(P_y(p)=\sum_c b_y(c)p^c\), with nonnegative coefficients obtained by summing the internal return probabilities over the \(B(c)\) sample strings of histogram \(c\). Hence \(\sum_y b_y(c)\le B(c)\). Each contributing histogram satisfies \(c_i\ge kt_i\). Indeed, giving a violating label mass \(u\downarrow0\) and distributing the rest in fixed positive proportions over the other required labels and at least one alternative makes this cylinder contribute at least a positive constant times \(u^{c_i}\), whereas \(P_y\le q_k(i)^{t_i}=O(u^{kt_i})\). This proves the zero-budget case and permits division by \(p^{kt}\).

On the positive simplex of any finite alphabet containing two output words, \(P_y/p^{kt}=H/Z_k^M\) is independent of the chosen word. Both quotients are homogeneous polynomials of degree \(l\). Normalization extends equality to the open positive orthant; the polynomial identity forces all coefficients equal. Given any residual histogram and words, work in a finite alphabet containing their union. Thus \(b_y(kt+r)\) depends only on \(r\), including when a label in \(r\) also occurs in \(y\). Invariance under permutations of labels then makes this coefficient depend only on \([r]\). Summing over the \(B(t)\) output words of each multiplicity gives (1). Summing these nonnegative series over all words gives (2) as an upper bound also on infinite-support inputs. The sums converge since (1) bounds their total by one.

**Attainment.** After observing histogram \(c\), assign each eligible individual word \(y\) mass \(g_{[c-kt]}/B(c)\). Equation (1) permits abstention with the remaining mass. The rule can enumerate in order of first label appearance, so uses only equality. Multiplication by \(B(c)p^c\) and summation recover exactly the probabilities in the necessity proof. The coordinates of (1) are bounded: for each residual shape add all \(kM\) occurrences to one cell (use a new one for the empty residual); the resulting row bounds that coordinate. The nonempty rational polytope is compact. A maximizing rational vertex therefore exists even when the objective is real. Selection of the best vertex at the evaluation law is the pointwise convention in (2). No knowledge of probabilities is used during execution of any fixed vertex rule.

## A simultaneous optimum for less than one block of slack

**PROVEN.** If \(0\le l<k\), define \(R_l\) as the histogram of \(l\) fresh draws, \(L=\max_i (R_l)_i\) with \(L=0\) when \(l=0\). A single universal procedure achieves
\[
 H^*(p)= Z_k^M {n\choose l}\,E_p\left[{kM+L\choose L}^{-1}\right]. \tag{3}
\]
Since every residual coordinate is below \(k\), a feasible row has unique \(t_i=\lfloor c_i/k\rfloor\). For given residual \(r\), each bound has form \(g_{[r]}\le B(r+kt)/B(t)\). To find the smallest such bound maximize \(\prod_i(r_i+kt_i)!/t_i!\). Starting with \(t=0\), adding an output to a coordinate with current output count \(v\) and residual count \(b\) multiplies the product by
\[
 {b+kv+1\over v+1}\prod_{s=2}^{k}(b+kv+s).
\]
This is nondecreasing in both \(v,b\), since \(0\le b\le k-1\). At addition number \(s+1\) the multiplier is at most the multiplier at \(v=s, b=r_*:=\max_i r_i\). All additions in a single largest cell attain the bound. Hence the coordinatewise maximal feasible coefficient is \(n!r_*!/[(kM+r_*)!\prod_i r_i!]\). Substitution in (2), using multinomial probabilities for \(R_l\), proves (3). At \(l=0\) this gives \(Z_k^M\).

## No simultaneous maximizer at general slack

**PROVEN.** Let \((k,M,n)=(2,1,7)\), and write the seven coordinates for partitions of 5 in decreasing lexicographic order as \(A,B,C,D,E,F,G\). On a point mass delivery is \(A\). On three equally likely labels it is \((A+2B+2C+D+E)/243\), by direct evaluation of the monomial symmetric functions. The rows for (7), (6,1), (5,2), (5,1,1), (4,2,1) give respectively
\[
 A\le1,\qquad B\le7,\qquad A+C\le21,\qquad D\le42,\qquad B+E\le105.
\]
Thus the uniform numerator is at most \(2(A+C)+(B+E)+B+D-A\le196-A\). The vectors \((0,7,21,42,98,0,0)\) and \((1,7,20,42,98,0,0)\) satisfy every row. For a direct check the remaining nonvacuous left/right sides, in decreasing partition order after omitting the five rows above, are \(B+C\le35,\ F\le210,\ 2D\le140,\ 2C+E\le210,\ D+F\le420,\ G\le840,\ 3E\le630,\ 2F\le1260,\ G\le2520\); the verification program generates the rows directly. Consequently the optimum on the uniform input is \(196/243\). Any point-mass-optimal rule has uniform delivery at most \(195/243\). This exhibits why the maximization in (2) cannot in general use one input-independent optimum vertex.

## Finite deadlines and noninteger powers

**PROVEN.** If \(a>1\) is noninteger, \(M\ge1\), and the label universe contains at least two labels, every universal conditionally exact fixed-budget rule has zero delivery at every law. A positive delivery would contain a positive seed-probability cylinder involving finitely many labels. Extend their alphabet by two distinct labels \(i,j\) if necessary. This cylinder ensures strictly positive delivery throughout the positive simplex on that finite alphabet. The unconditional return probabilities of \(y=(i,\ldots,i)\) and \(z=(j,i,\ldots,i)\) are homogeneous degree-\(n\) polynomials \(P_y,P_z\), positive on that simplex. Their ratio must be \((p_i/p_j)^a\). By homogeneity vary the unnormalized weight of \(i\) to \(u>0\) while keeping every other weight, including that of \(j\), equal to one. The resulting polynomial ratio has an integer order at zero (the difference between two nonnegative integral orders). It cannot equal \(u^a\). This argument also applies when the original positive delivery was at a point mass or on an infinite support, since a positive finite cylinder survives the finite-alphabet restriction.

**Lean plan.** Use integer partitions or canonically sorted finitely supported functions for equality orbits; finite products, multinomial counting and finite sums for (1); multivariate polynomials and evaluation on an open box for coefficient uniqueness. Extend to countable laws by nonnegative summation (Tonelli). The short-slack result requires only factorial recurrences and monotonicity. The numerical companion uses exact rational arithmetic and enumerates input strings independently of the histogram constraints.

**Attribution.** The binary one-output obstruction for a noninteger power was already recorded in experiments/a1_fractional/THEOREM.md, § on fixed budgets. The polynomial-ratio proof here extends that obstruction to words and countable supports. The all-budget integer partition polytope and its conflicting-optimum example go beyond the minimal-budget result in P6_JOINT_OUTPUTS.md.
