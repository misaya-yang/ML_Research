# From a mean lower bound to a strong converse for delivering an entire exact group

**Result.** Fix an unknown IID categorical source $p$, $q_i=p_i^\alpha/Z_\alpha(p)$, and require the eventual *ordered* output $Y\sim q^{\otimes M}$ at every locally and globally tilted source used below. Let $T$ count raw categorical draws. Below the input-specific KL throughput threshold $\Gamma(p)$ in (3), every universally exact algorithm has **exponentially small** probability of delivery by $n=\rho M$, **even conditional on any given eventual output tuple**. This is not just a mean lower bound and assumes no integrability of $T$. It is a lower bound on required input, not an achievability theorem. Timed-out groups are not asserted to be unbiased.

## 1. Multiplicity and information in one finite-cap bound

For any bounded real score $g$ let $A_p(g)=\log\sum_i p_i e^{g_i}$, and tilt $p^g_i=p_i e^{g_i-A_p(g)}$. Its escort is $q^g_i=q_i e^{\alpha g_i-A_q(\alpha g)}$. Fix finitely many bounded $g_j$ and weights $w_j>0$ totaling one, with mean score $h_i=\sum_jw_j g_{j,i}\ge0$. For any output word $y$, write $m_i$ for its counts and $r_i=\lceil\alpha m_i\rceil-\alpha m_i$. Then
\[
 \Pr_p(T\le n\mid Y=y)
 \le \min\!\left\{1,\exp\!\left[n\sum_jw_j A_p(g_j)
 -M\sum_jw_j A_q(\alpha g_j)-\sum_i r_i h_i\right]\right\}. \tag{1}
\]
The residual sum is finite even for countable source support.

**Proof.** Pre-generate the first $n$ source draws and unused private coins. For $E=\{T\le n,Y=y\}\$, writing $L_j=\exp(\sum_{u\le n} g_j(X_u)-nA_p(g_j))$, we have $E_p[1_E L_j]=P_{p^{g_j}}(E)\le q^{\otimes M}(y)\exp(\alpha\sum_i m_i g_{j,i}-MA_q(\alpha g_j))$. On $E$ every raw label count is at least $\lceil\alpha m_i\rceil$: vary that one source mass toward zero with complement proportions fixed; a positive-mass finite path with fewer occurrences would scale more slowly than the target event. See finite-path lemma (internal prerequisite: `JOINT_DEADLINE_CONVERSE.md`). This part requires validity under those one-label tilts, not merely under the finite comparison family. Hence on $E$, $\prod_j L_j^{w_j}\ge\exp(\sum_i\lceil\alpha m_i\rceil h_i-n\sum_jw_j A_p(g_j))$. Apply Hölder to $E_p[1_E\prod L_j^{w_j}]\le\prod E_p[1_E L_j]^{w_j}$, cancel the $\alpha m_i h_i$ terms and divide by $q^{\otimes M}(y)>0$. If $h=0$, no multiplicity step or perturbations toward absent symbols are needed.

One nonnegative score gives precisely the existing residue tilt (internal prerequisite: `JOINT_DEADLINE_CONVERSE.md`); the centered symmetric two-score case with $M=1$ already appears in [conditional information §3](../../../../Claude_worksapce/theory_extension_20261204/CONDITIONAL_INFORMATION.md). The combined expression, output-uniform product strong converse and optimal threshold **within the centered Hölder family** are the added statements. No claim of priority for Hölder, binary experiment comparison, or statistical deficiencies.

## 2. Exact rate threshold of all centered tilt certificates

For bounded equivalent alternatives, put
\[
 \Gamma(p)=\sup_{g:\,D(p\Vert p^g)>0}
  \frac{D(q\Vert q^g)}{D(p\Vert p^g)}. \tag{2}
\]
For finite full support this allows every alternative in the open simplex. Whenever $0\le\rho<\Gamma(p)$ there is some $c(p,\alpha,\rho)>0$, independent of $M,y$ and the algorithm, with
\[
 \Pr_p(T\le\lfloor\rho M\rfloor\mid Y=y)\le e^{-c M}
 \quad\text{for all }M\ge1,\ y\text{ of positive mass}. \tag{3}
\]
Take the same bound unconditionally. No uniform lower cost threshold over an unknown finite set of calibration laws is silently assumed: the intermediate sources in the following two-sided tilt must actually be admissible.

**Proof of sharpness of this certificate.** Constrain $h=0$. Then $a=\sum_jw_j A_p(g_j)=\sum_jw_j D(p\Vert p^{g_j})$, and $b=\sum_jw_j A_q(\alpha g_j)=\sum_jw_j D(q\Vert q^{g_j})$. Thus $b/a\le\Gamma(p)$ whenever (a>0). Conversely fix any $g$ in (2) and use the two scores $g,-\eta g$ with respective weights $\eta/(1+\eta),1/(1+\eta)$. Their weighted mean is zero. Boundedness gives $A_p(-\eta g)=-\eta E_pg+O(\eta^2)$ and likewise for $A_q(-\alpha\eta g)$. Therefore $b/a\to D(q\Vert q^g)/D(p\Vert p^g)$ as $\eta\downarrow0$. For each strictly lower rate choose a **fixed positive** $\eta$ with $b-\rho a>0$, then (1) gives (3) with $c=b-\rho a$. Zero exponent at the threshold says nothing about actual delivery there; equality with an optimal achievable global simulation rate is not claimed.

Small tilts already require $\Gamma(p)\ge\rho_F=\alpha^2\sup_f\mathrm{Var}_q(f)/\mathrm{Var}_p(f)$. Distant tilts can be strictly stronger than both this local Fisher certificate and the first-order supply constraint $\alpha\sup_i q_i/p_i$.

## 3. Three numerical certificates

All are finite-dimensional exact-model examples, not measurements from CALM. Bounds apply to **each** eventual output word, not just to a typical subset.

* **Uniform two labels.** Here $q=p=(1/2,1/2)$, so there is no rare-mass tail at these budgets. Two symmetric scores give $P(T\le n\mid Y=y)\le\cosh(u)^n/\cosh(\alpha u)^M$. At $\alpha=1.5,M=128,n=230,u=1$ this is $5.9665842\cdot10^{-5}$. The universal algorithm cannot assume the seemingly trivial uniform input is known.
* **Nonuniform binary; genuinely global.** $p=(4/5,1/5),\ q=(8/9,1/9),\alpha=3/2$. Compare the swapped $p'=(1/5,4/5)$. Then the KL ratio is $35/18=1.94444\ldots$, strictly above both $\rho_F=25/18=1.38889\ldots$ and $\alpha\max_i q_i/p_i=5/3$. Thus every rate from (5/3) to (35/18) (upper endpoint excluded) still gives exponentially vanishing delivery, which neither of these other two rates distinguishes. Explicitly use $g=(-\log16,0),\eta=1/4$ in (1) with $M=128,n=224$; the probability is at most **0.092952**.
* **One head, 4,096 weak labels.** Let head mass $p_h=.1$, remaining mass uniform; $\alpha=1.5$ gives $q_h=64/91$. Varying the head mass to zero gives $\Gamma\ge\alpha q_h/p_h=10.54945\ldots$; here the asymptotic rate bound also follows from head multiplicity. But the Fisher threshold is only $5.21676\ldots$: by the between/within decomposition it is $\alpha^2\max\{q_h(1-q_h)/(p_h(1-p_h)),(1-q_h)/(1-p_h)\}$. With head-indicator tilt scores (+.5163,-100) and zero-centered weights, (1) gives per-output deadline probability at most **0.00007039** at $n=8M,M=128$. For fixed head and increasing tail support, $q_h\to1$; $\rho_F\to0$ whereas the exact global bound stays at least $\alpha/p_h+o(1)$. If an independently established local approximate-conversion theorem attains the Fisher threshold, this demonstrates a genuine exact-uniform vs **local asymptotic approximate** difference; no finite-sample approximate guarantee, unknown-global-source adaptive upper bound, or varying-dimension LAN follows from this note.

Recompute all three with the Python standard library:
```python
from math import exp, log, cosh
a, M = 1.5, 128
print(cosh(1)**230 / cosh(a)**M)
def A(p, t):
    return log(1-p + p*exp(t))
def bound(p, q, n, s, t, w):
    return exp(n*(w*A(p,s)+(1-w)*A(p,t)) -
               M*(w*A(q,a*s)+(1-w)*A(q,a*t)))
print(bound(.8, 8/9, 224, -log(16), log(16)/4, .2))
print(bound(.1, 64/91, 8*M, .5163, -100, 100/100.5163))
```

## 4. Interpretation

The bound tests a **globally valid exact** sampler even at an apparently easy individual source. An input-restricted alternative, confidence-limited approximate policy, or source-specific known $p$ faces a different problem. Physical billing with discarded invalid rows, caching and wall time are not substituted in (1): without further assumptions a physical draw cap is at most as generous as as many valid oracle draws, so using that cap only gives a conservative necessary condition. The registered Lazy native regime $65,536/128=512$ is not explained by these examples; do not infer an intrinsic barrier at the native budget or an improvement in GPU time. Even a tiny upper bound on exact delivery does not exhibit a correct approximate algorithm.

## 5. General streaming corollary (unconditional; no escort identity needed)

This compares two admissible fully supported finite-alphabet input laws $P,P'$ whose eventual IID output laws are $Q,Q'$. Let $T_M$ be the first time the stream has irrevocably emitted its first $M$ labels and $N(n)$ the number it has emitted by $n$. The algorithm's auxiliary coins, if any, have the same law in both experiments. Set $I=D(P\Vert P')>0$ and $J=D(Q\Vert Q')>0$. For padded raw and eventual output log-likelihood ratios $S_X,S_Y$, and $u<v$,
\[
 \Pr_P(T_M\le n)\le
 \Pr_{P^n}(S_X>u)+\Pr_{Q^M}(S_Y<v)+e^{u-v}.
\]
Indeed on the complementary early event switch the $n$ padded inputs to $P'$ (likelihood at most $e^u$); its probability there is at most $Q'^M(S_Y\ge v)\le e^{-v}$. No input-output independence and no stopping-time moment is used. Given $r>J^{-1}I$, choose constants $I/r<u_0<v_0<J$. For all $M\ge r n$ take $u=u_0M,v=v_0M$. Bounded single-letter likelihood ratios and Hoeffding make all three terms at most $C e^{-cM}$ with fixed positive $c,C$ (the input mean distance is at least $(u_0-I/r)M$). Therefore
\[
 E_P N(n)=\sum_{M\ge1}\Pr_P(T_M\le n)\le r n+1+O(e^{-c r n}),\quad
 \limsup_n E_P N(n)/n\le I/J .
\]
This tail sum is necessary: a bound on the mean number of inputs to a fixed number of outputs does not by itself bound the mean streaming output count. Minimize over admissible $P'$. In contrast to (3), on general transformations this derivation is not conditional on every output word.

For an unknown $p$-coin transformed into IID $f(p)=p^2$-coins on a closed subinterval having $1/2$ as an interior point, a local alternative yields $I/J\to 3/4$ at $p=1/2$, below $H(1/2)/H(1/4)\simeq1.2326$. Thus the entropy rate proposed in [Nacu and Peres, 2005, §8, Question 2](https://arxiv.org/pdf/math/0309222) is not always attainable in their stated uniform-on-$J$ streaming sense; this calculation is not a literature-priority assertion. This uses the *unnormalized* Bernoulli function $p^2$, not the binary categorical escort. With the stronger parameter requirement $0<p<1$ and integer $f(p)=p^k$, the comparison $p'\uparrow1$ gives $I/J\to (1-p)/(1-p^k)$. The factory reading up to $k$ consecutive successes or the first failure for each output attains that global-domain upper bound by ordinary bounded-duration renewal, including $2/3$ at $p=1/2,k=2$. The sharper $2/3$ is not asserted for a closed interval bounded away from 1.

## 6. Binary escort: exact KL coefficient for every real power and a lattice obstruction at equality

Let $p$ be the head probability and $q=p^\alpha/(p^\alpha+(1-p)^\alpha)$. Here the domain of the unknown $p$ is the **entire open binary interval**, not a known singleton or a single disclosed unordered spectrum. For every real $\alpha>1$ the exact value of (2) is
\[
 \Gamma(p)=\alpha\frac{2q-1}{2p-1}
          =\alpha\frac{\tanh(\alpha x)}{\tanh x},\qquad
 x=\tfrac12\log\frac{p}{1-p},\qquad \Gamma(1/2)=\alpha^2.
\]
Indeed set $A(u)=\log\cosh u$ and $G(u)=\Gamma(p)A(u)-A(\alpha u)$. $G$ is even, and for $u>0$ the ratio $\alpha\tanh(\alpha u)/\tanh u$ decreases strictly from $\alpha^2$ to $\alpha$: its logarithmic derivative is $2\alpha/\sinh(2\alpha u)-2/\sinh(2u)<0$. The minima of $G$ are therefore $\pm x$, and $G'(x)=0$. For input law with half-logit $u$, the numerator of $\Gamma(p)D(p\Vert p_u)-D(q\Vert q_u)$ is the Bregman difference $G(u)-G(x)-(u-x)G'(x)\ge0$ (in fact this difference is the expression itself). For $x\ne0$, $u=-x$ achieves equality with a distinct alternative. At $x=0$ the same argument gives the upper bound and the limit $u\to0$ attains the supremum.

**Which bound can be attained?** For integer $k=\alpha$, use the *known binary gambler's-ruin* sampler: add $+1$ for a head and $-1$ for a tail, stop at $+k$ or $-k$, return the endpoint sign, then restart. Standard hitting probabilities give exactly $q$; bounded-domain first passage and Wald give mean raw cost $k(2q-1)/(2p-1)$ (at fairness apply $S_t^2-t$, giving $k^2$). Its exact throughput attains the global converse, and the renewal law gives deadline success tending to one at rates above it. The [existing comparator audit](../../../../experiments/pro_screen/theory_review_20261130/exact_powering_complete_theorem.md) expressly credits the opponent's binary gambler's-ruin construction; the construction itself is not ours. For *noninteger* $\alpha$ an independently constructed [finite-simplex deadline kernel](ORAL_SHARP_FINITE_EXACT_DEADLINE.md) gives near-unit completion above $\Gamma(p)$ at a design law; it does not settle optimal mean cost, a practical algorithm, or a fixed whole-stream expected rate.

**Strict finite-group mean obstruction.** For every noninteger $\alpha>1$, all finite $M\ge1$, every $p\in(0,1)$ and any sampler exact on the full binary interval,
\[
 E_pT > M\Gamma(p).
\]
The inequality is trivial if the mean is infinite. We do *not* conclude a gap bounded below uniformly in $M$, a strict gap in the optimal asymptotic speed, or a gap for the infimum over all procedures merely from strictness for each.

Let $Z=2\,\#\{\text{heads among raw }X_1,\ldots,X_T\}-T$ and $z_y=2\,\#\{\text{heads in }y\}-M$. First take $p>1/2$, $w=\log[p/(1-p)]>0$. Exactness at swapped $1-p$ gives $E_p[e^{-wZ}\mid y]=e^{-\alpha w z_y}$ by stopped change of measure (sum the finite stopping atoms; termination under both laws). Jensen implies $E_p[Z\mid y]\ge\alpha z_y$, with equality only for $Z=\alpha z_y$ on that event. Averaging and using $E_pZ=(2p-1)E_pT$ yields the non-strict mean bound. More explicitly, writing $a_y=\{\alpha z_y\}$ for the fractional part, the minimum possible conditional mean of the integer $Z$ with that exponential moment is
\[
 \alpha z_y+\frac{1-e^{-w a_y}}{1-e^{-w}}-a_y .
\]
This follows since the line through the adjacent integer values of $e^{-wj}$ lies below that strictly convex function on every **integer** outside the interval, and the two-point mixture at its endpoints attains the minimum. Thus adding the expected last two terms divided by $2p-1$ quantifies part of the gap. For $p<1/2$ exchange heads and tails first.

At the fair law, the identities $E_0[e^{u(Z-\alpha z_y)}(\cosh u)^{-T}\mid y]=(\cosh(\alpha u))^{-M}$ for both signs of $u$ follow from the same finite-atom change of measure to bias $p_u=e^u/(2\cosh u)$. Conditional Jensen and $E_0T<\infty$ imply $E_0[Z\mid y]=\alpha z_y$ by taking $u\to0$ from both sides. The stopped isometry $E_0Z^2=E_0T$ holds by $L^2$ convergence of the bounded-time stopped walk. Consequently
\[
 E_0 T=\alpha^2 M+E_0[\mathrm{Var}(Z\mid Y)]
 \ \ge\ \alpha^2 M+E_0[a_Y(1-a_Y)].
\]
Here the subscript 0 denotes half-logit zero, i.e. the fair source, not head probability zero. Equality in the original mean bound forces $Z=\alpha z_y$ for each $y$ on its output event, including at the fair law.

Finally, such a pathwise equality is impossible for any noninteger power. If some $\alpha z_y$ is not an integer this is immediate. Otherwise $\alpha M$ and $2\alpha$ must be integers (compare neighboring output counts), hence $2\alpha$ is odd and $M$ even. The asserted pathwise support restriction transfers from a single interior $p$ to every other one, since every fixed finite raw path has positive probability under each, with the same private coin law. Under fairness the preceding change of measure would then imply
\[
 E_0[(\cosh u)^{-T}\mid Y=y]=(\cosh(\alpha u))^{-M}
\]
for every word. Since $\mathrm{sech}(u)$ ranges over $(0,1]$, uniqueness of probability generating functions forces the conditional law of $T$ to be the same for all $y$. Yet $T\equiv Z\equiv\alpha z_y\pmod2$; adjacent output counts change this required parity by the odd integer $2\alpha$. This contradiction settles the half-integer/even-group case left open by the pointwise rounding bound. This obstruction is strictly finite-$M$, and is consistent with the eventual-exact cutoff result whose rare repair can consume more than the raw deadline.

## 7. Independent checks on the designed full-simplex continuation

The [finite-simplex argument](ORAL_SHARP_FINITE_EXACT_DEADLINE.md) uses a known finite alphabet and known positive design point but does not observe the actual unknown input vector. A boundary input may never propose certain output types, which is harmless. For each admitted fast input count $c$ and output type $b$, strict raw-rate slack and the vanishing-one-coordinate KL witness imply $c_i-\alpha b_i=\Omega(M)>0$ uniformly for each fixed truncation radius; thus the displayed $F_p(b)/Q_p(b)$ expression genuinely extends continuously even when some $p_i=0$. On a rejected/abstained prefix one must start with fresh exact $Q_p$ proposals and a fresh acceptance-coin experiment for each proposal. The accepted conditional type law is proportional to $Q_p(b)-(1-\varepsilon)F_p(b)$; drawing from $Q_p$ without this correction would generally be wrong. Shuffling each exact multinomial type uniformly at the end gives the unconditional ordered-product law.

A fully effective version can avoid an unspecified diagonal schedule. For fixed computable $p_0,\alpha,\rho$ and large enough $M$, compare a finite menu of radii $R=1,\ldots,M$. Replace hard real-coordinate comparisons by computable continuous cutoff tapers, equal to one on the inner window and zero outside a twice-larger window. Suppress inadmissible $c,b$ by factors $\min(1,\max(0,c_i-\alpha b_i-1))$; when forming the quotient use the exponent $\max(1,c_i-\alpha b_i)$ throughout, which agrees on nonzero terms. Then every candidate quotient is an explicit finite continuous function with computable modulus on the compact simplex. Approximate its supremum over all $p,b$ by certified interval subdivision to additive $1/M$, and downscale by $(1-1/M)/\max(1,\text{certified upper bound})$. For $M=1$ use the scalar factory directly. This gives both a positive safety gap for the residual factory and an explicit search that terminates, albeit with no useful complexity guarantee. Select the menu entry with maximal computed fast mass at the *design* law to additive $1/M$. For each fixed $R$ the admissibility tapers eventually equal one on central counts, the clipped windows satisfy the existing local/global estimates, and the needed dominance scale tends to one; then let $R\to\infty$. All finite-menu computations can be performed offline in principle. None of these arguments verifies a native CALM spectrum, removes the design-point assumption, or bounds the possible cost of the residual branch.
