# Conditional scores and the cost of extra hits

**PROVEN.** Let a universally exact sampler return an ordered \(M\)-tuple \(Y\) of independent draws from \(q_i=p_i^a/Z_a\), for real \(a>1\). Write \(N_i\) for the number of source hits at label \(i\), \(T\) for the number of draws, and \(t_i(y)\) for the multiplicity of \(i\) in a word \(y\). Whenever \(E_pT<\infty\), for every positive-mass word and every positive-probability label,
\[
 E_p[N_i-p_iT\mid Y=y]=a(t_i(y)-M q_i).                          \tag{1}
\]
For a single output \(X\), \(h=\lceil a\rceil\), \(d=h-a\), this gives the exact accounting identity
\[
 E_pT=dR+a\sum_i q_i^2/p_i+
              \sum_i(q_i/p_i) E_p[N_i-h\mid X=i].                  \tag{2}
\]
In particular the gap above the strengthened fractional witness lower bound counts the extra sightings of the returned label, weighted by its reciprocal sampling probability. At a uniform law, \(E T=dN+a+N E[N_X-h]\). For \(d=0\), omit the term \(dR\) even if \(R\) is infinite.

**Proof.** Multiply \(p_i\) by \(e^z\) and divide all probabilities by \(D_z=1+(e^z-1)p_i\). For every finite terminal cylinder the likelihood ratio is \(e^{zN_i}D_z^{-T}\); internal randomness has the same conditional law. Summation over terminal paths gives
\[
 \log E_p[e^{zN_i}D_z^{-T}\mid Y=y]
 = az t_i(y)-M\log(1+(e^{az}-1)q_i).
\]
Both signs of \(z\) are permitted. By Jensen the right side is at least \(z E[N_i\mid y]-(\log D_z)E[T\mid y]\). The two explicit differentiable sides of this inequality agree at zero. Their derivatives there agree, proving (1). This argument never differentiates an infinite stopped-path sum. Substitution of \(M=1\), followed by nonnegative summation using \(N_i\ge h\) on \(X=i\), yields (2). More generally the finite-cylinder small-mass argument gives \(N_i\ge\lceil a t_i(y)\rceil\) on \(Y=y\). Substitution in (1) gives
\[
 E_p T\ \ge\ \sum_y q^{\otimes M}(y)
 \sup_{i:p_i>0}\frac{\lceil a t_i(y)\rceil-a t_i(y)+Ma q_i}{p_i}.
\]
If the input mean is infinite the lower bound remains valid. For one output and a point mass (2) reduces to the identity \(ET=ET\); the witness itself gives \(ET\ge h\).

**Exact sanity check.** For the raw square sampler taking fresh pairs until equal, \(p=(1/2,1/3,1/6)\) gives \(Z_2=7/18\), \(q=(9,4,1)/14\), mean cost \(36/7\). Given final output \(i\), the last pair contributes two hits. Each earlier failed pair contributes mean \(2p_i(1-p_i)/(1-Z_2)\) hits and the mean count of such pairs is \((1-Z_2)/Z_2\), independent of the final label. Thus the conditional mean extra sightings are \((9/7,8/7,5/7)\). Substituting gives \(2\sum_i q_i^2/p_i=108/49\) and the overshoot term \(144/49\), totaling \(36/7\). The companion verification reproduces the score at integer and half-integer powers on finite laws.

**Lean plan.** Use finite-word likelihood products, countable sums of nonnegative terms, conditional expectation on a positive-probability event, Jensen for the exponential, and the derivative at a local minimum of a differentiable real function. All stopping-time integrability follows from \(N_i\le T\).
