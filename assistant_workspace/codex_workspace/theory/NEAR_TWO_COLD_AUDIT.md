# Near-square crossover: independent internal audit and a support-oblivious leading upper bound

**Scope, 2026-12-05.** I checked the rounding/acceptance, support-oblivious pilot, lower bound and cost in [the original construction](NEAR_TWO_PROOF_DRAFT.md), SHA-256 `82394d5688ff378e2bfe622ffc4b649fd7dc1a6a124cdf35575e197fe0e93807`. Sections 1–2 and the fixed-scale identities in §3 are an independent internal mathematical check, not an external review or Lean certificate. **§4–5 are a new derivation by this auditor: not reviewed by a second person.** The prior native CALM measurements do not test this algorithm.

## 1. What is actually proved

Let an algorithm for a computable $0<d<1$ be almost surely terminating and exact for $q_{2-d}(i)=p_i^{2-d}/Z_{2-d}$ on **every** unknown countable law, receiving only independent labels and free independent random bits. Charge every raw label, including pilots, rejections and candidate draws. At $p=U_K$ ($K\ge2$), the minimum expected cost, understood as an infimum, satisfies

$$\operatorname{OPT}(2-d,K)\asymp\sqrt K+dK,$$

with absolute constants and an attaining-order sampler that does not know $K$. This identifies the crossover $d\asymp K^{-1/2}$ and gives $\operatorname{OPT}/K\to0$ along *every* $K\to\infty,d\to0$. It does not say the fixed-$K$ optimum tends to zero, or determine its pointwise continuity at $d=0$. If uniformity is promised to the algorithm, one raw label solves the problem; that is a different model. Nonuniform expected running time need not be finite.

**Upper bound check.** Augment the law by a private sentinel of unnormalized mass $B^{-1/2}$, $B\ge1$, and draw from its exact square. Real $i$ and sentinel have relative masses $p_i^2$ and $1/B$. The real and sentinel branches in the original construction produce the respective unnormalized masses

$$dB^{-d}p_i^2\int_0^B t^{d-1}e^{-p_i t}\,dt,\qquad dB^{-d}p_i^2\int_B^\infty t^{d-1}e^{-p_i t}\,dt.$$

Their sum is proportional to $p_i^{2-d}$, with positive total. The argument always uses a *fresh* marked rate-one Poisson stream and fresh private random bits. An exponential time beyond a cutoff is free; its as-yet-undrawn label is not charged. With $z=B/K$ the acceptance probability is $\Gamma(1+d)z^{1-d}/(1+z)$. Square proposal cost is $O(\sqrt K)$: the underlying collision scale of the augmented law is at most a universal multiple of the uniform collision scale. The leave-out double/triple construction in the draft suffices without assuming knowledge of $K$. For fixed $B$, a bound on expected raw labels is
$$C\sqrt K(1+z+z^{-1})+CdK(1+z^2+z^{-1}).$$
This follows by charging the real branch $\le dB/(1+d)$ and the sentinel branch $\le d(K+1)$ conditional on branch selection, including the sentinel's probability-$d$ coin. In the original pilot $B=\max(J_1,J_2)^2$ for independent first-birthday times, $\Pr(z\le u)\le u^2/4$ for small $u$ and $\Pr(z>u)\le Ce^{-cu}$ for large $u$. Thus both required moments of $z$ are bounded; pilots cost $O(\sqrt K)$. Conditional on any pilot realization the future accepted law is unchanged, so randomizing $B$ does not introduce output bias.

## 2. Lower bound without interchanging a derivative and a stochastic stopping time

For a finite-support law with positive masses, let $Y$ be the output, $N_i$ the number of observations of $i$ by stopping, and $T$ the total number of draws. Whenever $Y=i$, $N_i\ge2$ almost surely: if any finite label transcript ending at $i$ used zero or one copy, shrinking $p_i$ while keeping all other relative masses fixed would assign its positive private stopping event probability of order at least $p_i^j$ for $j<2-d$, contradicting $q_{2-d}(i)=O(p_i^{2-d})$. The countability of finite transcripts lets us isolate one such positive event. Hence $E_{U_K}T\ge E J=\Omega(\sqrt K)$.

To recover the coefficient of $dK$, write $\alpha=2-d$, fix $i$, and tilt $p_i$ by $e^t$, renormalizing all masses, to obtain $p^{(t)}$. Suppose $E_pT<\infty$, since otherwise the lower bound is immediate. On a stopped transcript the likelihood ratio is $e^{tN_i}/[1+p_i(e^t-1)]^T$. Exactness for the tilted law and Jensen's inequality give
$$\log\frac{q_i(p^{(t)})}{q_i(p)}
\;\ge\; tE_p[N_i\mid Y=i]-\log(1+p_i(e^t-1))E_p[T\mid Y=i].$$
Both sides are differentiable at zero and equal there, so their linear terms agree (use both signs of $t$). Since the left derivative is $\alpha(1-q_i)$,
$$p_iE_p[T\mid Y=i]=E_p[N_i\mid Y=i]-\alpha(1-q_i)\ge d+\alpha q_i.$$
At $U_K$ this is $E T\ge dK+\alpha$. Together the two lower bounds match the upper rate. The transcript witness extends the integer observation in [ICLR submission #31517](https://openreview.net/forum?id=KegWkHURAG); do not claim the integer collision argument as new.

## 3. Fixed-scale soft split: cost that needs tuning

Set $h(t)=t^{d-1}$, $c=B^{d-1}$, $h_s=\min(c,h)$, $h_r=h-h_s$, $H_r=\int h_r=(1-d)B^d/d$. Augment the law so the square selection odds for sentinel vs real $i$ are $\eta:p_i^2$, $\eta=c/H_r=d/[(1-d)B]$. In the real arm sample $t$ from $h_r/H_r$ and accept on no match before $t$. In the sentinel arm draw $i\sim p$ and an independent cutoff $H$ with survival $h_s/c$; accept on the first match by $H$. For either arm simulate marked Poisson arrivals, stopping early. Adding the arm masses again produces $p_i^2\int_0^\infty e^{-p_it}h(t)\,dt/H_r$ before proposal normalization. Thus for any positive fixed scale it is universally exact; independent pilots are allowed.

At uniformity $z=B/K$ and the success probability per round is
$$s_d(z)=\frac{\Gamma(1+d)z^{1-d}}{(1-d)z+d}.$$
The expected **gate-only** labels per *accepted* output, divided by $dK$, are
$$G_d(z)=\frac{1}{\Gamma(1+d)}\left[
\int_0^z(1-e^{-x})(x^{d-1}-z^{d-1})\,dx+
\int_0^\infty e^{-x}\min(x^{d-1},z^{d-1})\,dx\right].$$
For a fixed real cutoff $t$ the expected number of paid arrivals through first match or cutoff is $K(1-e^{-t/K})$. In the sentinel arm average this over the survivor of $H$; add one paid candidate separately. These facts yield the integrals after dividing by $s_d$. As $d\downarrow0$, $G_d(z)\to F(z)$ locally uniformly on $z>0$, by dominated convergence on any compact scale interval (near zero the real integrand has its factor $1-e^{-x}$). Here
$$F(z)=\operatorname{Ein}(z)+E_1(z)-1+2(1-e^{-z})/z,$$
where $\operatorname{Ein}(z)=\int_0^z(1-e^{-v})\,dv/v$ and $E_1(z)=\int_z^\infty e^{-v}\,dv/v$. Indeed $F'(z)=[z-2(1-e^{-z})]/z^2$. Its unique positive minimizer is $b_*=1.59362426004\ldots$ and $F(b_*)=1.21746058157\ldots$. This is an upper coefficient for universal samplers, not a matching lower coefficient.

## 4. New: tune $B$ without knowing $K$ and without losing 1.217461

**Claim (new, not second-reviewed).** There is a single $K$-oblivious, universally exact construction whose expected cost is $O(\sqrt K+dK)$ on $U_K$ for all $0<d<1$, and along every sequence $d\to0$, $K\to\infty$, $d\sqrt K\to\infty$ satisfies
$$\limsup \frac{E_{U_K}T}{dK}\le1.217460582.$$
If a rational approximation to $d$ of error at most $1/16$ exceeds $3/8$, use the hard-split construction above; otherwise use the soft construction below. This keeps $d<1/2$ when the soft bound is used, selects it for all sufficiently small $d$, and avoids deciding equality of arbitrary computable reals.

1. Draw one first-birthday time $J_0$. Compute a rational $a$ within $1/4$ of $\sqrt{1+dJ_0}$ and set $n=4\lceil a\rceil$ (the initial pilot's count determines **only** $n$). This rounded rational version has the same bounds as rounding the square root itself while remaining computable even on an exact integer boundary.
2. On fresh independent blocks, draw $n$ more first-birthday times $J_i$; set $Y_i=J_i(J_i-1)/2$, $\widehat K=n^{-1}\sum_iY_i$, and $B=b_*\widehat K$.
3. Freeze $B$ for all fresh soft-split retry rounds. All pilots and attempts count. Even off uniformity the pilot ends a.s.: every probability law on a countable alphabet has atoms of positive mass and repeated independent samples eventually collide a.s. $B\ge b_*>1$.

**Concentration with tails strong enough to price the lottery.** At $U_K$,
$$j\Pr(J>j)=K[\Pr(J>j)-\Pr(J>j+1)],\qquad E\tbinom J2=\sum_{j\ge1}j\Pr(J>j)=K.$$
The birthday upper tail gives $E[(Y/K)^2]\le C$; the union bound on the last admissible integer $j$ such that $\binom j2\le uK$ gives $\Pr(Y/K\le u)\le u$. Hence the mean $V$ of four independent $Y_i/K$ satisfies $\Pr(V\le u)\le(4u)^4$ for small $u$ and $E[V^{-2}]\le C$. Since $n$ is a multiple of four independent of the later blocks, Jensen over groups for $x^{-2}$ and over individual terms for $x^2$ gives
$$\sup_{d,K}E[(\widehat K/K)^{-2}+(\widehat K/K)^2]<\infty.$$
If $D=d\sqrt K\to\infty$, the union bound also gives $\Pr(dJ_0\le a)\le C a^2/D^2$ for any fixed $a>0$ (with rounding). Thus $n\to\infty$ in probability; by its independence of $Y_i$, $E[(\widehat K/K-1)^2]\le C E[1/n]\to0$.

**The scale is not free; all overheads are lower order in this regime.** By Jensen, $E n\le C(1+\sqrt D)$, so all pilots combined cost $O(\sqrt K(1+\sqrt D))=o(dK)$ when $D\to\infty$. Uniformly in $D$ this is $O(\sqrt K+dK)$. For $d\le1/2$, $B\ge1$ means $\eta\le1$. On $U_K$ each fresh square proposal costs $O(\sqrt K)$ uniformly in $B$, while each sentinel attempt uses at most one extra candidate. Conditional on $B$, charge both through success by multiplying their expected per-attempt costs by $1/s_d(z)$ (fresh attempts; no independence between cost and success within an attempt is required). Now
$$s_d(z)^{-1}\le C(1+\sqrt z+z^{-1}).$$
The moment bounds above give an unconditional overhead $O(\sqrt K)$, also $o(dK)$.

Finally, the two nonnegative integrals imply
$$0\le G_d(z)\le C(1+\sqrt z+|\log z|),\quad 0<d\le1/2.$$
For $z\ge1$, bound the real integral above $1$ by $\int_1^z x^{-1/2}dx$ and the sentinel integral by one. For $z\le1$, bound the real integral by one and split the sentinel integral at $z,1$, bounded by $1+|\log z|+1$. The moment bounds preclude loss of uniform integrability (the square of this envelope is bounded in expectation). Since $z=b_*\widehat K/K\to b_*$ in probability, local uniform convergence of $G_d$ gives $E G_d(z)\to F(b_*)$. Add the overheads above. The same envelope provides the uniform big-O guarantee away from the limit.

## 5. Interpretation, checkable predictions, and remaining gap

- Coefficient bracket on the fractional-dominated side: **1 (universal lower) versus 1.217461 (support-free upper)** as $d\to0$, $d\sqrt K\to\infty$. We do **not** prove coefficient one, $dK+O(\sqrt K)$, a $21.75\%$ speedup, uniform finite-$K$ ratios, or a rate of attack on general nonuniform laws. The pilot overhead is $o(dK)$ here, *not* in general $O(\sqrt K)$.
- A numerical check of the soft-split *gate integral* at $b_*$ gives $G_{0.1}=1.21135314$, $G_{0.01}=1.21705977$, $G_{0.001}=1.21742264$. These exclude candidate, square and pilot cost; they are not Monte Carlo or wall-clock evidence. Reproduce the limit with `python3 -c 'from math import expm1;from scipy.integrate import quad;from scipy.optimize import brentq;from scipy.special import exp1;b=brentq(lambda x:x+2*expm1(-x),1,2);print(b,quad(lambda x:-expm1(-x)/x,0,b)[0]+exp1(b)-1-2*expm1(-b)/b)'`.
- The original numeric source `near-two-sentinel/check_sentinel.py` already tests the **hard** gate with paid birthdays ($K=64,256,1024$, 400 trials per setting); it is **not** evidence for the new soft-gate pilot. Example: $K=1024,d=.01$ costs 274.34 raw draws on average, versus 205.36 with $B=K$. A paper figure should preregister strata on both sides of $d\sqrt K=1$, report paired/independent-seed uncertainty, all charged work, and counts for incomplete runs. Include asymmetric nonuniform controls: equality of output frequencies on $U_K$ alone cannot test exactness.
- **Comparator separation.** At $\alpha=2-d<2$ compare to direct CALM/Mendo ($K+K^{1-d}$ at $U_K$), not a claimed ICLR §8 implementation below its supported range. Use exact unpowered/temperature-free partners with common protocols where needed. The benchmark is an original below-square crossover theorem, complementing, not rejecting, the ICLR fixed-integer collision bound. The previously held-out CALM-L $\alpha=2.75$ single-output wall-clock estimate belongs to the *different* Image sampler; do not attribute it to the sentinel theorem, to independent batches, or to beating the strongest approximation.
