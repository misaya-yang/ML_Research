# A second construction near an integer using only labels and integer batches

Fix an integer \(h\ge2\) and \(0<\delta\le1/2\). One sampler, universally exact at \(\alpha=h-\delta\), has uniform-input cost \(O_h(N^{1-1/h}+\delta N)\), with a constant independent of \(N,\delta\). The witness and \(\delta R\) lower bounds match this expression. This supplementary proof provides a discrete cross-check of the uniform boundary. It makes no claim of an absolute-in-\(h\) constant.

**Construction.** Obtain \(n\) from one independent pilot ending at the first \(h\)-fold collision, and set \(J=\lceil n^{h/(h-1)}\rceil\). For \(d_j=(\delta)_j/j!\), define
\[
 A=\sum_{j<J}d_j=Jd_J/\delta,\quad B=\sum_{j\ge J}d_j/(j+1)=d_J/(1-\delta),\quad v=nB/A.
\]
These are a partial sum and a telescoping sum, using \(d_j-d_{j+1}=(1-\delta)d_j/(j+1)\).

Keep \(n,J\) fixed for the output and choose one of two branches with equal probability per fresh attempt. For \(l=h,h-1\), draw \(h\) independent blocks, size \(n\) for the first \(l\), size \(n-1\) for the rest. Write \(W_l\) for the number of equal-label position tuples across the first \(l\) blocks. Reject if zero, and otherwise select one such tuple uniformly, obtaining label \(x\). Remove its positions so that the residual \(h\) blocks each have size \(n-1\). For these residual counts, let \(D\) be the maximum over all labels \(y\) of two quantities: \(W_h\) after restoring one \(y\) to each of \(h\) blocks, and \(vW_{h-1}\) after restoring one \(y\) to each of the first \(h-1\) blocks. All unseen labels give the same value. Pass with probability \(W_h/D\) in branch \(h\), or \(vW_{h-1}/D\) in branch \(h-1\). The actual restoration is among those in the maximum.

In branch \(h\), draw \(j<J\) with law \(d_j/A\), and accept if the next \(j\) labels all differ from \(x\), breaking at the first hit. In branch \(h-1\), draw \(j\ge J\) with law \(d_j/[(j+1)B]\), and accept if the next \(j+1\) draws have exactly one \(x\), breaking at the second hit. An exact draw from the latter law can use successive survival probabilities \(d_{m+1}/d_m\) for \(m\ge J\). Its internal arithmetic is finite almost surely, with no claim on its mean; the model charges oracle calls.

**Exactness for arbitrary laws.** A designated tuple survives the first filter with probability indicator(matched) times \(1/D\) or \(v/D\). Its matched value is independent of the residual. Hence with \(I=E(1/D)>0\), the two branches' unconditional prefilter masses before the fair branch choice are \(n^hI p_x^h\) and \(v n^{h-1}I p_x^{h-1}\). The exactly-one-hit test at length \(j+1\) has probability \((j+1)p_x(1-p_x)^j\). Adding the branches gives
\[
 \mathbb P(\text{one attempt returns }x\mid n)=\frac{n^h I}{2A}p_x^h\sum_{j\ge0}d_j(1-p_x)^j=\frac{n^h I}{2A}p_x^{h-\delta}
\]
for positive \(p_x\). Zero-mass labels never appear. This proves exactness for every fixed \(n\) and positive chance of success. The pilot is finite almost surely on every countable law.

**Cost on the uniform law.** Put \(u=N^{1-1/h}\), \(t=n/u\), and \(\gamma=h/(h-1)\). Residual tuple expectations are at most \(t^h\) and \(t^{h-1}N^{1/h}\), respectively. If \(M\) is the largest pooled residual label count, restoring one label changes either tuple count by at most \(C_h(1+M^{h-1})\), by binomial expansion. Since \(M^{h-1}\le C_h(1+\sum_x(C_x)_h^{\rm fall})\), its mean is at most \(C_h(1+t^h)\). Also \(v\le n/J\le1\), and \((n/J)t^{h-1}N^{1/h}\le t^{h-1-1/(h-1)}\le1+t^h\). Thus \(ED\le C_h(1+t^h)\). Using \(I\ge1/ED\), \(J\le2n^\gamma\), and \(A=\prod_{i<J}(1+\delta/i)\le e J^\delta\), the expected cost of blocks per output, conditional on \(n\), is at most
\[
 C_h u(t^{1+\gamma\delta-h}+t^{1+\gamma\delta}).
\]
The product for \(A\) runs over positive \(i<J\), with empty product 1.

After division by the success probability, all prefilter factors cancel in the test costs. The low branch contributes at most \(N^{-\delta}\sum_{j<J}j d_j\le C\delta N(J/N)^{1+\delta}\), using \(d_j\le e\delta j^{\delta-1}\) for \(j\ge1\). The high branch contributes at most
\[
 N^{1-\delta}\sum_{j\ge J}\frac{d_j}{j+1}\min(j+1,2N)\le C\delta N[1+\log_+(N/J)].
\]
The minimum bounds the expected draws through the second hit. For \(J\le j\le N\) sum \(e\delta N^\delta/j\). For \(j>N\), telescope the coefficient tail and use \(1/(1-\delta)\le2\).

It remains to integrate over the pilot. The collision union bound yields \(P(t\le a)\le a^h/h!\). Its positive moments are uniformly bounded: the collision-mean upper bound \(EJ_h\le hu\), Markov at \(\lceil2hu\rceil\), and independent fixed-length blocks give an exponential upper tail for \(J_h/u\). Consequently all powers above, including the worst negative power \(1-h>-h\), and \(|\log t|\) have uniformly bounded means. The pilot adds \(O_h(u)\). This proves the assertion.

`check_window.py` enumerates full batch counts and then deletes selected matched positions. For \(\delta=1/2\), rational laws with rational square roots allow the infinite tail mass and final output law to be checked as exact fractions. `check_window.out` gives the result.
