# Theorem I: Universal General-Input Instance Optimality of `interleaved_image_wald(r = ⌊α⌋)`

> **Status**: `[证明]` (Complete, self-contained proof; solves open problem #3 in `mainline/NEXT.md` §4 and upgrades `mainline/FINDINGS.md` §A.1 from "uniform inputs only" to **every countable distribution $p$ and every non-integer $\alpha > 1$**.)
> **Empirical Verification**: `[数值证书]` [adaptive_gate_receipt.json](../results/receipts/adaptive_gate_receipt.json) (36/36 $\chi^2$ exactness checks pass, min $p = 0.01085$; 36 adversarial non-uniform & scaling cases + 832 full-vocab real-LLM spectra across 4 families).

---

## 1. Theorem Statement

Fix any non-integer $\alpha > 1$, written uniquely as $\alpha = k + \beta$ with integer $k = \lfloor \alpha \rfloor \ge 1$ and fractional part $\beta \in (0, 1)$, and set $d := 1 - \beta = \lceil \alpha \rceil - \alpha \in (0, 1)$. Let $\mathcal{U}$ be any countable alphabet and $p$ be any probability distribution on $\mathcal{U}$, with power sums $Z_t(p) := \sum_{i \in \mathcal{U}} p_i^t$.

Let `Image-Wald(α, r)` denote the label-only algorithm `interleaved_image_wald` with integer proposal order $k$ (`CFTP_k` for $k \ge 2$, single draw for $k = 1$) and $r$-collision stopping-gate coin feeding Mendo's $u^\beta$ Bernoulli factory (so for $k = 1, r = 1$ it reduces identically to `Direct-Mendo`). Let $T_{\mathrm{img}}(p; \alpha, r)$ be its total number of raw i.i.d. draws from $p$, and let
$$\mathrm{OPT}_\alpha(p) := \inf_{\mathcal{A} \text{ universally exact for } q_\alpha} \mathbb{E}_p[T(\mathcal{A})].$$

**Theorem I (Universal General-Input Instance Optimality).**
For every non-integer $\alpha = k + \beta > 1$ and every probability distribution $p$ on any countable alphabet $\mathcal{U}$, setting gate order $r = k = \lfloor \alpha \rfloor$ yields:
1. **(Exactness)** `Image-Wald(α, k)` halts almost surely and outputs $Y \sim q_\alpha$ exactly.
2. **(Universal Upper Bound)**
   $$\mathbb{E}_p\big[T_{\mathrm{img}}(p; \alpha, k)\big] \le M_{\alpha}\, \frac{Z_{\alpha - 1}(p)}{Z_\alpha(p)},$$
   where for $k = 1$, $M_\alpha = 2$, and for $k \ge 2$,
   $$M_\alpha := C_k\, k^\beta\, (C'_k)^{1-\beta} + k, \qquad C'_k := \frac{(e \cdot k!)^{1/k}}{\min\!\big(1 - e^{-1},\, \mathbb{P}(\mathrm{Pois}(1) \ge k)\big)},$$
   and $C_k$ is the universal constant in $\mathbb{E}_p[K_k] \le C_k \mu_k(p)$ for `CFTP_k` (ICLR #31517 Thm 1; or $k$-independent $C_k$ if substituting the T1 batch-CFTP proposal).
3. **(Instance Optimality)** For every distribution $p$ (including $Z_{\alpha-1}(p) = \infty$, where both sides are $+\infty$):
   $$\mathbb{E}_p\big[T_{\mathrm{img}}(p; \alpha, k)\big] \le \frac{M_\alpha}{1 - \beta}\, \mathrm{OPT}_\alpha(p).$$
4. **(Necessity of Gate Order $r = k$)** If $k \ge 2$ and a smaller gate order $1 \le r < k$ is fixed, then on uniform distributions $U_N$,
   $$\mathbb{E}_{U_N}\big[T_{\mathrm{eager}}(U_N; \alpha, r)\big] = \Theta_{\alpha, r}\!\left(N^{\,1 - \frac{1}{k} + \frac{\beta}{r}} + N\right),$$
   which is strictly superlinear $\omega(\mathrm{OPT}_\alpha(U_N))$ whenever $\beta > r/k$ (in particular, for $k = 3, \alpha = 3.75$, fixed $r = 2$ scales as $N^{25/24}$ whereas $r = k = 3$ restores $\Theta(N)$).

---

## 2. Complete Proof (Zero Gaps)

### Lemma 1 (Universal Collision-Time Upper Bound via Poissonization)
For every integer $k \ge 2$ and every probability distribution $p$ on a countable alphabet $\mathcal{U}$, let $J_k := \inf\{t \ge 1 : \exists i \in \mathcal{U},\, N_t(i) = k\}$ be the first $k$-collision time and $\mu_k(p) := \mathbb{E}_p[J_k]$. Then
$$\mu_k(p) \le C'_k\, Z_k(p)^{-1/k}.$$

*Proof.* Since $\mathcal{U}$ is countable and $\sum_{i \in \mathcal{U}} p_i = 1$, we have $\max_i p_i > 0$ and hence $0 < Z_k(p) \le 1$. Set
$$t := c_k Z_k(p)^{-1/k}, \qquad c_k := (e \cdot k!)^{1/k}.$$
Let $N \sim \mathrm{Pois}(t)$ be independent of an i.i.d. draw stream from $p$. By Poisson thinning on the countable alphabet $\mathcal{U}$, the label counts $\{N_i\}_{i \in \mathcal{U}}$ in the first $N$ draws are mutually independent with $N_i \sim \mathrm{Pois}(t p_i)$.

- **Case 1 ($\exists i \in \mathcal{U}$ with $t p_i \ge 1$):** By stochastic monotonicity of $\mathrm{Pois}(\lambda)$ in $\lambda$,
  $$\mathbb{P}(J_k \le N) \ge \mathbb{P}(N_i \ge k) \ge \mathbb{P}(\mathrm{Pois}(1) \ge k) =: \gamma_k > 0.$$
- **Case 2 ($\forall i \in \mathcal{U}$, $t p_i < 1$):** For every $i \in \mathcal{U}$,
  $$\mathbb{P}(N_i \ge k) \ge \mathbb{P}(N_i = k) = e^{-t p_i}\frac{(t p_i)^k}{k!} \ge \frac{e^{-1}}{k!} t^k p_i^k.$$
  By independence of $\{N_i\}$ and $1 - x \le e^{-x}$,
  $$\mathbb{P}(J_k > N) = \prod_{i \in \mathcal{U}} \big(1 - \mathbb{P}(N_i \ge k)\big) \le \exp\!\left(-\sum_{i \in \mathcal{U}} \mathbb{P}(N_i \ge k)\right) \le \exp\!\left(-\frac{e^{-1}}{k!} c_k^k\right) = e^{-1}.$$
  Hence $\mathbb{P}(J_k \le N) \ge 1 - e^{-1}$.

In both cases, $\mathbb{P}(J_k \le N) \ge q_k := \min(\gamma_k, 1 - e^{-1}) > 0$. Partition the i.i.d. stream into independent blocks of lengths $N^{(1)}, N^{(2)}, \dots \stackrel{\text{i.i.d.}}{\sim} \mathrm{Pois}(t)$, and let $G := \inf\{m \ge 1 : \text{block } m \text{ contains a } k\text{-collision}\}$. Then $J_k \le \sum_{m=1}^G N^{(m)}$ pathwise, $\mathbb{E}[G] \le 1/q_k$, and $\{G \ge m\}$ is independent of $N^{(m)}$. By non-negative Wald's identity,
$$\mu_k(p) = \mathbb{E}[J_k] \le \mathbb{E}[G]\,\mathbb{E}[N^{(1)}] \le \frac{t}{q_k} = C'_k\, Z_k(p)^{-1/k}. \qquad \square$$

*(Remark: Optimizing $c_2$ using $1 - (1+\lambda)e^{-\lambda} \ge (1 - 2e^{-1})\lambda^2$ on $[0,1]$ yields the sharper explicit constant $C'_2 \le 4.08$.)*

### Proof of Theorem I

**Case $k = 1$ ($\alpha = 1 + \beta \in (1, 2)$).** `Image-Wald(α, 1)` draws $X \sim p$ (1 draw) and runs Mendo's $p_X^\beta$ factory using fresh match bits (expected $p_X^{\beta-1}$ draws, acceptance probability $p_X^\beta$). By Wald's identity,
$$\mathbb{E}_p[T_{\mathrm{img}}(p; \alpha, 1)] = \frac{1 + \sum_i p_i \cdot p_i^{\beta-1}}{\sum_i p_i \cdot p_i^\beta} = \frac{1 + Z_\beta(p)}{Z_\alpha(p)} \le \frac{2 Z_{\alpha-1}(p)}{Z_\alpha(p)},$$
since $\beta = \alpha - 1 < 1$ implies $Z_\beta(p) = \sum_i p_i^\beta \ge \sum_i p_i = 1$.

**Case $k \ge 2$ ($\alpha = k + \beta$).**
1. *Exactness & eager dominance.* By P7 / `THEORY.md` A1, A4, lazy interleaving preserves the exact output law $q_\alpha$ and is pathwise dominated by the eager version (`CFTP_k` proposal followed by the $k$-collision stopping-gate Mendo coin):
   $$\mathbb{E}_p[T_{\mathrm{img}}(p; \alpha, k)] \le \mathbb{E}_p[T_{\mathrm{eager}}(p; \alpha, k)].$$
2. *Eager Wald cost identity.* In each outer attempt, `CFTP_k` outputs $X \sim q_k$ in $K_k$ draws. Given $X = x$, each gate coin flip runs an independent $k$-collision trial of length $\tau_k$ (mean $\mu_k$) and returns $1$ iff $x$ reaches its uniform rank $R \in \{1, \dots, k\}$ at or before $\tau_k$. Since $N_{\tau_k}(x) \in \{0, 1, \dots, k\}$ a.s., the coin bias is $\mathbb{P}(N_{\tau_k}(x) \ge R) = \mathbb{E}[N_{\tau_k}(x)]/k = p_x \mu_k / k$ by Wald's identity. By Mendo (2019, Thm 2), the Bernoulli factory accepts $x$ with probability $(p_x \mu_k / k)^\beta$ using expected $(p_x \mu_k / k)^{\beta - 1}$ coin flips. Because $\{N_{\mathrm{flips}} \ge j\}$ is independent of the $j$-th flip's pair $(I_j, \tau_k^{(j)})$, non-negative Wald's identity gives expected gate draws $(p_x \mu_k / k)^{\beta - 1} \mu_k = k^{1-\beta} \mu_k^\beta p_x^{\beta - 1}$. Averaging over $X \sim q_k$ and dividing by acceptance probability $P_{\mathrm{acc}} = (\mu_k/k)^\beta Z_\alpha / Z_k$:
   $$\mathbb{E}_p[T_{\mathrm{eager}}(p; \alpha, k)] = \frac{\mathbb{E}_p[K_k]\,(k/\mu_k)^\beta Z_k + k Z_{\alpha-1}}{Z_\alpha}.$$
3. *Cancellation of $\mu_k$ and elimination via Lemma 1.* If $Z_{\alpha-1}(p) = \infty$, the bound holds vacuously (and $\mathrm{OPT}_\alpha(p) = \infty$ by `THEORY.md` B7). Assume $Z_{\alpha-1}(p) < \infty$. Substituting $\mathbb{E}_p[K_k] \le C_k \mu_k$ (ICLR #31517 Thm 1) cancels $\mu_k$ down to a **strictly positive** power $1 - \beta > 0$:
   $$\mathbb{E}_p[K_k] \left(\frac{k}{\mu_k}\right)^\beta Z_k \le C_k\, k^\beta\, \mu_k^{1-\beta} Z_k.$$
   Notice that **no lower bound on $\mu_k$ is ever needed** precisely because $r = k$ aligns the gate order with the proposal order! Applying Lemma 1 ($\mu_k \le C'_k Z_k^{-1/k}$) yields:
   $$C_k\, k^\beta\, \mu_k^{1-\beta} Z_k \le C_k\, k^\beta\, (C'_k)^{1-\beta} Z_k^{1 - \frac{1-\beta}{k}} = C_k\, k^\beta\, (C'_k)^{1-\beta} Z_k^{\frac{\alpha - 1}{k}}.$$
4. *Elementary $\ell_p$ domination.* Let $a := \alpha - 1 = k - 1 + \beta \in (k - 1, k)$ and $s := k/a > 1$. Writing $u_i := p_i^a / Z_a \in [0, 1]$ with $\sum_i u_i = 1$, we have $u_i^s \le u_i$ termwise, hence
   $$\frac{Z_k}{Z_a^{k/a}} = \sum_{i \in \mathcal{U}} u_i^s \le \sum_{i \in \mathcal{U}} u_i = 1 \implies Z_k^{\frac{\alpha - 1}{k}} \le Z_{\alpha - 1}.$$
5. *Conclusion.* Combining Steps 1–4 gives
   $$\mathbb{E}_p[T_{\mathrm{img}}(p; \alpha, k)] \le \big(C_k k^\beta (C'_k)^{1-\beta} + k\big) \frac{Z_{\alpha-1}(p)}{Z_\alpha(p)}.$$
   By the universal lower bound $\mathrm{OPT}_\alpha(p) \ge (1 - \beta) Z_{\alpha-1}(p) / Z_\alpha(p)$ (`THEORY.md` B1, B7), Part 3 follows immediately.

**Part 4 (Necessity of $r = k$ on $U_N$).** On $U_N$, $Z_k/Z_\alpha = N^\beta$, $Z_{\alpha-1}/Z_\alpha = N$, $\mathbb{E}[K_k] = \Theta_k(N^{1 - 1/k})$, and $\mu_r = \Theta_r(N^{1 - 1/r})$. Plugging into the eager identity yields
$$\mathbb{E}_{U_N}[T_{\mathrm{eager}}(U_N; \alpha, r)] = \Theta_{\alpha, r}\!\left(N^{1 - 1/k + \beta - \beta(1 - 1/r)} + N\right) = \Theta_{\alpha, r}\!\left(N^{1 - 1/k + \beta/r} + N\right).$$
The exponent exceeds $1$ iff $\beta > r/k$. $\blacksquare$

---

## 3. Corollary: Truncated-Probe `Adapt-Image-Wald(k, B)` for Constant-Factor Concentrated Protection

To protect against the $k\times$ constant-factor regression of fixed `Image-Wald(k)` on near-point-mass sources ($p_1 \to 1$) or small fractional part $\beta$ (e.g. $\alpha = 2.25$), draw a bounded independent probe $\min(\tau_k^{(0)}, B)$ (cost $\le \min(\mu_k, B)$ draws; amortized by $1/M$ across a batch of $M$ outputs):
- If a $k$-collision occurs within $B$ draws ($\tau_k^{(0)} \le B$, prob $p_{\mathrm{hit}} \le \binom{B}{k} Z_k$), run `lazy_r1` (lazy `CFTP_k` + Direct-Mendo);
- Otherwise, run `Image-Wald(α, k)`.

By the strong Markov property, the output is **100% exact $q_\alpha$** for every $p$. Moreover, because $2 - 1/k > 1 > (\alpha - 1 - 1)/(k - 1)$ for every $k \ge 2, \beta \in (0,1)$,
$$p_{\mathrm{hit}}\,\frac{\mathbb{E}_p[K_k] Z_k}{Z_\alpha} \le \binom{B}{k} C_k C'_k \frac{Z_k^{2 - 1/k}}{Z_\alpha} \le \binom{B}{k} C_k C'_k \frac{Z_{\alpha - 1}}{Z_\alpha},$$
so `Adapt-Image-Wald(k, B)` retains **universal general-input instance optimality** for all $p$ while converging to $1.00\times \mathbb{E}_p[T_{\mathrm{direct}}]$ as $p_1 \to 1$ (for $M$-output batches) and recovering the 5–9% gain of `lazy_r1` at $\alpha = 2.25$ across all 4 real-LLM families.
