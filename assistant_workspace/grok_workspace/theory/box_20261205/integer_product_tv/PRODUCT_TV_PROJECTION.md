# Total-variation projection for IID products of integer-power mixtures

**Internal proof draft; not independently refereed.** Let p have finite positive support and let $q_s(x)=p(x)^s/\sum_y p(y)^s$. For noninteger $\alpha\in(k,k+1)$ and integer $M\ge1$,

$$
\inf_{r\in\overline{\operatorname{conv}}\{q_0,q_1,\ldots\}}
 \operatorname{TV}(q_\alpha^{\otimes M},r^{\otimes M})
 =
\min_{w\in[0,1]}
 \operatorname{TV}\bigl(q_\alpha^{\otimes M},
 [(1-w)q_k+wq_{k+1}]^{\otimes M}\bigr).
$$

Including the limiting $q_\infty$ does not change the result. The same fixed mixture is sampled independently at each coordinate. A random weight shared by the whole batch, correlated outputs, and methods outside the integer hull are excluded.

## Proof

Fix a finite roster of powers $0,\ldots,K$ with $K\ge k+1$. First minimize the smooth product f-divergence for $f_\epsilon(t)=(\sqrt{(t-1)^2+\epsilon^2}-\epsilon)/2$, whose perspective differs from TV by at most $\epsilon/2$ after summation. All mixtures on the finite roster are positive, and compactness gives a minimizer $m$. Write $t_x=q_\alpha(x)/m(x)$ and $h(t)=t f_\epsilon'(t)-f_\epsilon(t)$, with $h'(t)=t f_\epsilon''(t)>0$. Differentiating the product divergence in direction $q_j-m$ gives, for its negative, the derivative $M(\mathbb E_{q_j}g-\mathbb E_m g)$, where
$$
g(x)=\mathbb E_{Y_2,\ldots,Y_M\sim m}\!
 \left[h\!\left(t_x\prod_{i=2}^Mt_{Y_i}\right)\right].
$$
Indeed the product derivative is a sum of identical coordinate derivatives, and the perspective derivative with respect to its second argument is $-h$. Thus $g$ is strictly increasing in the local ratio $t_x$. Necessary first-order conditions, not convexity of the product objective, give $\mathbb E_{q_j}g\le C=\mathbb E_mg$ for all $j$, with equality for every active exponent.

At log mass $z=\log p(x)$ the ratio is proportional to $\exp(\alpha z)/\sum_j a_j\exp(jz)$, where $a_j$ is the weight divided by the normalizer of $q_j$. Its log is strictly concave if several exponents are active. If there is one distinct positive mass, the claim is trivial. With two distinct masses, the mass assigned to the larger class is monotone in $s$; the adjacent mixture can equal $q_\alpha$. With at least three distinct masses the local ratio cannot be constant: log strict concavity rules it out for several active exponents, and a single integer exponent is not $\alpha$.

Suppose exponents $i<j$ are active. Let $G(u)=g(u)-C$ for a mass $u$. Then $\sum_x p(x)^iG(p(x))=\sum_x p(x)^jG(p(x))=0$. There must be a positive part and a negative part, and a single sign change is impossible: subtract the value of $u^{j-i}$ at the crossing, then multiply by $G(u)$ to obtain a strict one-sided sum. By log concavity there are two crossings, negative outside and positive inside. For $i<s<j$, in variable $v=u^{j-i}$ the curve $v^{(s-i)/(j-i)}$ is strictly concave. Its secant through the two crossings is below the curve inside and above outside. The affine part contributes zero to the $u^iG(u)$-weighted sum; the remaining terms are nonnegative everywhere and positive somewhere. Hence $\mathbb E_{q_s}g>C$. An available integer between $i,j$ would contradict first-order optimality, so at most two adjacent exponents can be active.

If all active exponents are below $\alpha$ then the likelihood ratio, and $g$, are strictly increasing in $u$, because the log-ratio derivative is $\alpha$ minus an average of active exponents. Tilting toward a larger available exponent strictly increases its expectation by covariance, a contradiction. The same argument, with signs reversed, applies if all active exponents exceed $\alpha$. The surviving pair must straddle $\alpha$. Uniform convergence of the smooth objective gives the equality for TV; taking $K\to\infty$ and closing the hull uses continuity of finite products in marginal TV.

## Countable support

First fix a finite roster of normalizable powers. Truncate the support and condition every power on that same truncation, which is equivalent to powering the truncated and renormalized base law. All finitely many marginal truncations converge in $L^1$ uniformly over the weight simplex. The product TV difference is bounded by $M$ times the corresponding marginal TV, so the minimum is preserved in the limit. Then take the closure of the admissible integer hull; omit $q_0$ where it is not normalizable. The limit $q_\infty$ remains admissible by closure.

## Reproduction and empirical scope

The code evaluates a projected likelihood-ratio TV integrand at 129 mixing weights, with 16,384 replicates per half and batch size, and subtracts a simultaneous Hoeffding term and an interpolation term. The latter is based on the uniform TV derivative bound $\sqrt{M\max_{w=0,1}\sum_x (q_{k+1}-q_k)^2/r_w}/2$; the Fisher term is convex in $w$. For 48 archived CALM-L contexts in two halves, the resulting 95% simultaneous lower bounds exceed 5% in both halves for 38/48 (M=32) and 44/48 (M=128). Median lower bounds are 8.43% and 22.46%, respectively.

- [Compact joint certificate](archive-certified-gap.json): for M=128 at 131,072 raw draws, simultaneous 95% bounds on the fixed archive are 19.74% below-best-mixture error and 11.21% above exact-or-fallback error, a positive 8.53-point separation. The M=32 certificate does not separate.
- [Recompute](recompute_gap.py) from [TV projection receipts](projected-tv-word48.json) and [fallback counts](fallback-counts.json), without raw data. The original 48-context empirical input is identified by SHA-256 in the receipts, not included. [Projection simulation](grid_product_tv.py) accepts that archive as input. [Finite-law diagnostic](check_product_tv.py) enumerates small product laws; it is not proof.
- This is conditional on archived empirical spectra, not current native-law, wall-clock, or arbitrary-approximation evidence.

Editorial note: this copy restores damaged math markup in the internal source; no change to the argument.
