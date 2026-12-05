# Remove the known probability floor from the sharp deadline rate

This extends the compact-model sharp result (internal prerequisite: `ORAL_SHARP_COMPACT_EXACT_DEADLINE.md`)
to the **entire known finite simplex**, including inputs with zeros.
The alphabet and an interior design point \(p_0\) are specified. The
unknown actual law \(p\) is never supplied to the algorithm. For the
escort map \(p\mapsto q_p\), set
\[
\Gamma(p_0)=\sup_{p>0,\ p\ne p_0}\frac{D(q_{p_0}\Vert q_p)}{D(p_0\Vert p)}.
\]
The claimed threshold is finite (\(\Gamma\le\alpha^2
d^{1-1/\alpha}\), by integration of covariance along an exponential
path; see the independent audit (internal prerequisite: `ORAL_OCCUPANCY_VS_INFORMATION.md`)).
Rates larger than \(\Gamma\) permit exact eventual output and
near-unit capped delivery at \(p_0\); rates below it fail
exponentially for any universally exact algorithm. This is not a
claim of practical time, expected raw cost, unknown alphabet, or
uniformly adapting to an unspecified design point.

**Global fast-submass domination without a probability floor.**
Keep the compact construction and notation \(F_p(b)\) for the
possibly abstaining Gaussian count kernel. The local proof at
\(p_0\) is unchanged. In a central compact neighborhood use the
same likelihood comparison and quadratic deficit. Away from that
neighborhood a uniform estimate is
\[
\big\|\log(p/p_0)\big\|_\infty+
\big\|\log(q_p/q_{p_0})\big\|_\infty
\le C_{p_0,\alpha}\big(1+D(p_0\Vert p)\big).
\]
Indeed each \(\log(1/p_i)\) is nonnegative and dominated by
\([D(p_0\Vert p)+H(p_0)]/p_{0,i}\), and the escort log normalizer
is uniformly bounded on the finite simplex. Thus the two type
likelihood errors cost at most \(C_R\sqrt M(1+D(p_0\Vert p))\).
The strict rate margin pays \(c M D(p_0\Vert p)\); Pinsker bounds
the latter divergence away from zero outside the central region.
A factor \(1-\varepsilon\) consequently gives
\((1-\varepsilon)F_p(b)\le(1-\varepsilon/2)Q_p(b)\) uniformly
over the open simplex at all sufficiently large \(M\).
By continuity it holds on the boundary too.

**An exact continuation also works at boundary laws.** For every
coordinate \(i\), let its raw mass tend to zero keeping the
normalized complement fixed. Comparing the logarithmic divergences
proves \(\Gamma(p_0)\ge\alpha q_{0,i}/p_{0,i}\). With strict rate
slack, any fast-eligible counts \(c,b\) for large \(M\) satisfy
\(c_i\ge\alpha b_i\) in every coordinate: their centers are \(n p_0\)
and \(M q_0\), and their windows only contribute \(O_R(\sqrt M)\).
Consequently for each \(b\), the ratio has the closed-simplex
continuous extension
\[
 L_b(p)=Z_\alpha(p)^M
 \sum_{c\ {\rm eligible}}
 \frac{\binom{n}{c_1,\ldots,c_d}}{\binom{M}{b_1,\ldots,b_d}}
 K(c,b)\prod_i p_i^{c_i-\alpha b_i}
 = F_p(b)/Q_p(b) \quad(p>0),
\]
where zero powers are one and \(K(c,b)\) is the fast
conditional cell probability. For a forbidden \(b\), set \(L_b=0\).
In particular \(L_b\) remains uniformly bounded at the boundary.
If the fast branch abstains, use fresh independent tapes to propose
\(b\) from \(Q_p\) by a scalar exact escort factory repeated \(M\)
times, and accept with probability
\([1-(1-\varepsilon)L_b(p)]/2\). Each acceptance coin is continuous
on the closed simplex and bounded in \([\varepsilon/4,1/2]\) by
construction, so the compact-note Bernstein/Pólya factory applies.
An output type with \(Q_p(b)=0\) never appears in these proposals.
The accepted law is the normalized residual by elementary rejection,
and repeating terminates a.s. A final uniform shuffle converts the
count output to the ordered IID sequence. The residual may take
very many draws, which are not part of any capped-success event;
they are not claimed cheap.
