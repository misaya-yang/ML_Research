# Task-mixture witnesses and finite-population transfer

A task mixture selected to widen a model-pair gap on discovery questions can combine stable task differences with sampling variation. We measure how much of that selected gain carries over to other questions from the same tasks. Sample-average approximation and independent evaluation of optimized decisions are established tools in stochastic programming. Robust ordinal regression studies pairwise order under admissible additive value functions, and benchmark sensitivity to evaluation weights is already a subject of LLM evaluation. Our analysis applies these ideas to fixed model pairs and separates the gain of a selected mixture from a strict change in model order. [Kleywegt, Shapiro, and Homem-de-Mello (2002)](https://doi.org/10.1137/S1052623499363220) · [Mak, Morton, and Wood (1999)](https://doi.org/10.1016/S0167-6377(98)00054-6) · [Greco, Mousseau, and Słowiński (2008)](https://doi.org/10.1016/j.ejor.2007.08.013) · [Ailem et al. (2024)](https://arxiv.org/html/2404.16966v2)

## Pairwise witnesses

Consider one suite with $T$ fixed tasks. Each pair $p=(m_1,m_2)$ is oriented by ascending native model identifier. Its contribution is weighted by $\pi_p$, which allocates equal mass to each eligible pair of name groups and divides that mass equally among its model pairs. The pair weights sum to one. For item $i$ in task $t$, write $D_{tp}(i)=Y_{tm_1}(i)-Y_{tm_2}(i)$ for the difference in archived binary correctness. For a panel $X$, let $d_p^X$ be the vector of taskwise means of $D_{tp}$ on that panel.

The reference mixture $u$ gives each task weight $u_t=1/T$. A task mixture belongs to

$$
\mathcal W=\left\{w\in\mathbb R^T:\ \sum_{t=1}^T w_t=1,\quad
                          \frac{1}{2T}\le w_t\le\frac{3}{2T}\right\}.
$$

Its gain on panel $X$ is $\Delta_{p,X}(w)=(w-u)^\top d_p^X$, expressed as a difference in fractions correct. For each discovery panel $S\in\{A,B\}$, the witness $w_p^S$ maximizes $\Delta_{p,S}(w)$ over $\mathcal W$.

**Closed-form optimizer.** For a task gap vector $d$, put $x_t=T(w_t-1/(2T))$. The constraints become $0\le x_t\le1$ and $\sum_t x_t=T/2$. If $d_i<d_j$, $x_i>0$, and $x_j<1$, moving mass from $i$ to $j$ strictly improves the objective. Equivalently, the multiplier for the total-mass constraint acts as a gap cutoff, with the weights at their upper bound above the cutoff and at their lower bound below it. With $k=\lfloor T/2\rfloor$, give the largest $k$ gaps weight $3/(2T)$ and the smallest $k$ gaps weight $1/(2T)$. An odd middle task receives $1/T$. Average the assigned weights across every block of equal gaps, including a block that crosses a cutoff. The average preserves feasibility and the objective and fixes the witness independently of the order within ties.

The optimal gain is

$$
s(d)=\frac{1}{2T}\left(
   \sum_{j=T-k+1}^{T}d_{(j)}-\sum_{j=1}^{k}d_{(j)}
 \right),
\qquad d_{(1)}\le\cdots\le d_{(T)}.
$$

The feasible deviations $w-u$ are centrally symmetric, so $s(-d)=s(d)$. The tie rule also makes the witness fitted to $-d$ the reflection $2u-w(d)$ of the witness fitted to $d$.

**Ranking reversal.** On evaluation panel $X$, let $\mu=u^\top d_p^X$ be the equal-weight gap and let $\delta=(w-u)^\top d_p^X$ be the gain of the frozen witness. The signed gaps at $w$ and $2u-w$ are $\mu+\delta$ and $\mu-\delta$. An endpoint strictly reverses the order when $\mu(\mu\pm\delta)<0$. Thus one of the two endpoints reverses the order exactly when $\mu\ne0$ and $|\delta|>|\mu|$. A tie in the reference or endpoint contributes no reversal. When $s(d_p^X)\le|\mu|$, every admissible mixture preserves a nonzero reference order up to ties. Both the margin and the endpoint use the same evaluation panel. Reversal counts refer to individual pair–discovery-panel witnesses, each with its own task mixture.

## Discovery gain and exchange

The apparent gain on the discovery questions is

$$
A_0=\frac12\sum_p\pi_p
   \left\{\Delta_{p,A}(w_p^A)+\Delta_{p,B}(w_p^B)\right\}.
$$

The two-way exchange uses each witness on the other discovery panel,

$$
X_0=\frac12\sum_p\pi_p
   \left\{\Delta_{p,B}(w_p^A)+\Delta_{p,A}(w_p^B)\right\}.
$$

For every realized pair of discovery panels,

$$
A_0-X_0
 =\frac12\sum_p\pi_p(w_p^A-w_p^B)^\top(d_p^A-d_p^B)
 \ge 0.
$$

For each pair, the term inside the sum is the sum of two nonnegative differences. In $A$, the witness fitted on $A$ is optimal among feasible weights, which include $w_p^B$. The analogous inequality holds in $B$. This is a finite-sample identity and inequality. Both exchange directions use the same two discovery panels.

## Conditional transfer estimand

For task $t$, let $\mathcal U_t=H_t\cup R_t$ be the finite pool remaining after removing the probe items and both discovery panels. We lock the witnesses before accessing confirmation scores. We condition on the probe and discovery panels, the fixed roster and task sets, and the fitted witnesses. The sampling design treats the prespecified within-task hash order as a pseudorandom permutation. Under that design, $H_t$ is a simple random sample without replacement from $\mathcal U_t$, with $n_t=|H_t|$ and $N_t=|\mathcal U_t|$.

We combine the two witnesses and all paired scores into a single item contribution.

$$
z_t(i)=\frac12\sum_{S\in\{A,B\}}\sum_p
       \pi_p(w_{pt}^S-u_t)D_{tp}(i).
$$

The target is the transfer gain of these fixed witnesses over the equal-task reference on the remaining pool,

$$
\theta=\sum_{t=1}^T\frac{1}{N_t}\sum_{i\in\mathcal U_t}z_t(i).
$$

Its confirmation estimator is $H_0=\sum_t n_t^{-1}\sum_{i\in H_t}z_t(i)$. By the within-task sampling design, $H_0$ is conditionally unbiased for $\theta$. The remaining-pool optimism is $A_0-\theta$, estimated by $O=A_0-H_0$. The discovery optimality argument for $A_0-X_0$ leaves the sign of both optimism quantities unrestricted. Their signs depend on how the discovery-selected deviations align with the remaining task gaps. After fixing the confirmation estimates and intervals, we evaluate the same witnesses on $H_t\cup R_t$. This census gives the exact conditional transfer value and includes the confirmation questions.

## Design-based uncertainty and scope

Within each task, let $s_t^2$ be the sample variance of $z_t(i)$ on $H_t$, with denominator $n_t-1$. The estimated contribution to the variance of $H_0$ is

$$
\widehat v_t=\left(1-\frac{n_t}{N_t}\right)\frac{s_t^2}{n_t}.
$$

Under independent sampling across task strata, the variance estimate is $\sum_t\widehat v_t$. The item is the sampling unit. Combining model pairs and discovery witnesses into $z_t(i)$ preserves their dependence on the same item. The Welch degrees of freedom are

$$
\nu=\frac{(\sum_t\widehat v_t)^2}
          {\sum_t\widehat v_t^2/(n_t-1)}.
$$

We use a two-sided family error level of $\alpha=0.05$ across the $K=2$ suites. The preregistered band uses the Bonferroni critical value $t_{\nu,1-\alpha/(2K)}$ and standard error $\sqrt{\sum_t\widehat v_t}$. If $[L,U]$ is the transfer band, the corresponding optimism band is $[A_0-U,A_0-L]$ because $A_0$ is fixed by conditioning. These are design-based approximations. Their coverage depends on how well the stratified sampling distribution is approximated by the Welch band. A full census gives a point value. With any uncensused stratum and zero estimated total variance, the registered procedure leaves the interval undefined.

Each suite has its own estimand. The inference concerns the fixed tasks, named models, archive revision, and official correctness fields on the remaining questions. Resplits of this archive measure sensitivity to panel assignment. Extending the target to new tasks, model families, or future model outputs would require a different sampling design.
