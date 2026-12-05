# Sharp streaming capacity of a smooth Bernoulli factory on a compact interval

Let \(I=[a,b]\), \(0<a<b<1\), have computable endpoints, and let
\(f:I\to(0,1)\) be effectively \(C^3\): its values and derivatives through
order three are computable on the compact interval, with effective
bounds. The unknown parameter \(p\) is promised to lie in \(I\). An online
factory reads IID \(\operatorname{Bern}(p)\) bits, irrevocably emits an
infinite IID \(\operatorname{Bern}(f(p))\) stream, and must be exact at
**every** \(p\in I\). Let \(N(n)\) be the number of outputs produced with
at most \(n\) paid input bits. Write \(H\) for binary Shannon entropy in
nats and \(d\) for binary KL in the direction displayed, and put
\[
G(p)=\sup_{r\in I,\ r\ne p}\frac{d(f(p)\Vert f(r))}{d(p\Vert r)},
\qquad
C(p)=\frac1{\max\{G(p),\, H(f(p))/H(p)\}}.
\]

**Theorem.** With no independent random source, there is one exact
factory attaining \(N(n)/n\to C(p)\) almost surely and in \(L^1\) at
every \(p\in I\), including the endpoints. Its expected throughput
converges uniformly on \(I\). For any other exact factory and any fixed
\(p\), a quota at any strictly higher rate has exponentially small
delivery probability. With independent fair bits free of charge,
remove the entropy term: the sharp capacity is \(1/G(p)\) for
nonconstant \(f\). A constant \(f\) then needs no paid inputs. The clock
counts source bits, not computation; this result does not control the
mean time to a fixed output quota.

## 1. Converse, including rare very large output counts

Let \(Q_p=\operatorname{Bern}(f(p))\) and \(P_p=\operatorname{Bern}(p)\).
For \(r\) with \(Q_p\ne Q_r\) put \(d_X=d(p\Vert r)\),
\(d_Y=d(f(p)\Vert f(r))\). Pad the first \(n\) raw bits and the eventual
first \(m\) outputs; their log-likelihood ratios of \(p\) versus \(r\)
are \(S_X,S_Y\). No independence between these two words is used.
On the event \(N(n)\ge m\), the first \(m\) outputs are functions of
the \(n\) input bits and the parameter-independent private tape, if
any. Thus for any \(A,B\),
\[
 \Pr_p(N(n)\ge m)
 \le \Pr_p(S_X>A)+\Pr_p(S_Y<B)+e^{A-B}.
\]
Indeed, on the timely event with \(S_X\le A\), changing the raw law
costs at most \(e^A\); under \(r\) the unconditional exact output word
has probability at most \(e^{-B}\) of having \(S_Y\ge B\). Take
\(A=nd_X+\eta m\), \(B=m(d_Y-\eta)\). At any \(c>d_X/d_Y\), choose
\(2\eta<d_Y-d_X/c\). Bounded-increment Hoeffding gives
\(\Pr_p(N(n)\ge m)\le 3e^{-c_1 m}\) for \(m\ge cn\), with \(c_1>0\);
the raw upper tail has exponent proportional to \(m^2/n\ge cm\).
Optimizing over alternative \(r\) gives the \(1/G(p)\) bound.

In the **no-extra-randomness** model, let \(L_X,L_Y\) be the negative
log-probabilities of the same two words under \(p\). There are at most
\(\exp(nH(p)+\eta m)\) raw words with \(L_X\le nH(p)+\eta m\).
Each such word determines at most one \(m\)-output word if timely.
Each output word with \(L_Y\ge m(H(f(p))-\eta)\) has unconditional
probability at most \(\exp[-m(H(f(p))-\eta)]\). Hence
\[
 \Pr_p(N(n)\ge m)
 \le \Pr_p(L_X>nH(p)+\eta m)
   +\Pr_p(L_Y<m(H(f(p))-\eta))
   +\exp(nH(p)-m(H(f(p))-2\eta)).
\]
Exactly the same tail calculation yields \(3e^{-c_2m}\) for
\(m\ge cn\) at any \(c>H(p)/H(f(p))\). Free auxiliary randomness
would invalidate the image-cardinality step, not the KL argument.

For every \(c\) strictly above the appropriate capacity, one of these
bounds applies to **all** \(m\ge cn\). Summing the tail over \(m\)
bounds \(\mathbb E_p N(n)\le cn+1+O(e^{-c_3 n})\), not merely a
typical-output-count bound. Borel–Cantelli and a countable sequence
of \(c\)'s give the almost sure upper rate.

## 2. Finite exact blocks with a quantitative fast branch

For an interior design center \(u\) **of the ambient probability
interval** \((0,1)\) (possibly an endpoint of \(I\)), put \(v=f(u)\).
The ratio defining \(G\) extends continuously to the diagonal of
\(I^2\) by the value \(u(1-u) f'(u)^2/[v(1-v)]\). This follows by
Taylor expansion and holds one-sided at the endpoints. Effective
bounds on the derivatives and the distance of \(I\) and \(f(I)\)
from \(\{0,1\}\) give an effective modulus for the extended ratio
on the compact square. Consequently its maximum in \(r\) is
computable and continuous in \(u\). In particular \(G\) is bounded
away from zero for nonconstant \(f\): each \(u\) has some rival with
a different target. The entropy term is also bounded away from zero.

For a block of \(M\) outputs put
\(\delta=M^{-.01}\), \(R=M^{.06}\), \(L=M^{.08}\).
Let \(\rho(u)=1/C(u)\) without private bits, and \(\rho(u)=G(u)\) in the
nonconstant free-bit case. Using effective numerical bounds, choose
an integer \(n\) with
\(\rho(u)+\delta\le n/M\le \rho(u)+3\delta\) for sufficiently large
\(M\); small \(M\) may simply use the repair mechanism. Thus \(n\asymp M\)
uniformly. A paid pilot choosing \(u\) will be introduced below.

From \(n\) fresh raw bits observe the count \(c\). Set
\[
 S_x=nu(1-u),\quad S_y=Mv(1-v),\quad
 \ell=\frac{u(1-u)f'(u)}{v(1-v)},\quad W=S_x-\ell^2 S_y .
\]
The diagonal KL lower bound ensures \(W\ge c_0\delta M\)
with \(c_0>0\) uniform. Use the bivariate Gaussian with means
\((nu,Mv)\), variances \(S_x,S_y\), and covariance \(\ell S_y\).
Its forward conditional variance is \(V=S_y W/S_x\ge c'_0\delta M\);
the forward regression coefficient \(\ell S_y/S_x\) is uniformly
bounded. If \(|c-nu|\le R\sqrt M\), sample from its forward
conditional normal and round to the nearest integer \(y\). Retain it only if
\(0\le y\le M\) and \(|y-Mv|\le R\sqrt M\). Otherwise abstain. Use
rational threshold approximations with \(O(1)\) error so acceptance
of discrete window endpoints is decidable. Denote this substochastic
count kernel by \(K(c,y)\). For the true parameter \(p\), set
\[
 F_p(y)=\sum_c\operatorname{Bin}(n,p)(c)K(c,y),
 \qquad Q_p^M(y)=\operatorname{Bin}(M,f(p))(y).
\]

**Simultaneous multiplicative domination.** Write \(z=c-nu-\ell(y-Mv)\)
and \(\phi_W\) for the centered normal density of variance \(W\).
Uniformly on the two windows, Stirling's formula for the binomial
and the rounding cell of width one give
\[
 \frac{\operatorname{Bin}(n,u)(c)K(c,y)}{Q_u^M(y)}
 \le (1+O(\varepsilon_M))\phi_W(z),\qquad
 \varepsilon_M=O\!\left(\frac{1+R^3}{\sqrt M}
                          +\frac{R+1}{\sqrt M\,\delta}\right).
\]
For the rounding bound, the quadratic exponent varies across a cell
by at most \(O((R\sqrt M+1)/(\delta M))\), because both count
deviations and the forward conditional mean shift are \(O(R\sqrt M)\).
The reversed conditional Gaussian has mean shift \(\ell(y-Mv)\),
giving the density above. Killed cells only decrease the left side.

Write \(p=u_\theta=\operatorname{logit}^{-1}(\operatorname{logit}u+\theta)\),
\(\lambda=\lambda_u(\theta)=\operatorname{logit}f(p)-\operatorname{logit}v\),
and \(A_x(t)=\log(1-x+xe^t)-xt\). The likelihood change in the
last ratio is exactly
\[
 \exp\{\theta z+(\ell\theta-\lambda)(y-Mv)-S(\theta)\},\quad
 S(\theta)=nA_u(\theta)-MA_v(\lambda)\ge\delta M A_u(\theta),
\]
because the centered cumulants are the respective forward-direction
KL divergences \(d(u\Vert p)\) and \(d(v\Vert f(p))\). On
\(|\theta|\le L/\sqrt M\), \(\lambda=\ell\theta+O(\theta^2)\) and
\(S(\theta)=W\theta^2/2+O(L^3/\sqrt M)\), uniformly including endpoints.
The extra output term is \(O(RL^2/\sqrt M)\). Extend the \(c\)-sum
to the entire integer lattice and complete the square in
\(\phi_W(z)e^{\theta z-W\theta^2/2}\). Poisson summation gives a
periodized Gaussian at most \(1+2\sum_{j\ge1}e^{-2\pi^2Wj^2}\),
uniformly in the shift. Consequently the sum is at most
\(1+O(M^{-.26})\).

For \(|\theta|>L/\sqrt M\), the compact domain gives
\(A_u(\theta)\ge c_4\theta^2\) and \(|\lambda|\le c_5|\theta|\).
The exponent on every retained pair is at most
\(O(R\sqrt M|\theta|)-c_4\delta M\theta^2\), nonpositive for
large \(M\) since \(\delta L/R=M^{.01}\). The untilted sum applies.
Thus
\[
 \sup_{u,p\in I,\;0\le y\le M} F_p(y)/Q_p^M(y)
 \le 1+O(M^{-.26}).
\]
This is a multiplicative bound on every count, not an additive
normal-approximation error; it applies even when the true \(p\) is
far from the pilot center.

**Exact repair.** For each fixed \(u,M\), compute an upper bound
\(B_M\) to within \(\delta\) of
\(\max\{1,\max_{p\in I,y}F_p(y)/Q_p^M(y)\}\).
The finite sums are effectively continuous and their denominators
strictly positive on known compact \(I\), so effective compact
maximization suffices; no practical cost bound is assumed. Thin the
fast result by \(\kappa=(1-\delta)/B_M\), so its submass is \(\kappa F_p\),
with \(\kappa F_p(y)\le(1-\delta)Q_p^M(y)\) everywhere.
Upon abstention, propose an independent count of \(M\) exact
\(f(p)\)-coins and accept the proposed count \(y\) with probability
\([1-\kappa F_p(y)/Q_p^M(y)]/2\). Retry on rejection. Acceptance at
every \(y\) is between \(\delta/2\) and \(1/2\); the repair conditional
law is proportional to \(Q_p^M-\kappa F_p\). The total eventual
count law is exactly \(Q_p^M\). Uniformly permute the reported count
into its ordered word, so the entire block is IID, conditionally
on any fixed pilot, not conditionally on being fast.

For completeness, all scalar coins just required are effectively
continuous functions \(h\) of \(p\) with values bounded inside
\((0,1)\) on \(I\); extend to \([0,1]\) by evaluating at the projection
onto \(I\). An elementary exact factory uses geometric mixtures of
Bernstein polynomials. Put \(h_0=h\) and choose a Bernstein polynomial
\(P_j\) of \(h_{j-1}\) with uniform approximation error at most
\(\epsilon 2^{-j-2}\), where \(h_0\in[\epsilon,1-\epsilon]\).
Set \(h_j=2h_{j-1}-P_j\). All \(h_j\) remain in
\([\epsilon/2,1-\epsilon/2]\) because their differences sum to less
than \(\epsilon/2\). Effective Bernstein convergence chooses a finite
degree at every step, and
\(h=\sum_{j\ge1}2^{-j}P_j\). Choose \(j\) with probability \(2^{-j}\);
draw that polynomial's binomial number of raw bits and toss a coin
with the corresponding computable coefficient. All parameter-independent
coin draws can use a fair tape; binary interval sampling is exact
and terminates almost surely. This construction makes no finite-mean
claim. The continuous bounded-away factory principle is also in
[Nacu–Peres, Theorem 26](https://arxiv.org/pdf/math/0309222#page=21).

## 3. Paying for adaptation and all randomness

Use \(s=\lceil M^{.90}\rceil\) fresh raw pilot bits and project their
empirical mean onto \(I\) for \(u\). Projection cannot enlarge the
error at any actual \(p\in I\), including either endpoint. Uniformly
in \(p\), the event \(|u-p|>c_6R/\sqrt M\) has probability
\(O(e^{-c_7 M^{.02}})\) for any fixed \(c_6>0\). For a sufficiently
small \(c_6\), conditional on the good pilot, binomial containment
and the conditional Gaussian window both fail with probability
\(O(e^{-c_8R^2})\): their centered means are shifted by a suitable
small fraction of \(R\sqrt M\) and their variances are \(O(M)\).
Thinning costs \(1-\kappa=O(\delta)\). Therefore, with private fair
bits, failure to finish after \(s+n\) paid bits is \(O(M^{-.01})\)
uniformly. Also \((s+n)/M-\rho(p)\to0\) in probability uniformly by
continuity of \(\rho\).

Without private bits, use the rank of the \(n\) raw bits within
their count type. Conditional on \(c\) and the pilot it is uniform
in \(\{0,\ldots,J_c-1\}\), \(J_c=\binom nc\). Partition this range
into dyadic blocks using the binary expansion of \(J_c\);
conditional on its block, the rank offset gives \(B\) IID fair bits
when the block size is \(2^B\). The probability that
\(B<\lfloor\log_2 J_c\rfloor-k\) is at most \(2^{1-k}\).
If these bits run out, append fair bits from fresh draws by
von Neumann extraction (for \(p\in I\) it always terminates almost
surely). Conditional on \(c\) and the block, the resulting infinite
tape is fair, preserving the exact kernel and shuffle. Independent
raw coins and fair bits during repair can likewise be fulfilled from
fresh rows on request; each extraction starts after the previous
finite stopping time. No resource independent of the raw stream is
needed.

At the fast clock, a single binary interval draw over the \(M+1\)
counts plus abstention implements the entire thinned kernel; the
uniform permutation uses another draw over \(\binom M y\) possibilities.
For \(J'\) categories, failure of \(b'\) fair bits to identify a single
sampling interval has probability at most \(2J'2^{-b'}\). This bound
holds also with effectively approximated endpoints, for example
by allowing a constant factor enlargement of the ambiguous boundary
neighborhoods. On the two count windows, Stirling gives, in bits,
\[
 \log_2 J_c=nH_2(u)+O(R\sqrt M+\log M),\qquad
 \log_2\binom M y=MH_2(v)+O(R\sqrt M+\log M).
\]
By construction \(nH_2(u)-MH_2(v)\ge\delta MH_2(u)\), so this
linear-in-\(\delta M\) margin dominates **all** window and logarithmic
losses even when \(G(u)=H(v)/H(u)\), or when the entropy bound is
the strictly active constraint. Allocate a fixed small fraction of
\(\delta M\min_I H_2\) to each interval-draw overhead and to the
dyadic-block deficit. The probability of a shortage on the typical windows is \(O(e^{-c_9\delta M})\). The shuffle uses fresh suffix bits of the underlying fair tape
after the first draw. Overall, the no-private-bits block has the same
uniform \(O(M^{-.01})\) probability of not finishing after \(s+n\)
paid rows.

## 4. One exact stream, not a fresh family at each horizon

Run exact blocks \(M_j=j^{201}\) on successive fresh raw rows, with
fresh private tapes if enabled, and release each block only when
complete. The IID raw tail after the full block stopping time is
independent of the preceding history. Every block's eventual word
has the correct law given the past; the concatenation is IID
under every \(p\). This is unconditional in the delivery clock.

The probabilities \(O(M_j^{-.01})\) are summable, so almost surely
all but finitely many blocks cost exactly their pilot plus \(n\)
fast rows. Each expensive early block terminates almost surely and
contributes finite total overhead on that trajectory. Pilots converge
almost surely by Hoeffding and Borel–Cantelli; hence the fast cost
per output tends to \(\rho(p)\). For \(B_j=\sum_{i\le j} M_i\) and
\(S_j\) the cumulative paid clock, \(S_j/B_j\to\rho(p)\)
almost surely by weighted averaging. Also \(B_j/B_{j-1}\to1\).
Squeezing between adjacent completions gives \(N(n)/n\to1/\rho(p)\)
almost surely. The converse bounds the mean from above, and Fatou
bounds it from below by the almost sure limit; nonnegativity then
gives \(L^1\) convergence.

For uniform expected throughput, the summable late-block error bounds
and the pilot concentration are uniform in \(p\). Any fixed finite
group of early blocks has uniformly tight completion time on \(I\):
each fixed-clock completion probability is a continuous function
of \(p\) (average over the finite raw word and any private tape);
these probabilities increase pointwise to one on the compact
interval, hence uniformly. The same squeezing proves convergence
in probability uniformly. For uniformly large output quotas, the
entropy converse has constants uniform in \(p\) (finite compact
ranges of \(p,f(p)\), with positive minimum output entropy). In the
free-bit nonconstant case, each \(p\) has a fixed rival with
positive output divergence, still positive on a neighborhood;
a finite subcover gives a uniform large-quota KL tail. Both yield
uniform integrability of \(N(n)/n\), so the convergence of its
expectations is uniform as stated.

## Scope and the original entropy question

[Nacu–Peres, §8 Question 2](https://arxiv.org/pdf/math/0309222#page=22)
defines rate as \(\lim_n\mathbb E_pN(n)/n\), **not** the reciprocal of
the expected time to a fixed number of outputs. For the smooth compact
class above, its entropy rate is attainable pointwise exactly when
\(G(p)\le H(f(p))/H(p)\); uniform entropy-rate attainability over \(I\)
holds exactly when this inequality holds throughout \(I\).

In their example \(f(p)=p^2\), \(G(p)=d(p^2\Vert b^2)/d(p\Vert b)\)
for \(p<b=\max I\), continuously extended at \(b\).
Indeed, the derivative ratio of the two divergences with respect to
the rival \(r\) is \(2(r+p)/(1+r)\), increasing in \(r\); their ratio
is a weighted average of it between \(p\) and \(r\) with positive
weights \(|r-p|/[r(1-r)]\). This KL term strictly dominates the
entropy term throughout \((0,1)\): its diagonal lower bound is
\(4p/(1+p)\) and
\[
4pH(p)-(1+p)H(p^2)
=(1-p)\left[2p^2\log(1/p)+(1+p)^2\log(1+p)+(1-p)^2\log(1-p)\right]>0.
\]
The sum of the last two terms is zero at zero and has positive
derivative on \((0,1)\). Thus their example's exact compact-interval
capacity is \(d(p\Vert b)/d(p^2\Vert b^2)\), with value
\((1+b)/(4b)\) at \(p=b\), even with no independent randomness.
At \(p=1/2\) in the interval, the
diagonal lower bound on \(G\) is \(4/3\), giving capacity at most
\(3/4\) despite entropy rate \(H(1/2)/H(1/4)\approx1.233\).
This shows why the entropy bound alone does not give the general rate,
even with free private bits.

Smoothness is not merely a computational convenience. At an interior
cusp \(f(p)=v+A|p-p_0|\) with \(A>0\) and target in \((0,1)\),
the pairwise KL ratio at \(p_0\) is finite. Nevertheless no finite
\(\rho>0\) gives near-unit delivery at raw budget \(\lfloor\rho M\rfloor\).
Otherwise raw contiguity transfers near-unit delivery to each
\(p=p_0+h/\sqrt M\). The probability of the timely event with target
count at least \(Mv\) then tends to
\(\Phi(A|h|/\sqrt{v(1-v)})\) by exact eventual output and the binomial
CLT. Under \(p_0\), pass to a subsequential joint limit \((L,B)\)
of the standardized raw score and the indicator of that event.
Here \(L\) is standard normal and \(B\in\{0,1\}\).
The raw likelihood expansion and bounded second moments at fixed
\(h\) give the alternative limit
\(\mathbb E[B\exp(thL-t^2h^2/2)]\) for
\(t=\sqrt{\rho/[p_0(1-p_0)]}\). It is analytic in \(h\) by Gaussian
exponential moments, a contradiction at zero. This is a failure of
near-unit fixed-rate delivery, not a zero-expected-throughput claim.

The theorem is not a claim for arbitrary continuous \(f\), for
unknown compact domains, or for categorical parameters on the boundary
of a general multidimensional domain. It does not assert that
clock-conditioned outputs are IID, that inverse mean latency attains
the same constant, or that the finite tables and repair are
computationally practical. No literature priority or GPU performance
claim is made here.
