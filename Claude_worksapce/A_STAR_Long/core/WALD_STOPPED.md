# Unified Wald-Stopped Collision Gate for Instance-Optimal Non-Integer Probability Powering

**Setup.** Let $p$ be any unknown probability distribution on a countable alphabet $\mathcal{X}$ accessed solely via i.i.d. draws $Y_1, Y_2, \dots \sim p$. Fix any computable non-integer exponent $\alpha = k + \beta > 1$ with integer $k = \lfloor \alpha \rfloor \ge 1$ and $\beta \in (0,1)$. Write $Z_s = \sum_{x} p_x^s$, $q_s(x) = p_x^s / Z_s$, $R = Z_{\alpha-1}/Z_\alpha$, and $\lambda = Z_k^{1/k}$.

## Algorithm (10 Lines, Zero Tuning Parameters)
Fix any integer $r \ge 1$ (canonically $r = k = \lfloor \alpha \rfloor$).
1. Draw an exact integer-powered candidate $X \sim q_k$ using a universal $q_k$ sampler (expected cost $\mathbb{E}[T_k(p)]$; for $k=1$, $T_1 = 1$).
2. Define the **$r$-collision Wald coin** $\mathrm{WaldCoin}_r(X)$: draw fresh i.i.d. samples $Y_1, \dots, Y_{\tau_r} \sim p$ until the stopping time $\tau_r = \inf\{t \ge 1 : \max_y C_t(y) = r\}$ (the first $r$-collision), then return $1$ with probability $C_{\tau_r}(X)/r$ and $0$ otherwise.
3. Run Mendo's exact rational power Bernoulli factory $\mathrm{PowerCoin}(\beta, \mathrm{WaldCoin}_r(X))$: if it returns $1$, output $X$; otherwise discard and repeat from Step 1.

*(For $r=1$, $\tau_1 = 1$ and $\mathrm{WaldCoin}_1(X) = \mathbf{1}[Y_1 = X]$, recovering match-only thinning. For $r=2$, $\tau_2$ is the first birthday collision, requiring only a set of seen labels.)*

## Theorem 1 (Exactness & Closed-Form Expected Cost)
Let $\mu_r(p) = \mathbb{E}_p[\tau_r] < \infty$. For every countable distribution $p$, every rational $\alpha = k + \beta > 1$, and every integer $r \ge 1$:
1. **Exactness:** For every label $x \in \mathcal{X}$,
   $$\mathbb{P}_p(\mathrm{WaldCoin}_r(x) = 1) = \frac{\mu_r(p)}{r} p_x.$$
   Hence the gate accepts $x$ with probability $(\mu_r(p)/r)^\beta p_x^\beta$, whose factor $(\mu_r(p)/r)^\beta$ is independent of $x$. The output law is **identically $q_\alpha$**.
2. **Exact Closed-Form Expected Sample Complexity:**
   $$\boxed{\mathbb{E}_p[T_{\mathrm{Wald}}(\alpha, r)] \;=\; r\,R \;+\; \left(\frac{r}{\mu_r(p)}\right)^{\!\beta} \frac{Z_k}{Z_\alpha}\,\mathbb{E}_p[T_k].}$$

**Proof.**
*Exactness:* Fix $x \in \mathcal{X}$. Since $C_{\tau_r}(x) \le r$ almost surely, $C_{\tau_r}(x)/r \in [0,1]$ is a valid probability. Because $\tau_r$ is a stopping time with $\mathbb{E}_p[\tau_r] = \mu_r(p) < \infty$ (by the pigeonhole/collision tail bound for any discrete law; even on diffuse laws with $Z_r > 0$, $\mathbb{E}[\tau_r] < \infty$, and when $Z_r=0$ the law does not exist on a countable alphabet since $\sum p_x = 1 \implies \max_x p_x > 0 \implies \mu_r(p) \le r / \max_x p_x < \infty$), **Wald's identity** yields
$$\mathbb{P}_p(\mathrm{WaldCoin}_r(x) = 1) = \frac{\mathbb{E}_p[C_{\tau_r}(x)]}{r} = \frac{\mathbb{E}_p[\tau_r]\,p_x}{r} = \frac{\mu_r(p)}{r}\,p_x.$$
Calling Mendo's $\mathrm{PowerCoin}(\beta, \cdot)$ on an independent Bernoulli($q_x$) coin accepts with probability $q_x^\beta = (\mu_r(p)/r)^\beta p_x^\beta$. Since $X \sim q_k$ has mass $p_x^k / Z_k$, the accepted label has probability proportional to $p_x^{k+\beta} = p_x^\alpha$.

*Expected Cost:* Let $q_x = (\mu_r/r) p_x$. In Mendo's $\mathrm{PowerCoin}(\beta, q_x)$, flip $j \ge 1$ is executed iff the previous $j-1$ flips returned $0$ and none of the $j-1$ early-stop coins (probabilities $\beta/1, \dots, \beta/(j-1)$) fired. Hence the expected number of $\mathrm{WaldCoin}_r$ invocations given $X=x$ is
$$\sum_{m=0}^{\infty} (1-q_x)^m \prod_{i=1}^m \left(1 - \frac{\beta}{i}\right) = \sum_{m=0}^{\infty} \binom{m-\beta}{m} (1-q_x)^m = \bigl(1-(1-q_x)\bigr)^{-(1-\beta)} = q_x^{\beta-1}.$$
Each independent $\mathrm{WaldCoin}_r$ invocation costs $\mu_r(p)$ draws in expectation. Thus by Wald's identity for the gate,
$$\mathbb{E}[\text{gate cost} \mid X=x] = \mu_r \cdot q_x^{\beta-1} = r^{1-\beta} \mu_r^\beta p_x^{\beta-1}.$$
Averaging over $X \sim q_k$ gives per-round expected cost
$$\mathbb{E}[T_{\text{round}}] = \mathbb{E}[T_k] + r^{1-\beta} \mu_r^\beta \frac{Z_{\alpha-1}}{Z_k},$$
while the per-round acceptance probability is
$$\mathbb{P}(\text{accept}) = \sum_x \frac{p_x^k}{Z_k}\left(\frac{\mu_r}{r}\right)^\beta p_x^\beta = \left(\frac{\mu_r}{r}\right)^\beta \frac{Z_\alpha}{Z_k}.$$
Dividing $\mathbb{E}[T_{\text{round}}]$ by $\mathbb{P}(\text{accept})$ yields the exact identity. $\square$

## Theorem 2 (Universal Instance-Optimality at $r = k = \lfloor \alpha \rfloor$)
Instantiate Step 1 with the universal pointwise-optimal $q_k$ sampler (e.g. doubling leave-out batch, achieving $\mathbb{E}_p[T_k] = O_k(\lambda^{-1})$ uniformly over all countable $p$; for $k=1$, $\mathbb{E}[T_1]=1$). Then setting $r = k$ achieves
$$\mathbb{E}_p[T_{\mathrm{Wald}}(\alpha, k)] = O_\alpha(R)$$
for **every** countable distribution $p$, matching the universal lower bound $(1-\beta)R$ up to a constant depending only on $\alpha$.

**Proof.**
- *Case $k=1$ ($1 < \alpha < 2$):* With $r=1$, $\mu_1 = 1$, $Z_1 = 1$, $\mathbb{E}[T_1]=1$, so Theorem 1 gives $\mathbb{E}[T_{\mathrm{Wald}}] = R + 1/Z_\alpha$. Since $0 < \alpha - 1 < 1$ and $\sum_x p_x = 1$, $Z_{\alpha-1} = \sum_x p_x^{\alpha-1} \ge \sum_x p_x = 1$, hence $1/Z_\alpha \le Z_{\alpha-1}/Z_\alpha = R$ and $\mathbb{E}[T_{\mathrm{Wald}}] \le 2R$.
- *Case $k \ge 2$:* For any $t \ge 1$, a union bound gives
  $$\mathbb{P}_p(\tau_k \le t) \le \sum_x \binom{t}{k} p_x^k \le \frac{t^k}{k!} Z_k = \frac{(t\lambda)^k}{k!}.$$
  Setting $t_0 = \lfloor (k!/2)^{1/k} \lambda^{-1} \rfloor$ yields $\mathbb{P}(\tau_k > t_0) \ge 1/2$, whence $\mu_k(p) = \mathbb{E}[\tau_k] \ge c_k \lambda^{-1}$ uniformly over all $p$ (with $c_k > 0$ depending only on $k$, since $\mu_k \ge k$ also covers $\lambda \ge 1/2$). Substituting $\mu_k \ge c_k \lambda^{-1}$ and $\mathbb{E}[T_k] \le C_k \lambda^{-1}$ into Theorem 1:
  $$\left(\frac{k}{\mu_k}\right)^\beta \frac{Z_k}{Z_\alpha} \mathbb{E}[T_k] \le C'_\alpha \frac{\lambda^\beta \cdot \lambda^k \cdot \lambda^{-1}}{Z_\alpha} = C'_\alpha \frac{\lambda^{\alpha-1}}{Z_\alpha}.$$
  Finally, because $0 < \beta < 1$ implies $0 < \alpha - 1 < k$, monotonicity of $\ell_p$ norms gives $\|p\|_k \le \|p\|_{\alpha-1}$, i.e., $\lambda^{\alpha-1} \le Z_{\alpha-1}$. Therefore $\lambda^{\alpha-1}/Z_\alpha \le R$, and $\mathbb{E}_p[T_{\mathrm{Wald}}(\alpha, k)] \le (k + C'_\alpha) R$. $\square$

## Theorem 3 (Sharp Order Threshold: $r < k\beta$ Fails on $\mathrm{Unif}(m)$)
On $p = \mathrm{Unif}(m)$ with $k \ge 2$ and fixed integer $r \ge 1$, we have $R = m$, $Z_k/Z_\alpha = m^\beta$, $\mathbb{E}[T_k] = \Theta_k(m^{1-1/k})$, and $\mu_r = \Theta_r(m^{1-1/r})$. By Theorem 1,
$$\mathbb{E}_{\mathrm{Unif}(m)}[T_{\mathrm{Wald}}(\alpha, r)] = r\,m + \Theta_{\alpha,r}\!\left(m^{1 - 1/k + \beta/r}\right).$$
Consequently, on $\mathrm{Unif}(m)$, the $r$-collision Wald gate attains the optimal linear rate $O(m)$ **if and only if $r \ge k\beta$**. In particular, for $k=3, \beta=0.75$ ($\alpha=3.75$), the birthday gate $r=2$ incurs strictly superlinear cost $\Theta(m^{25/24})$, whereas $r=k=3$ achieves optimal linear cost $O(m)$. $\square$
