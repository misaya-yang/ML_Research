# ICML 2027 核心理论独立审计报告与两条新收口定理完整证明

> **范围与状态说明**
> - 本文档基于对仓库四份核心理论文件（T1、T2、T4/T5、D1–D7）的逐行 COLT / Annals of Probability 级独立审计，以及对两条新收口定理（**Theorem Z** 与 **Theorem S**）的零缺口完整构造与二次独立核验。
> - **本文件仅记录审计意见、精确修补方案与新证明；未修改主干跟踪文件。** 所有定理均属 **`[证明]`** 类别。
> - 此前由 GPT/Codex 在 [DOTS_AGY_REVIEW_20261205.md](file:///Users/yang/projects/ICML_2027/results/local_runs/g4-oral-wave2-20261205/DOTS_AGY_REVIEW_20261205.md) 中指出的批次耦合定理 1 错误（同分位耦合反例）与异质 Bernoulli 置信下界口径问题，已另行完成修复并合入 [AGY_RESEARCH_REVIEW.md](file:///Users/yang/projects/ICML_2027/results/local_runs/g4-oral-wave2-20261205/AGY_RESEARCH_REVIEW.md)（见文末交叉索引）。

---

# Part I：现有核心定理逐行独立审计与修补方案

## 审计总览

| # | 文件 | 裁决 | 核心结论 |
|---|---|---|---|
| 1 | `Claude_worksapce/theory_pro/C1_C6_INTEGER_PROOF.md` (T1) | **VERIFIED** | 全部公式、无 $k$ 依赖常数（`1/12`–`265`）、边界情形（点质量、无限支撑、$k=2$、$a=1/2$、$b=8$、停时 KL 可积性）均严密无漏洞，仅有 2 处极轻微表述润色建议。 |
| 2 | `Claude_worksapce/theory_extension_20261204/MOMENTS_AND_EXPONENTIAL_TAIL.md` (T2) | **MINOR FIX NEEDED** | 主论证完全成立；需补齐 4 处显式前提/细节（$|\mathcal{U}|\ge 2$、$\mu\asymp_k 1/\lambda$ 与用 T1 自包含替换外部 CFTP、$0<\beta/s<1$ 与 $\alpha-s<k$ 显式核验、复解析圆盘反证与点质量分支）。 |
| 3a | `experiments/a1_fractional/budget_hull/FIXED_ALPHABET_DEADLINE_MINIMAX_20261204.md` (T4) | **VERIFIED** | 全部步骤（二元/多字母表 Bernstein 差分、选择性弃权、零偏差推论、奇 $K$ 正支撑极限、$n<K$ 单调性）严密无漏洞，仅 L90 有一处等号记号微调。 |
| 3b | `experiments/a1_fractional/budget_hull/DEADLINE_RESIDUAL_20261204.md` (T5) | **MINOR FIX NEEDED** | T5 残差恒等式、挂起门残差、头部投影审计、二阶配对恒等式全数通过；仅 Gamma 阶乘包络（L171–179）漏写定义域前提 $n\ge k=\lfloor\alpha\rfloor$（非平凡 $L$ 需 $n\ge k+1$）。 |
| 4 | `mainline/box_g4_20261204/DEPTH_THEORY.md` (D1–D7) | **GAP FOUND** | **(i) §3/D7（L41–43）存在实质性数学错误**（忽略同类标签排队导致 $\mathbb{E}[T_{\mathrm{clock}}]/M\ge\max_i c_i>0$）；**(ii) D3 上界（L26）漏掉 $m_i\ge 2$ 时 $d_i(Y)>d$**；**(iii) D5（L29–35）缺 $(1-p_I)$ 因子、Wald 恒等式及孤立事件区分**；**(iv) §1/D1 混用多项与 Poisson 精确等号且漏 $\theta=b$ 分支**。下文已给出全部严格修复。 |

---

## 1. `C1_C6_INTEGER_PROOF.md` (T1) — **VERIFIED**

- **核验要点**：
  - 定义与边界（L8–24）：明确要求 $|\mathcal{U}|\ge 2$ 与 $k\ge 2$；点质量、最大原子存在性与 $U_N$ 代入均无误。
  - 采样器精确性（L29–51）：虚拟零计数 $g(0)=1 < k \le g(v)$ ($v\ge 1$) 使有限全观测与无限宇宙统一；固定 $k$-子集分解中 $W(c)$ 精确抵消；几何倍增级数 (3) 与 $1 + \frac{1}{1-2f} = \frac{2}{1-\rho}$ 精确无误。
  - 上界四分支（L55–101）：§2.1 全输入（$e < 49/18 < 25/9 \Rightarrow \sqrt{e} < 5/3$，$\frac{d}{dx}\frac{4+x}{7+2x}<0$，常数 $1728/7 < 247$）、§2.2 $a\le 1/2$（$(63/100)^3=0.250047>1/4$，常数 $9800/37 < 265$）、§2.3 $b\ge 8$（$e^{27/32}>16/7$、$e^4>256/5$，常数 $264$）与 $a=1$ 完备覆盖 $(0,1]$。
  - 停时 KL 下界与碰撞开销（L103–166）：单步对数似然比仅取两有限值（$\mathbb{E}_p T<\infty$ 下绝对可积），可预测事件 $\{T\ge j\}\in\mathcal{F}_{j-1}$ 与 Fubini 严格成立；逆似然比用 Tonelli（不需备择律均值有限）+ 条件 Jensen 得 (7)；$3^{12}=531441>2^{19}=524288$ 与 $\frac{k}{k+1}(k!)^{1/k}\ge k/e$ 全部精确。
- **极轻微润色（非漏洞）**：L38 补注 $1\le D(R)\le \binom{n}{k}$ 故 $\mathbb{E}[D(R)^{-1}]\in[\binom{n}{k}^{-1},1]$；L84 注明 $a>1/2$ 时最大原子唯一；L125 显式注明 $\xi=\frac{r}{1+r}\le\log(1+r)$。

---

## 2. `MOMENTS_AND_EXPONENTIAL_TAIL.md` (T2) — **MINOR FIX NEEDED**

需补齐以下 **4 处显式条件与自包含细节**：

1. **字母表非退化条件与点质量见证分支（L3, L13）**：
   - 在 L3 明确要求 $|\mathcal{U}|\ge 2$（否则 $|\mathcal{U}|=1$ 时 $T\equiv 0$ 违背正下界）。
   - 在 L13 当 $p=\delta_i$ 时不能仅缩 $p_i$，应引入另一标签 $j\ne i$ 置 $p_u(i)=u, p_u(j)=1-u$ 证得 $C_i\ge k+1$；此时 $p_i=q_i=1$，倾斜界仍退化为 $t^{k+1}\mathbb{E}[t^{-T}]\le 1\Rightarrow \mathbb{E}[T]\ge k+1=(d+\alpha q_i)/p_i$。
2. **补证 $\mu\asymp_k 1/\lambda$ 并用 T1 自包含替代外部 CFTP 提议器（L15）**：
   - **补证 $\frac{k}{e\lambda}\le \mu \le \frac{k}{\lambda}$**：下界同 T1 L158；上界由 Poisson 化，令 $G(x)=-\log\Pr(\mathrm{Gamma}(k,1)>x)$，因 $G'(x)/x^{k-1}=\frac{1/(k-1)!}{\sum_{j=0}^{k-1}x^j/j!}$ 严格递减，故 $G(x)/x^k$ 递减。由 $p_i\le\lambda$ 得 $G(p_i t)\ge (p_i/\lambda)^k G(\lambda t)$，求和得 $\Pr(\tau_{\mathrm{Pois}}>t)=\exp(-\sum_i G(p_i t))\le \exp(-G(\lambda t))=\Pr(\mathrm{Gamma}(k,1)>\lambda t)$，积分即得 $\mu\le k/\lambda$。
   - **仓内自包含替换**：直接以 T1 批倍增采样器生成精确 $q_k$ 提议。由 T1 L57，对 $n_j=2^j n_0$（$n_0 < 2(k+4k^2/\lambda)$），单批失败率 $\rho_{n_j}\le 2^{-j}\cdot\frac{5}{12}$，故前 $j$ 批全失败概率 $\le (\frac{5}{12})^j 2^{-j(j-1)/2}$，对**任意** $s\ge 1$ 皆有 $\|K\|_s\le C_{k,s}/\lambda=O_{k,s}(\mu)$，彻底消除对外部 CFTP 论文的证明依赖。
3. **门矩求和区间 $0<\beta/s<1$ 与准范数单调方向 $t=\alpha-s<k$（L22, L27）**：
   - 在 L22 显式注明 $w=(\mu/k)p_i\in(0,1]$（因首次 $k$-碰撞停时处每标签计数 $\le k$）且 $s\ge 1>\beta\Rightarrow \beta/s\in(0,1)$，从而 $\sum_{\ell\ge 1}e^{-(w/s)(\ell-1)}\ell^{-\beta/s}\le 2+(s/w)^{1-\beta/s}\Gamma(1-\beta/s)\le C_{\alpha,s}w^{-1+\beta/s}$（末步用 $w\le 1$）。
   - 在 L27 显式指出 $s\ge 1>\beta \Rightarrow t:=\alpha-s=k+\beta-s<k$，分三情形验证 $\lambda^t\le Z_t$：(i) $0<t<k$ 时置 $a_i=p_i/Z_t^{1/t}\le 1$，有 $\sum a_i^k\le \sum a_i^t=1$；(ii) $t=0$ 时 $1\le Z_0$；(iii) $t<0$ 时由 $p_{\max}\le\lambda$ 取负幂反向得 $\lambda^t\le p_{\max}^t\le Z_t$。
4. **复解析障碍的显式圆盘反证与点质量分支（L47, L49）**：
   - 在 L47 显式取 $\delta:=\min((1-p_j)e^s-1,\,p_j)>0$。对 $|z|\le\delta$ 有 $|1-z|\le(1-p_j)e^s$ 且 $|z|\le p_j$，由 Weierstrass M 判别法，$F(z)=\sum_{u,v}a_{u,v}(1-z)^u z^v$ 在 $D(0,\delta)$ 解析且在实区间 $(0,\delta)$ 上等于 $q_i(z)$：
     - 若 $i\ne j$（$r_i>0$），$F(0)=r_i^\alpha/Z_\alpha(r)>0$，于是在 $0$ 的某邻域内 $z^\alpha=(1-z)^\alpha(\frac{r_i^\alpha}{F(z)}-Z_\alpha(r))$ 解析且在 $(0,\delta)$ 非零；
     - 若 $i=j$，$F(0)=0\ne 1$，于是在 $0$ 的某邻域内 $z^\alpha=(1-z)^\alpha\frac{Z_\alpha(r)F(z)}{1-F(z)}$ 解析且在 $(0,\delta)$ 非零。
     两情形均推出存在整数 $M\ge 0$ 与 $c_M\ne 0$ 使 $z^\alpha/z^M\to c_M$ ($z\downarrow 0$)，强迫 $\alpha=M\in\mathbb{Z}_{\ge 0}$，矛盾。
   - 在 L49 单独注明点质量 $p_{\min}=1$ 时 $T=k+1$ a.s.（任意 $s>0$ 均有 $\mathbb{E}[e^{sT}]<\infty$）；对 $p_{\min}\in(0,1)$ 取 $0<s_0<-\log(1-p_{\min})$，由 $C\le k+\mathrm{Geom}(p_{\min})$ 与控制收敛定理得 $s\mapsto\mathbb{E}[e^{sC}\mathbf{1}_{\mathrm{fail}}]$ 在 $[0,s_0]$ 连续且在 $0$ 处等于 $1-Z_\alpha<1$。

---

## 3. `FIXED_ALPHABET_DEADLINE_MINIMAX_20261204.md` (T4) & `DEADLINE_RESIDUAL_20261204.md` (T5)

- **T4（VERIFIED）**：全部证明零漏洞；唯一微调：L90 的 `choosing h <= min{1/m, D/(4mL)}` 改为等号 `h = min{1/m, D/(4mL)}` 以固定正步长。
- **T5（MINOR FIX NEEDED）**：核心残差恒等式、挂起门残差、头部投影审计、Bernoulli-KL 界与二阶配对恒等式全数通过；仅 Gamma 阶乘包络（L171–179）漏写前提 **$n\ge k=\lfloor\alpha\rfloor$**（否则 $(n)_\alpha=\Gamma(n+1)/\Gamma(n+1-\alpha)$ 分母落入非正实轴）。严格修复：在 L171 显式加入 $n\ge k=\lfloor\alpha\rfloor$，并在 L176 注明当 $m=k$ 时 $k+1-\alpha=d\in(0,1)\Rightarrow \Gamma(m+1-\alpha)=\Gamma(d)>0$；对 $g_{k+1}$ 求导时设 $n\ge k+1$（$n=k$ 时 $L\equiv 0$ 结论平凡）。

---

## 4. `DEPTH_THEORY.md` (D1–D7) — **GAP FOUND（4 处实质缺陷与完整修复）**

### 缺陷 1（实质性数学错误）：§3 / D7（L41–43，$\theta<b$ 时 $M\to\infty$ 的时钟项极限）
- **原错误**：原文声称 $\theta<b$ 时 `simple` 的时钟项满足 $\mathbb{E}[T_{\mathrm{clock}}]\sim M^{1/\gamma}=o(M)$，从而 `simple/floor` $\to \theta(b)/Z_b(p)$，存在胜出当且仅当 $Z_b(p)>\theta(b)$。
- **为什么错**：由 `simple_joint_gate/DESIGN.md` L15，simple gate 对**同一标签的重复票据必须按 attempt-ID 顺序排队**，仅不同标签间并发。对任意固定正原子 $i$（$p_i>0$，特别是众数 $p_1$），前缀中落到标签 $i$ 的尝试票数约为 $(M/a_c)p_i$，每张票有严格正均值 $\mu_i^{\mathrm{II}}=\mathbb{E}[\min(\mathrm{Exp}(p_i),H)]>0$、$\mu_i^{\mathrm{I}}>0$，故标签 $i$ 的顺序时间轴 $S_i$ 满足
  $$\frac{S_i}{M}\xrightarrow{\text{a.s.}} c_i := \frac{p_i}{a_c}\Big[(1-p_I)\mu_i^{\mathrm{II}} + p_I p_i\mu_i^{\mathrm{I}}\Big] > 0 \implies \liminf_{M\to\infty}\frac{\mathbb{E}[T_{\mathrm{clock}}]}{M}\ge \max_i c_i > 0.$$
  时钟项是线性 $\Theta(M)$，**绝非 $o(M)$**！（L66 的数值算例因带偏移 $r_0=300$ 使 $p_{\max}$ 极小，才在 $M=1024$ 暂时掩盖该线性项。）
- **严格修复**：在固定 $p$（$\theta<b$）与固定 $L>0$ 下，尾部稀疏票最大值虽为 $O(M^{1/\gamma})=o(M)$，但头部排队使 $\mathbb{E}[T_{\mathrm{clock}}]/M \to \max_i c_i > 0$。渐近胜出的充要条件必须改为 $\text{candidate per output} + \max_i c_i < \text{floor per output}$。

### 缺陷 2（D3 上界错误与零缺口修复）：§2.1（L23–28）
- **原错误**：L26 忽略当 $m_i(Y)\ge 2$ 时 $d_i(Y)=\lceil\alpha m_i(Y)\rceil-\alpha m_i(Y)$ 可严格大于 $d=1-b$（例如 $\alpha=1.6, m_i=2$ 时 $d_i=0.8 > 0.4=d$），且未写明期望是对固定 $\hat{p}_n$ 下的 $Y\sim\hat{q}_n^{\otimes M}$ 取。
- **D3 零缺口修复证明**（仅需 $\inf_n Z_\alpha(\hat{p}_n)>0$ 且 $Z_b(\hat{p}_n)\to\infty$，对 $\theta\ge b$ 的经验律 a.s. 成立）：
  给定 $\hat{p}_n$，因 $\max_j \frac{\alpha\hat{q}_{n,j}}{\hat{p}_{n,j}}\le \frac{\alpha}{Z_\alpha(\hat{p}_n)}$，有 $Md\frac{Z_b(\hat{p}_n)}{Z_\alpha(\hat{p}_n)}\le \mathrm{floor\_sup}(\hat{p}_n)\le Md\frac{Z_b(\hat{p}_n)}{Z_\alpha(\hat{p}_n)}+\frac{2\alpha M}{Z_\alpha(\hat{p}_n)}$。
  - **下界**：任取 $x>0$，记 $R_n(x)=\{i:0<\hat{p}_{n,i}\le x\}$ 与 $\hat{Q}_n(x)=\sum_{i\in R_n(x)}\hat{q}_{n,i}\le x^b/Z_\alpha(\hat{p}_n)$。令 $E_i$ 为“$i$ 在 $Y_{1:M}$ 中恰出现一次且其余 $M-1$ 坐标均落于 $R_n(x)^c$”（互斥，且其上 $m_i=1\Rightarrow d_i=d$）：
    $$\mathbb{E}_Y[\mathrm{LW}(Y)\mid\hat{p}_n]\ge (1-\hat{Q}_n(x))^{M-1}\frac{Md}{Z_\alpha(\hat{p}_n)}\sum_{i\in R_n(x)}\hat{p}_{n,i}^b.$$
    又 $|\{i:\hat{p}_{n,i}>x\}|\le 1/x\Rightarrow \sum_{\hat{p}_{n,i}>x}\hat{p}_{n,i}^b\le 1/x$。先令 $n\to\infty$ 再令 $x\downarrow 0$ 得 $\liminf \ge 1$。
  - **上界**：利用 $d_i(Y)\in[0,1)$ 拆分 $m_i=1$ 与 $m_i\ge 2$：
    $$\mathbb{E}[d_i(Y)\mathbf{1}\{m_i\ge 1\}]\le dM\hat{q}_{n,i}+\binom{M}{2}\hat{q}_{n,i}^2,\qquad \mathbb{E}[\mathbf{1}\{m_i\ge 1\}\alpha M\hat{q}_{n,i}]\le \alpha M^2\hat{q}_{n,i}^2.$$
    因 $2\alpha-1=1+2b>1$，有 $\sum_i\frac{\hat{q}_{n,i}^2}{\hat{p}_{n,i}}=\frac{Z_{2\alpha-1}(\hat{p}_n)}{Z_\alpha(\hat{p}_n)^2}\le Z_\alpha(\hat{p}_n)^{-2}=O(1)$，故 $\limsup\le 1$。合得 $\mathbb{E}_Y[\mathrm{LW}(Y)\mid\hat{p}_n]/\mathrm{floor\_sup}(\hat{p}_n)\to 1$ a.s.。$\square$

### 缺陷 3（D5 漏因子与零缺口修复）：§2.2（L29–35）
- **原错误**：L31 漏乘 Type-II 分支概率 $(1-p_I)$，缺 Wald 恒等式处理随机停时 $N_{\mathrm{att}}\sim\mathrm{NegBin}(M,a_c)$，且混淆稀疏输出孤立与稀疏尝试票孤立。
- **D5 零缺口修复证明**：
  记第 $t$ 次尝试的标签、时长与成功指示为 $(I_t, W_t, \mathrm{Succ}_t)$（i.i.d.），$N_{\mathrm{att}}=\inf\{m:\sum_{t=1}^m\mathrm{Succ}_t=M\}$，预提议成本 $O(M/a_c+B)=O(1)=o(Z_b(\hat{p}_n))$，且 $\max_{t\le N_{\mathrm{att}}}W_t\le T_{\mathrm{clock}}\le \sum_{t=1}^{N_{\mathrm{att}}}W_t$：
  - **上界**：由 Wald 恒等式（$N_{\mathrm{att}}$ 为停时、$\mathbb{E}N_{\mathrm{att}}=M/a_c<\infty$、$W_t\ge 0$），
    $$\mathbb{E}[T_{\mathrm{clock}}\mid\hat{p}_n]\le \frac{M}{a_c}\mathbb{E}[W_1]=\frac{M}{a_c}\sum_i\hat{p}_{n,i}\Big[(1-p_I)\big(\Gamma(d)L^b\hat{p}_{n,i}^{b-1}-O(L)\big)+O(p_I L)\Big]=\frac{MZ_b(\hat{p}_n)}{Z_\alpha(\hat{p}_n)}+O(1).$$
  - **下界**：对任意 $x>0$，记 $\hat{P}_n(x)=\sum_{\hat{p}_{n,i}\le x}\hat{p}_{n,i}$，$A_{<t}=\{\forall s<t, I_s\notin R_n(x)\}$，$A_{>t}=\{\forall s\in(t,N_{\mathrm{att}}], I_s\notin R_n(x)\}$。互斥事件 $\{t\le N_{\mathrm{att}}, I_t\in R_n(x), A_{<t}\cap A_{>t}\}$ 上有 $T_{\mathrm{clock}}\ge W_t$。由条件独立性 $\Pr(A_{>t}^c\mid K_{t-1},\mathrm{Succ}_t)\le\frac{M}{a_c}\hat{P}_n(x)$ 及 Cauchy–Schwarz $\sum_t\Pr(t\le N_{\mathrm{att}}, A_{<t}^c)\le \frac{M+1}{a_c}\sqrt{\frac{M}{a_c}\hat{P}_n(x)}$，得
    $$\mathbb{E}[T_{\mathrm{clock}}\mid\hat{p}_n]\ge \Big(1-\frac{M}{a_c}\hat{P}_n(x)\Big)\Big(1-2\sqrt{\frac{M}{a_c}\hat{P}_n(x)}\Big)\frac{M}{a_c}\mathbb{E}[W_1\mathbf{1}\{I_1\in R_n(x)\}].$$
    先令 $n\to\infty$（$\hat{P}_n(x)\to P(x)$），再令 $x\downarrow 0$（$P(x)\to 0$），即证 $\mathbb{E}[\mathrm{simple}\mid\hat{p}_n]/\mathrm{floor\_sup}(\hat{p}_n)\to 1/d$ a.s.，与 $L$ 无关。$\square$

### 缺陷 4（§1/D1 细节与有限词表 vs 增长/无限支撑分界）：L10–17, L44–47
- L11 需经 Poisson 化 + 路径单调去 Poisson 化 + 方差界 $\mathrm{Var}(S_{\mathrm{Pois}(n)})=O(n^{\max(\theta,2b)}\log n)=o(n^{2\theta})$（因 $b<\theta$）升级为 a.s. 收敛；L15（$\theta<b$）由凹 Jensen $\mathbb{E}[\hat{p}_{n,i}^b]\le p_i^b$ 补证 $L^1$ 收敛；并补充临界分支 $\theta=b$ 时 $Z_b(\hat{p}_n)\sim Ab\log n\to\infty$。
- **有限词表 vs 无限支撑严格声明**：在任意固定有限词表 $|\mathrm{supp}(p)|\le K$ 上，$Z_b(p)\le K^{1-b}<\infty$ 恒成立，期望永不发散；发散仅针对无限支撑（$\theta\ge b$）或深度 $n\to\infty$ 的增长支撑序列。

---

# Part II：两条新收口定理的零缺口完整证明

---

## Theorem Z（重尾 $\mathrm{Zipf}(\theta)$ 硬预算极小极大率）

### 定理陈述
固定可计算非整数 $\alpha = k + \beta > 1$（$k=\lfloor\alpha\rfloor\ge 1,\,\beta\in(0,1),\,d=1-\beta$）、尾指数 $\theta\in(0,1)$ 与尺度 $A\ge 1$，记 $\rho:=\alpha-\theta > 0$。定义 $\mathbb{N}$ 上的重尾分布类
$$\mathcal{P}_{\theta,A} := \Big\{p\text{ on }\mathbb{N} : p_{(r)} \le (A/r)^{1/\theta}\ \forall r\ge 1\Big\} = \Big\{p\text{ on }\mathbb{N} : \nu_p(x):=|\{i:p_i>x\}|\le A x^{-\theta}\ \forall x>0\Big\}.$$
（两定义严格等价：若 $\nu_p(x)\le Ax^{-\theta}$，对 $p_{(r)}>0$ 令 $x=p_{(r)}-\epsilon\uparrow p_{(r)}$ 得 $r\le A p_{(r)}^{-\theta}$；反之若 $p_{(r)}\le (A/r)^{1/\theta}$，对 $r=\nu_p(x)\ge 1$ 有 $x<p_{(r)}\le (A/r)^{1/\theta}\Rightarrow r<Ax^{-\theta}$。）

1. **下界（全算法 + 选择性弃权）**：对任意硬预算随机化算法（最多消耗 $n\ge 1$ 次 IID 抽样，允许自适应停时、已知 $(\theta,A)$、已知标签编号、输出未见标签，并允许以一致交付率 $\inf_{p\in\mathcal{P}_{\theta,A}}\Pr_p(E)\ge c_0\in(0,1]$ 弃权），存在仅依赖 $(\alpha,\theta)$ 的常数 $c_{\alpha,\theta}>0$，使得对一切 $n\ge 1$，
   $$\sup_{p\in\mathcal{P}_{\theta,A}}\mathrm{TV}\big(\mathcal{L}_p(Y\mid E),\,q_\alpha(p)\big) \ge c_{\alpha,\theta}\min\big\{1,\,A c_0^{\rho} n^{-\rho}\big\} = \Omega_{\alpha,\theta,A,c_0}\big(n^{-(\alpha-\theta)}\big).$$
2. **上界（参数无关截断 `Wald-Stopped`，全三区域零对数因子）**：将 T2 的精确 `Wald-Stopped` 算法（使用 T1 批采样器作 $q_k$ 提议、$k$-碰撞停时币作 Mendo 门，**完全不知 $\theta,A$**）在硬预算 $n$ 处截断并用任意有效回退补齐。存在仅依赖 $(\alpha,\theta,A)$ 的常数 $C_{\alpha,\theta,A}<\infty$，使得在**全部三个区域**
   $$\text{(i) }\rho>1\text{（有限均值）},\qquad \text{(ii) }\rho=1\text{（临界无穷均值）},\qquad \text{(iii) }0<\rho<1\text{（无穷均值）}$$
   下，对一切 $n\ge 1$ 均一致成立（**$\rho=1$ 临界处亦严格无 $\log n$ 因子**）：
   $$\sup_{p\in\mathcal{P}_{\theta,A}}\mathrm{TV}\big(P_{\mathrm{out}},\,q_\alpha(p)\big) \le \sup_{p\in\mathcal{P}_{\theta,A}}\Pr_p(T>n) \le C_{\alpha,\theta,A}\, n^{-(\alpha-\theta)}.$$

### 完整证明

#### 第一部分：下界
令 $m=\lfloor\alpha\rfloor+2$，$D:=-\Delta_1^m(x^\alpha)(0)>0$（因 $\frac{d^m}{dx^m}x^\alpha$ 恰含唯一负因子 $\beta-1<0$，且 $r^{\alpha-m}\cdot r^{m-1}=r^{\alpha-1}$ 在原点可积），$L:=\sum_{j=0}^m\binom{m}{j}j^\alpha$。固定 $\eta:=\min\{\frac{1}{4},\frac{D}{4L}\}$，取 $c\in(0,1]$ 使 $e^c-1\le\eta$ 且 $c^\alpha\le\eta$。记 $u:=cc_0\in(0,1]$，$h:=u/m$。

**情形 A：$A(n/u)^\theta \ge 2$。**
置 $s := \min\{\lfloor A(n/u)^\theta\rfloor - 1,\,\lfloor (n/c_0)^\alpha\rfloor\}$。核验三条性质：
1. 因对一切 $x\ge 2$ 有 $\lfloor x\rfloor -1\ge x/3\ge 1$ 且 $(n/c_0)^\alpha\ge 1\Rightarrow \lfloor(n/c_0)^\alpha\rfloor\ge\frac{1}{2}(n/c_0)^\alpha\ge 1$，有 $s\ge 1$ 且 $s\ge\min\{\frac{1}{3}A(n/u)^\theta,\frac{1}{2}(n/c_0)^\alpha\}$；
2. $s+1\le A(n/u)^\theta \iff u/n\le (A/(s+1))^{1/\theta}$；
3. $s(c_0/n)^\alpha \le 1$。

构造 $(s+1)$-原子分布族：标签 $0$ 权重 $1$，标签 $1,\dots,s$ 权重 $z_i/n$，其中 $z_i=h J_i$，$J_i\stackrel{\mathrm{i.i.d.}}{\sim}\mathrm{Bin}(m,1/2)$。总权重 $S=1+\sum_{j=1}^s z_j/n\ge 1$，$p_0=1/S$，$p_i=(z_i/n)/S$。因 $u/n\le 1$，$p_{(1)}=p_0\le 1\le A^{1/\theta}$；对 $2\le r\le s+1$，$p_{(r)}\le u/n\le (A/(s+1))^{1/\theta}\le (A/r)^{1/\theta}$；对 $r>s+1$，$p_{(r)}=0$。故网格上每个 $p$（含任意坐标置 $z_i=0$）均属于 $\mathcal{P}_{\theta,A}$。

固定 $i\in\{1,\dots,s\}$ 与 $z_{-i}$，记 $z=z_i\in[0,u]$，$S_0=1+\sum_{j\ne i}z_j/n\ge 1$，$M(z):=(1+z/(nS_0))^n$，$D_i:=1+n^{-\alpha}\sum_{j\ne i}z_j^\alpha$。将算法补齐为恰读 $n$ 个样本，则
$$G_i(z):=M(z)\Pr_p(Y=i,E),\qquad G(z):=M(z)\Pr_p(E)$$
均为 $z$ 的非负系数多项式，且逐项系数不超过 $M(z)$。
1. 由 $G(0)=\Pr_{p|_{z_i=0}}(E)\ge c_0$ 及 $t\mapsto e^t-1$ 在 $[0,c]$ 凸性：
   $$1\le \frac{G(z)}{G(0)}\le 1+\frac{M(z)-1}{c_0}\le 1+\frac{e^{cc_0}-1}{c_0}\le 1+(e^c-1)\le 1+\eta.$$
2. 由性质 3，$n^{-\alpha}\sum_{j=1}^s z_j^\alpha\le s n^{-\alpha}c^\alpha c_0^\alpha\le c^\alpha\le\eta\le\frac{1}{4}$，故 $1\le D_i\le 2$，且
   $$G(z)q_i(z)=\frac{n^{-\alpha}G(0)}{D_i}z^\alpha H(z),\qquad H(z):=\frac{G(z)/G(0)}{1+n^{-\alpha}z^\alpha/D_i}\in\big[(1+\eta)^{-1},1+\eta\big]\implies |H(z)-1|\le\eta.$$
3. 取 $m$ 阶前向差分：$\Delta_h^m(z^\alpha)(0)=-Dh^\alpha$，$|\Delta_h^m(z^\alpha(H(z)-1))(0)|\le \eta L h^\alpha\le\frac{D}{4}h^\alpha$，而 $\Delta_h^m G_i(0)\ge 0$（非负系数多项式），故 $\Delta_h^m(Gq_i)(0)\le -\frac{n^{-\alpha}G(0)}{2D_i}Dh^\alpha$。两式相减并用 $D_i\le 2$、$G(jh)\le(1+\eta)G(0)$，消去 $G(0)>0$ 得：
   $$\mathbb{E}_{J_i}\big|\Pr_p(Y=i\mid E)-q_i\big|\ge \frac{D(c/m)^\alpha}{4(1+\eta)2^m}c_0^\alpha n^{-\alpha}=:2c'_\alpha c_0^\alpha n^{-\alpha}.$$
4. 对 $J_{-i}$ 取期望并对 $i=1,\dots,s$ 求和乘 $\frac{1}{2}$（允许输出未见标签时总变差仍 $\ge\frac{1}{2}\sum_{i=1}^s|\Pr(Y=i\mid E)-q_i|$）：
   $$\mathbb{E}_J\big[\mathrm{TV}(\mathcal{L}_p(Y\mid E),q_\alpha(p))\big]\ge c'_\alpha s c_0^\alpha n^{-\alpha}\ge \frac{c'_\alpha}{3}\min\big\{1,\,A c_0^\rho n^{-\rho}\big\}$$
   （因 $c\in(0,1]\Rightarrow c^{-\theta}\ge 1$）。

**情形 B：$1\le n < n_0:=\lceil u(2/A)^{1/\theta}\rceil$。**
此时 $n_0\le 2u(2/A)^{1/\theta}=2cc_0(2/A)^{1/\theta}$ 且 $A(n_0/u)^\theta\ge 2$。由预算单调性与情形 A，最坏条件 TV 至少为
$$\frac{c'_\alpha}{3}\min\big\{1,\,A c_0^\rho n_0^{-\rho}\big\}\ge \frac{c'_\alpha}{3}\min\big\{1,\,(2c)^{-\rho}2^{-\rho/\theta}A^{1+\rho/\theta}\big\}\ge c_{\alpha,\theta}\min\big\{1,\,A c_0^\rho n^{-\rho}\big\}$$
（$c_0^\rho$ 精确抵消且 $A\ge 1$）。下界证毕。

---

#### 第二部分：上界（参数无关截断 `Wald-Stopped`，三区域全覆盖且 $\rho=1$ 无 $\log n$）

每轮 $r\ge 1$ 独立执行：(1) 生成精确 $q_k$ 提议 $X_r\sim q_k$（$k=1$ 时 $K_r\equiv 1$；$k\ge 2$ 时用 T1 批采样器，满足 $\|K_r\|_s\le C_{k,s}\mu$，$\frac{k}{e\lambda}\le\mu\le\frac{k}{\lambda}$）；(2) 给定 $X_r=i$，以偏置 $w_i=(\mu/k)p_i\in(0,1]$ 的独立 $k$-碰撞停时币（每币耗 $B_\ell\stackrel{\mathrm{i.i.d.}}{\sim}J_k$）运行 Mendo($\beta$) 门，耗 $L_{\mathrm{gate},r}=\sum_{\ell=1}^{N_{\mathrm{coins},r}}B_\ell$。单轮总耗 $C_r=K_r+L_{\mathrm{gate},r}$，成功率 $A_{\mathrm{acc}}=(\mu/k)^\beta Z_\alpha/Z_k$，总时 $T=\sum_{r=1}^N C_r$（$N\sim\mathrm{Geom}(A_{\mathrm{acc}})$）。由 T5，截断后边际 TV $\le\Pr_p(T>n)$。

##### 引理 Z1（$\mathcal{P}_{\theta,A}$ 上的一致谱下界）
对任意 $p\in\mathcal{P}_{\theta,A}$ 与 $t>1$，取 $R:=\big\lceil(\frac{2\theta}{1-\theta})^{\frac{\theta}{1-\theta}}A^{\frac{1}{1-\theta}}\big\rceil\ge 1$。则
$$\sum_{r=R+1}^\infty p_{(r)}\le A^{1/\theta}\int_R^\infty x^{-1/\theta}\,dx=\frac{\theta}{1-\theta}A^{1/\theta}R^{-(1-\theta)/\theta}\le \frac{1}{2}\implies \sum_{r=1}^R p_{(r)}\ge \frac{1}{2}.$$
由 Hölder 不等式，$Z_t(p)\ge R^{1-t}(\frac{1}{2})^t\ge c_{t,\theta}A^{-\frac{t-1}{1-\theta}}>0$。因而在 $\mathcal{P}_{\theta,A}$ 上一致有 $\mu\le\mu_{\max}(\alpha,\theta,A)<\infty$ 且 $A_{\mathrm{acc}}\ge e^{-\beta}Z_\alpha\ge a_0(\alpha,\theta,A)>0$。$\square$

##### 引理 Z2（全三区域一致单轮尾界——无 $\log$ 因子）
存在常数 $C_1=C_1(\alpha,\theta,A)<\infty$ 使对一切 $p\in\mathcal{P}_{\theta,A}$ 与 $t>0$ 有 $\Pr_p(C_1>t)\le C_1 t^{-\rho}$。

**证明**：仅需证 $t\ge 64\mu_{\max}\ge 64\mu$。拆为 $\Pr(K_1>t/2)+\Pr(L_{\mathrm{gate},X_1}>t/2)$：
1. **提议项**：$k=1$ 时为 $0$；$k\ge 2$ 时取 $s=\rho+1>1$，马尔可夫得 $O(t^{-(\rho+1)})\le O(t^{-\rho})$。
2. **门控项**：令 $u=t/2\ge 32\mu$，$m=\lfloor u/(16\mu)\rfloor\ge 2$（故 $m\ge t/(64\mu)$，$m+1>t/(32\mu)$）。在 $\{N_{\mathrm{coins},i}\le m\}$ 上路径必有 $L_{\mathrm{gate},i}\le\sum_{\ell=1}^m B_\ell$（不需 $B_\ell$ 与币面独立）：
   - **块长和项**：$k=1$ 时为 $0$；$k\ge 2$ 时因 $\mu\ge k\ge 2$，块长 $b_0=\lceil 2\mu\rceil\le 3\mu$，每块成功概率 $\ge 1/2$，故 $B_\ell\preceq b_0 G_\ell$ ($G_\ell\sim\mathrm{Geom}(1/2)$)。令 $r=\lfloor u/b_0\rfloor\ge u/(4\mu)\ge 4m$，由 Hoeffding 得 $\Pr(\sum_{\ell=1}^m B_\ell>u)\le\Pr(\mathrm{Bin}(r,1/2)\le r/4)\le e^{-r/8}\le e^{-t/(64\mu)}\le (\frac{64\rho\mu}{e})^\rho t^{-\rho}$。
   - **币数尾项**：由 T2 L20，$\Pr(N_{\mathrm{coins},i}\ge m+1)\le e^{-w_i m}(m+1)^{-\beta}\le (32\mu)^\beta t^{-\beta}e^{-ap_i}$，其中 $a:=t/(64k)$。令 $g(x)=x^k e^{-ax}$，由 $g'(x)\le kx^{k-1}e^{-ax}$ 与 Tonelli 定理：
     $$\sum_{i=1}^\infty p_i^k e^{-ap_i}\le \int_0^1 kx^{k-1}e^{-ax}\nu_p(x)\,dx\le Ak\int_0^\infty x^{k-\theta-1}e^{-ax}\,dx=Ak\Gamma(k-\theta)a^{-(k-\theta)}.$$
     因 $k\ge 1$ 且 $\theta\in(0,1)$，在全三区域恒有 $k-\theta>0$，故 $\Gamma(k-\theta)<\infty$ 且**绝无对数因子**。乘以 $\frac{(32\mu)^\beta}{Z_k}t^{-\beta}$ 得 $O_{\alpha,\theta,A}(t^{-(k+\beta-\theta)})=O_{\alpha,\theta,A}(t^{-\rho})$。$\square$

##### 几何随机和 $T=\sum_{r=1}^N C_r$（分三区域完证）
对给定 $n\ge 1$，置 $\tilde{C}_r:=C_r\wedge n$ 与 $\tilde{T}:=\sum_{r=1}^N\tilde{C}_r$，则 $\{T>n\}\subseteq\{\exists r\le N: C_r>n\}\cup\{\tilde{T}>n\}$。
- **大跳项（三区域通用）**：因 $\{N\ge r\}\in\mathcal{F}_{r-1}$ 独立于 $C_r$（无需 $C_r\perp F_r$），
  $$\Pr_p(\exists r\le N: C_r>n)\le \sum_{r=1}^\infty \Pr_p(N\ge r)\Pr_p(C_r>n)=\frac{\Pr_p(C_1>n)}{A_{\mathrm{acc}}}\le \frac{C_1}{a_0}n^{-\rho}.$$
- **区域 (iii)（$0<\rho<1$）**：$\mathbb{E}_p[\tilde{T}]=\frac{\mathbb{E}_p[\tilde{C}_1]}{A_{\mathrm{acc}}}\le \frac{C_1}{(1-\rho)a_0}n^{1-\rho}$，一阶马尔可夫即得 $\Pr_p(\tilde{T}>n)\le \frac{C_1}{(1-\rho)a_0}n^{-\rho}$。
- **区域 (ii)（$\rho=1$，精确消除 $\log n$）**：记前 $m$ 轮截断和 $\tilde{T}_m=\tilde{C}_1+F_1\tilde{T}'_{m-1}\le mn<\infty$。平方取期望并利用 $\tilde{T}_{m-1}\le\tilde{T}_m$、$\tilde{C}_1 F_1\le\tilde{C}_1$ 与单调收敛（$m\to\infty$）得精确二阶矩界：
  $$\mathbb{E}_p[\tilde{T}^2]\le \frac{\mathbb{E}_p[\tilde{C}_1^2]}{A_{\mathrm{acc}}}+\frac{2(\mathbb{E}_p[\tilde{C}_1])^2}{A_{\mathrm{acc}}^2}.$$
  由引理 Z2（$\rho=1$），$\mathbb{E}_p[\tilde{C}_1^2]\le 2C_1 n$ 且 $\mathbb{E}_p[\tilde{C}_1]\le 1+C_1\log n$。由二阶马尔可夫及 $\sup_{n\ge 1}\frac{(1+\log n)^2}{n}=\frac{4}{e}<2$：
  $$\Pr_p(\tilde{T}>n)\le \frac{2C_1}{a_0 n}+\frac{2(1+C_1\log n)^2}{a_0^2 n^2}\le \Big(\frac{2C_1}{a_0}+\frac{4(1+C_1)^2}{a_0^2}\Big)\frac{1}{n}=O_{\alpha,\theta,A}(n^{-1}).$$
- **区域 (i)（$\rho>1$）**：取 $s:=\rho+1>2$。对 $\tilde{T}_m=\tilde{C}_1+F_1\tilde{T}'_{m-1}$ 应用 $(a+b)^s\le b^s+c_s(a^s+ab^{s-1})$（$c_s=s 2^{s-2}$）与 Hölder 不等式得 $X\le u+vX^{(s-1)/s}\Rightarrow X\le 2u+(2v)^s$，即
  $$\mathbb{E}_p[\tilde{T}^s]\le \frac{2c_s\,\mathbb{E}_p[\tilde{C}_1^s]}{A_{\mathrm{acc}}}+\Big(\frac{2c_s\,\mathbb{E}_p[\tilde{C}_1]}{A_{\mathrm{acc}}}\Big)^s.$$
  由引理 Z2，$\mathbb{E}_p[\tilde{C}_1^s]\le sC_1 n^{s-\rho}$ 且 $\mathbb{E}_p[\tilde{C}_1]\le 1+\frac{C_1}{\rho-1}=:\mu_1<\infty$。由 $s$ 阶马尔可夫即得 $\Pr_p(\tilde{T}>n)\le O_{\alpha,\theta,A}(n^{-\rho})$。

Theorem Z 全部证毕。$\blacksquare$

---

## Theorem S（精确采样 vs 估计 PMF 采样在边际 TV 与 $M$-输出联合 TV 上的严格分离）

### 定理陈述
固定可计算非整数 $\alpha>1$、$\theta\in(0,1)$ 与 $A\ge 1$，记 $\rho:=\alpha-\theta$。

- **Part (a)（$M=1$ 边际 TV：分离朴素经验插件，当 $\rho>1$）**：
  对朴素插件采样器 $\hat{q}_n^{\mathrm{plug}}(i):=\hat{p}_n(i)^\alpha/\sum_j\hat{p}_n(j)^\alpha$，存在仅依赖 $(\alpha,\theta)$ 的常数 $c_{\alpha,\theta}>0$ 与阈值 $n_1(\alpha,\theta)$，使得对一切 $n\ge 1$，
  $$\sup_{p\in\mathcal{P}_{\theta,A}}\mathrm{TV}\big(\mathbb{E}_p[\hat{q}_n^{\mathrm{plug}}],\,q_\alpha(p)\big) \ge c_{\alpha,\theta}\,n^{-1}$$
  （且对一切 $n\ge n_1(\alpha,\theta)$，仅需 $\mathcal{P}_{\theta,A}$ 中的单个显式二原子律即可达到该下界）。相比之下，由 Theorem Z，当 $\rho>1$ 时截断 `Wald-Stopped` 达到 $O_{\alpha,\theta,A}(n^{-\rho})=o(n^{-1})$。
  *(诚实边界：固定有限支撑上一阶去偏如留一 jackknife 可把 $M=1$ 边际偏差压至 $O(n^{-2})$，故 Part (a) 专指朴素插件，而 Part (b) 在 $M$-输出联合 TV 上一次性分离全部估计器。)*

- **Part (b)（$M$-输出联合 TV：分离一切单次拟合估计 PMF 采样器）**：
  考虑**任意**单次拟合采样器：观测 $X_{1:n}\sim p^{\otimes n}$ 与独立随机性 $U$，构造任意可测估计律 $\hat{q}=\hat{q}(X_{1:n},U)$（含朴素插件、jackknife、阶乘包络、Good–Turing、Bayes 等），再条件独立输出 $Y_{1:M}\stackrel{\mathrm{i.i.d.}}{\sim}\hat{q}$，其无条件联合律为 de Finetti 混合律 $\bar{Q}_M(p):=\mathbb{E}_p[\hat{q}^{\otimes M}]$。
  1. **普适下界（仅需 $\mathcal{P}_{\theta,A}$ 中两个二原子律）**：存在仅依赖 $(\alpha,\theta)$ 的常数 $c'_{\alpha,\theta}>0$，使得对一切 $M\ge 2$、一切 $n\ge 1$ 及任意 $\hat{q}$，
     $$\sup_{p\in\mathcal{P}_{\theta,A}}\mathrm{TV}\big(\bar{Q}_M(p),\,q_\alpha(p)^{\otimes M}\big)\ge c'_{\alpha,\theta}\,\min\Big\{1,\,\frac{M}{n}\Big\}.$$
  2. **与顺序截断 `Wald-Stopped` 的对比**：独立顺序运行 $M$ 次 `Wald-Stopped`（总抽数 $T_M=\sum_{r=1}^M T^{(r)}$）并在硬预算 $n$ 截断：
     - 在上述二原子见证对 $\{p_+,p_-\}$ 上，只要 $n\ge 2\mu_1 M$，即有**指数衰减** $\mathrm{TV}\le\Pr_p(T_M>n)\le e^{-c''_{\alpha,\theta}n}$；
     - 一致在整个无限支撑重尾类 $\mathcal{P}_{\theta,A}$ 上，只要 $\rho>1$ 且 $n\ge 4\mu_* M$（$\mu_*=\sup_{p\in\mathcal{P}_{\theta,A}}\mathbb{E}_p[T^{(1)}]<\infty$），即有
       $$\sup_{p\in\mathcal{P}_{\theta,A}}\mathrm{TV}\big(P_{\mathrm{out},M}^{\mathrm{Wald}},\,q_\alpha(p)^{\otimes M}\big)\le C_{\alpha,\theta,A}\,M n^{-\rho} = O_{\alpha,\theta,A}\Big(\frac{M}{n}\cdot n^{-(\rho-1)}\Big)\ll \frac{M}{n}.$$
       在线性吞吐 $M=\lfloor n/(4\mu_*)\rfloor$ 处，任何单次拟合采样器遭受 $\Omega(1)$ 联合 TV 误差，而截断精确法以 $O(n^{-(\rho-1)})\to 0$ 趋零。

### 完整证明

#### Part (a) 证明
取 $p_2:=\min\{0.3, 2^{-1/\theta}\}\in(0,0.3]$，$p_1:=1-p_2\in[0.7,1)$，核验 $p=(p_1,p_2)\in\mathcal{P}_{\theta,A}$ 对一切 $\theta\in(0,1), A\ge 1$ 成立。记 $\phi(x):=\frac{x^\alpha}{x^\alpha+(1-x)^\alpha}$，由 $\log\frac{\phi}{1-\phi}=\alpha\log\frac{x}{1-x}$ 两次求导得：
$$\phi'(x)=\alpha\frac{\phi(1-\phi)}{x(1-x)},\qquad \phi''(x)=\frac{\alpha\phi(1-\phi)}{x^2(1-x)^2}\Big[\alpha(1-2\phi)-(1-2x)\Big].$$
因 $p_1\ge 0.7>1/2$ 与 $\alpha>1$，有 $\phi(p_1)>p_1\ge 0.7\Rightarrow 2\phi(p_1)-1>2p_1-1\ge 0.4>0$，故 $-\phi''(p_1)>0$（归一化不仅不抵消而且强化负曲率）。取 $\delta=p_2/2$，$I=[p_1-\delta,p_1+\delta]\subset(0,1)$ 严格远离端点，$\phi\in C^\infty(I)$，$M_3=\sup_I|\phi'''|<\infty$。令 $\Delta=\hat{p}_n-p_1$，$G=\{|\Delta|\le\delta\}$；由 Hoeffding 得 $\Pr(G^c)\le 2e^{-2n\delta^2}$，且 $\mathbb{E}[|\Delta|^3]\le (\mathbb{E}[\Delta^4])^{3/4}\le 3n^{-3/2}$。局部 Taylor 展开取期望得
$$\Big|\mathbb{E}_p[\phi(\hat{p}_n)]-\phi(p_1)-\frac{p_1p_2}{2n}\phi''(p_1)\Big|\le \frac{M_3}{2n^{3/2}}+2(1+C_0)e^{-2n\delta^2}.$$
故对一切 $n\ge n_1(\alpha,\theta)$，在该单个二原子律上即有 $\mathrm{TV}\ge \frac{p_1p_2|\phi''(p_1)|}{4n}$；对有限个 $1\le n<n_1(\alpha,\theta)$，由 Theorem Z 在 $\mathcal{P}_{\theta,A}$ 上的非渐近下界得 $\sup_{p\in\mathcal{P}_{\theta,A}}\mathrm{TV}\ge c'_{\alpha,\theta}n_1^{-\rho}\ge c'_{\alpha,\theta}n_1^{-\rho}\cdot n^{-1}$。$\square$

#### Part (b) 证明

##### 引理 M（全 $M\ge 2$ 非渐近二项混合 TV 下界）
设 $M\ge 2$，$\eta\in(0,1/2]$，$q\in[\eta,1-\eta]$，$R\in[0,1]$ 随机，$\bar{P}_M:=\mathbb{E}[\mathrm{Bin}(M,R)]$，$P_M:=\mathrm{Bin}(M,q)$。则存在显式常数 $c_*(\eta)>0$ 使对任意 $\delta_0\in(0,1]$，
$$\mathrm{TV}(\bar{P}_M,P_M)\ge c_*(\eta)\,\min\Big\{\frac{\eta^2}{16},\,M\delta_0^2\Big\}\,\Pr(|R-q|\ge\delta_0).$$

**引理 M 证明**：记 $\tilde{\delta}_0:=\min\{\delta_0,\frac{\eta}{4\sqrt{M}}\}$。
- **情形 1（$2\le M<16/\eta$）**：投影到前两坐标 $(Y_1,Y_2)$，记 $\xi=R-q$。由 $|\mathbb{E}\xi|\le\mathrm{TV}(\bar{P}_2,P_2)$ 与 $|2q\mathbb{E}\xi+\mathbb{E}\xi^2|\le\mathrm{TV}(\bar{P}_2,P_2)$ 得 $\mathbb{E}[\xi^2]\le 3\mathrm{TV}(\bar{P}_2,P_2)$，故 $\mathrm{TV}(\bar{P}_M,P_M)\ge \frac{1}{3}\tilde{\delta}_0^2\Pr(|\xi|\ge\delta_0)\ge\frac{\eta}{48}M\tilde{\delta}_0^2\Pr(|\xi|\ge\delta_0)$。
- **情形 2（$M\ge 16/\eta\ge 32$）**：记 $\sigma=\sqrt{Mq(1-q)}\ge\sqrt{8}$，$\sigma\le\frac{1}{4}\min(Mq,M(1-q))$；置 $a=\lfloor Mq-\sigma\rfloor$，$b=\lceil Mq+\sigma\rceil$，$j=b-1-a$，验证 $11\le a<Mq<b\le M-11$ 且 $\sigma<j<3\sigma$。记 $N=M-1$，$P_+=\Pr(\mathrm{Bin}(N,q)=b-1)$，$P_-=\Pr(\mathrm{Bin}(N,q)=a)$，$P_*=\min(P_+,P_-)$，$\lambda_\pm=P_*/P_\pm\in(0,1]$。定义有界测试函数 $g(s):=\lambda_-\mathbf{1}\{s\le a\}+\lambda_+\mathbf{1}\{s\ge b\}\in[0,1]$ 及 $F(r):=\mathbb{E}_{S\sim\mathrm{Bin}(M,r)}[g(S)]$。由精确 Beta–二项求导公式：
  $$F'(r)=M P_*\Big(\frac{r}{q}\Big)^a\Big(\frac{1-r}{1-q}\Big)^{M-b}\left[\Big(\frac{r}{q}\Big)^j-\Big(\frac{1-r}{1-q}\Big)^j\right].$$
  可见 $F$ 在 $[0,q]$ 严减、在 $[q,1]$ 严增、在 $r=q$ 达严格全局极小（$F(R)-F(q)\ge 0$ 零抵消），故 $\mathrm{TV}(\bar{P}_M,P_M)\ge \min\{F(q\pm\tilde{\delta}_0)-F(q)\}\Pr(|R-q|\ge\delta_0)$。对 $|t|\le\tilde{\delta}_0\le\frac{\eta}{4\sqrt{M}}$ 分别界定三因子：
  1. **Stirling 界**：对 $k\in\{a,b-1\}$，由 Robbins Stirling 界、$\sqrt{\frac{N}{k(N-k)}}\ge\frac{3}{4\sigma}$ 及 $ND_{\mathrm{KL}}(\frac{k}{N}\|q)\le\frac{4\sigma^2}{(31/32)\sigma^2}=\frac{128}{31}$，得 $P_*\ge c_1/\sigma$（$c_1=\frac{3e^{-1/6-128/31}}{4\sqrt{2\pi}}$）；
  2. **幂比因子**：$|t|/q,|t|/(1-q)\le\frac{1}{4\sqrt{M}}<\frac{1}{20}$，由 $\log(1+x)\ge x-x^2$、$|\frac{a}{q}-\frac{M-b}{1-q}|\le\frac{2\sigma}{\eta}$ 与 $\sigma\le\frac{1}{2}\sqrt{M}$，得 $L(t)\ge -\frac{1}{4}-\frac{1}{16}=-\frac{5}{16}\Rightarrow e^{L(t)}>1/2$；
  3. **差分因子**：令 $x=1+\frac{t}{q},y=1-\frac{t}{1-q}$，$|x-y|=\frac{|t|}{q(1-q)}$ 且 $\min(x,y)\ge 1-\frac{1}{4\sqrt{M}}$，故 $|x^j-y^j|\ge \frac{|t|}{q(1-q)}\cdot\sigma(1-\frac{1}{4\sqrt{M}})^{\frac{3}{2}\sqrt{M}}\ge\frac{\sigma e^{-3/4}}{q(1-q)}|t|\ge \frac{\sigma}{3q(1-q)}|t|$。
  三因子相乘，$\sigma$ 精确抵消：$|F'(q+t)|\ge \frac{2c_1}{3}M|t|$，积分即得 $F(q\pm\tilde{\delta}_0)-F(q)\ge\frac{c_1}{3}M\tilde{\delta}_0^2$。取 $c_*(\eta)=\min\{\frac{\eta}{48},\frac{c_1}{3}\}$ 证毕。$\square$

##### Part (b) 主体证明
1. **二点 Le Cam 下界**：取 $p_2=\frac{1}{2}\min\{\frac{1}{2},2^{-1/\theta}\}\in(0,\frac{1}{4}]$，$p_0=1-p_2\in[\frac{3}{4},1)$，$\Delta_n=\frac{p_2}{2\sqrt{n}}$，置 $p_\pm=(p_0\pm\Delta_n,p_2\mp\Delta_n)\in\mathcal{P}_{\theta,A}$。则 $D_{\mathrm{KL}}(p_+^{\otimes n}\|p_-^{\otimes n})\le \frac{3p_2}{2}\le\frac{3}{8}$，由 Bretagnolle–Huber 得 $1-\mathrm{TV}(p_+^{\otimes n},p_-^{\otimes n})\ge\frac{1}{2}e^{-3/8}>\frac{1}{3}$。又在 $[p_0-\frac{p_2}{2},p_0+\frac{p_2}{2}]$ 上 $\phi'>0$ 连续，故存在 $\eta\in(0,1/2],\kappa>0$ 使 $q_\pm=\phi(p_0\pm\Delta_n)\in[\eta,1-\eta]$ 且 $q_+-q_-\ge 2\kappa/\sqrt{n}$。由此必存在 $p_*\in\{p_+,p_-\}$ 使 $\Pr_{p_*}(|\hat{q}(1)-q_*|\ge\kappa/\sqrt{n})>1/6$。
2. **投影至二项计数应用引理 M**：记 $S_M=\sum_{r=1}^M\mathbf{1}\{Y_r=1\}$。由数据处理不等式与引理 M（$R=\hat{q}(1),\delta_0=\min(1,\kappa/\sqrt{n})$），
   $$\mathrm{TV}(\bar{Q}_M(p_*),q_\alpha(p_*)^{\otimes M})\ge \frac{c_*(\eta)}{6}\min\Big\{\frac{\eta^2}{16},\,\frac{\kappa^2 M}{n}\Big\}=c'_{\alpha,\theta}\min\Big\{1,\,\frac{M}{n}\Big\}.$$
3. **顺序截断 `Wald-Stopped` 上界**：
   - 在 $\{p_+,p_-\}$ 上（最小原子 $\ge p_2/2>0$），由 T2 有限支撑指数矩与 Cramér–Chernoff，当 $n\ge 2\mu_1 M$ 时 $\Pr_p(T_M>n)\le e^{-c''_{\alpha,\theta}n}$。
   - 一致在全类 $\mathcal{P}_{\theta,A}$ 上（$\rho>1$，设 $n\ge 4\mu_* M$）：
     - 若 $1<\rho<2$，截断 $\tilde{T}^{(r)}=T^{(r)}\wedge n$：大跳 $\le C_0 Mn^{-\rho}$；由 $\mathrm{Var}(\tilde{T}^{(1)})\le \frac{2C_0}{2-\rho}n^{2-\rho}$ 与 Chebyshev 得 $\Pr(\sum\tilde{T}^{(r)}>n)\le \frac{32C_0}{9(2-\rho)}Mn^{-\rho}$。
     - 若 $\rho\ge 2$，取 $m=\lceil\rho\rceil+1\ge 3$，$y=\frac{n}{4m}$，$\tilde{T}^{(r)}=T^{(r)}\wedge y$，$X_r=\tilde{T}^{(r)}-\mathbb{E}\tilde{T}^{(r)}\le y$，$t=\frac{3n}{4}$。大跳 $\le C_0(4m)^\rho Mn^{-\rho}$；对 $X_r$ 用自包含 Bennett 界 $\mathbb{E}[e^{\lambda X_r}]\le\exp(\frac{e^{\lambda y}}{y^2}\mathrm{Var}(X_r))$（置 $e^{\lambda y}=ty/V_M$）得 $\Pr(\sum X_r>t)\le(\frac{eV_M}{ty})^{t/y}$。因 $V_M\le C_2 M(1+\log n)$、$t/y=3m$、$M\le n/(4\mu_*)$ 且 $3m+1-\rho\ge 2\rho+4>0$，右端 $\le C''_{\alpha,\theta,A}Mn^{-\rho}$。

Theorem S 全部证毕。$\blacksquare$

---

## 交叉索引：批次反转型定理 1 耦合修复与异质置信下界口径

已在 [AGY_RESEARCH_REVIEW.md](file:///Users/yang/projects/ICML_2027/results/local_runs/g4-oral-wave2-20261205/AGY_RESEARCH_REVIEW.md) 完成同步修复（响应 [DOTS_AGY_REVIEW_20261205.md](file:///Users/yang/projects/ICML_2027/results/local_runs/g4-oral-wave2-20261205/DOTS_AGY_REVIEW_20261205.md)）：
1. 将原同分位耦合修正为**移位分位耦合** $D_i=F_{D_i}^{-1}(U_i),\,\tilde{C}_i=F_{A_i}^{-1}((U_i+\delta_i)\bmod 1)$（验证 `Pois(2)` vs `Pois(1)` 反例与 `1.5B` holdout-128 全网格 $k=1\dots k_{\text{hi}}$ 精确一致至 10 位有效数字）；
2. 将异质前缀池化下界由单参数 Clopper–Pearson 升级为精确无条件**二元 KL-Chernoff 反演**（四组 $M=4096, \alpha=1.25$ 联合 99% 胜幅 `+0.8519 pp` / `+7.7788 pp` / `+7.0402 pp` / `+13.1761 pp` 全部复现至 4 位小数）。
