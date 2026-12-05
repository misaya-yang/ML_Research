# NOVELTY：逐条对照已有文献（2026-12-05 EST）
只列核实过存在的文献。**2026-12-05 11:20 更新：已读 ICLR'27 #31517 修订版全文（含附录 A–F），逐条复核见 ICLR_FULLTEXT_CHECK.md；下表已按全文更新。**

## 文献
- [KO94] Keane & O'Brien, A Bernoulli factory, ACM TOMACS 4(2):213–219, 1994. https://doi.org/10.1145/175007.175019
- [NP05] Nacu & Peres, Fast simulation of new coins from old, Ann. Appl. Probab. 15(1A):93–115, 2005. https://arxiv.org/abs/math/0309222
- [HNP11] Holtz, Nazarov & Peres, New coins from old, smoothly, Constr. Approx. 33:331–363, 2011. https://arxiv.org/abs/0808.1936
- [LKPR11] Łatuszyński, Kosmidis, Papaspiliopoulos & Roberts, Simulating events of unknown probabilities via reverse time martingales, RSA 38(4):441–452, 2011. https://doi.org/10.1002/rsa.20333
- [Men19] Mendo, An asymptotically optimal Bernoulli factory for certain functions that can be expressed as power series, SPA 129(11):4366–4384, 2019. https://arxiv.org/abs/1612.08923
- [GS12] Goyal & Sigman, On simulating a class of Bernstein polynomials, ACM TOMACS 22(2):12, 2012. https://doi.org/10.1145/2133390.2133396
- [Hub16] Huber, Nearly optimal Bernoulli factories for linear functions, CPC 25(4):577–591, 2016. https://arxiv.org/abs/1308.1562
- [HubBook] Huber, Perfect Simulation, CRC Press, 2016. https://www.taylorfrancis.com/books/mono/10.1201/b19235/perfect-simulation-mark-huber
- [PW96] Propp & Wilson, Exact sampling with coupled Markov chains…, RSA 9:223–252, 1996. https://onlinelibrary.wiley.com/doi/10.1002/(SICI)1098-2418(199608/09)9:1/2%3C223::AID-RSA14%3E3.0.CO;2-O
- [DE22] Morina, Łatuszyński, Nayar & Wendland, From the Bernoulli factory to a dice enterprise via perfect sampling of Markov chains, Ann. Appl. Probab. 2022. https://doi.org/10.1214/21-aap1679 （arXiv 1912.09229）
- [DHKN] Dughmi, Hartline, Kleinberg & Niazadeh, Bernoulli factories and black-box reductions in mechanism design（STOC'17；J. ACM 版）. https://arxiv.org/abs/1703.04143
- [CALM] Shao et al., Continuous Autoregressive Language Models, arXiv 2510.27688, 2025. https://arxiv.org/abs/2510.27688
- [KD] Karan & Du, Reasoning with Sampling: Your Base Model is Smarter Than You Think, arXiv 2510.14901（ICLR 2026 版本按 #31517 rebuttal 的说法）. https://arxiv.org/abs/2510.14901
- [ICLR] Exact Probability Powering from Samples Alone at the Collision Scale, ICLR'27 submission #31517. https://acceptodds.com/papers/iclr2027-31517
- [Hal39] Halmos, Invariants of certain stochastic transformations: the mathematical theory of gambling systems, Duke Math. J. 5(2):461–478, 1939. https://doi.org/10.1215/s0012-7094-39-00538-7
- [GHP07] Gnedin, Hansen & Pitman, Notes on the occupancy problem with infinitely many boxes, Probab. Surveys 4:146–171, 2007. https://doi.org/10.1214/07-ps092
- [FKZ13] Foss, Korshunov & Zachary, An Introduction to Heavy-Tailed and Subexponential Distributions, 2nd ed., Springer 2013. https://doi.org/10.1007/978-1-4614-7101-1

## 背景定位（这条线已有什么）
- **Bernoulli 工厂**：存在性由 [KO94] 刻画；[NP05] 证明快速（指数尾）模拟 ⇔ 实解析；[HNP11] 证明 C^α 光滑 ⇔ 模拟速率 Δ_n(p)^α。f(p)=p^β（β<1）在 0 点不解析、只有 β 阶 Hölder 光滑，所以 p 可以很小时**必然**只有多项式尾。这是我们 n^{−ρ} 型尾巴的经典根源。[GS12] 证明：固定有限样本数能精确模拟的恰好是系数在 [0,1] 的 Bernstein 多项式，所以任何固定预算都不能精确模拟 p^β。
- **p^β 工厂本身**：[Men19] Algorithm 1 取 f(p)=p^a，就是代码里的 power_coin（d_j = a/j），并给出 E[N] = f(p)/p。
- **骰子 → 骰子（多面）**：[DE22] 用 CFTP 对**已知面数**的骰子实现任意有理函数，q_k = p^k/Σp^k 也包括在内；代价随面数增长。
- **仅凭样本做幂采样**：[CALM] 给出精确的两段式方案（k 次一致的拒绝 + 小数部分用 Bernoulli 工厂循环）。[ICLR] 用碰撞映射 CFTP 达到碰撞尺度的 q_k，并在 Sec. 8 用"q_k 采样 + Mendo 硬币（fresh 抽样等于 x）"处理任意 α≥2，即我们的 sample_old。[KD] 是序列级 p^α 的 MCMC，需要似然、是近似方法，设定不同。

## 逐条判定
| 结果 | 判定 | 理由 |
|---|---|---|
| **cftp 对 q_k 精确（P7 §1–2）** | **已知**（ICLR Thm 1、Lemma 6/7、A.6） | 这是 [ICLR] 的主定理（碰撞映射保持 q_k + 从过去组合；据 rebuttal 有 Lean 4 形式化）。可逆性的"重命名"证明在 [ICLR] Sec. 4.2。我们的泊松化证明是独立的另一条路，代码核对和精确枚举是审计工作，都不构成新结果。CFTP 框架来自 [PW96]/[HubBook]；对有限已知面数，[DE22] 已能精确采样 q_k。 |
| **CFTP 指数尾（P1 R3）** | **已知**：ICLR Lemma 10 给出对 p 一致的几何尾，比我们的更强，改为引用 | 见 ICLR_FULLTEXT_CHECK §1 |
| **惰性求值保持分布（P7 §3，引理 2–3）** | **新，但属于工程级论证**（全文无，C.1 只提到 read-once/Fill） | 在 [ICLR] 公开文本中没看到"把 CFTP 延伸与门交错进行"。正确性靠两点：可预测路由 = 独立流（optional skipping，思想见 [Hal39]），以及一个逐路径不变式。都是标准工具，不宜写成主要贡献。 |
| **Theorem E：sample_old 精确 + E[T_old] 恒等式** | **已知 / 已知结果的直接推论** | 两段式精确性：[CALM]（拒绝版）与 [ICLR] Sec. 8（CFTP 版）。E[T_old] = E[K]Z_k/Z_α + Z_{α−1}/Z_α 是 Wald 恒等式加 [Men19] Thm 2（E N = f(p)/p）的一行推论。[ICLR] rebuttal 只给了均匀分布上的阶 max(n^{α−k+1−1/k}, n)，没有这个恒等式，但它算不上新定理。 |
| **Theorem E：interleaved_image_wald（r-碰撞停时门）精确 + 成本上界** | **新，且直接回应 ICLR 的开放问题**：ICLR §8 L534 把"collision scale for fractional powers"列为开放问题，C.1 L1426 断言分数幂没有类似第 k 次出现的停止规则；均匀输入上 Image Θ(n)、§8 方案 Θ(n^{1.25})（实测），与 Lemma W 同阶。原料仍是标准的 | 新点在于：用"x 在第一次 r-碰撞前到达随机 rank"作硬币，偏置为 p_xμ_r/r，其中未知常数 μ_r/r 对所有 x 相同，在归一化中被消去，所以把它喂给 Mendo 得到的仍是 ∝p^α。[Hub16] 的线性工厂需要已知常数 C，[DHKN] 的 Bernoulli race 是另一种机制，都不是这个。证明只用到 Wald 与 [Men19]。成本上界是初等的。 |
| **Z(2)：一致尾 P(T>n) ≤ C n^{−ρ}（三个 ρ 区域，含惰性/回执算法）** | **在此设定下未见先例；方法标准** | [ICLR] 给的是期望成本 ≤ C_k μ_k，以及"必须看到输出 k 次"的逐路径下界，没有看到对重尾类的尾概率界。[HNP11] 的 Δ_n(p)^α 速率针对单枚硬币的 f(p)，是逐点的，不是多类别、对类取上确界的总预算 TV。指数尾不可能的原因由 [NP05] 已知。 |
| **κ 精确常数与"ρ=1 无 log"（P3）** | **具体常数是新的；机制是经典的** | 单大跳 P(S_τ>x) ~ Eτ·P(ξ>x)（[FKZ13]）；ν(x) ~ c x^{−θ} 下出现 Γ(·−θ) 因子是 Karlin 型无穷占位问题的标准现象（[GHP07]）。把两者组合到回执算法的成本上得到 κ，未在文献中见到。属于"已知方法的新应用"。 |
| **Z(1)：任意算法的边际 TV 下界 c·min{1, A c0^ρ n^{−ρ}}** | **新**（ICLR A.8 明说其下界"does not extend to approximate outputs"）；**技术是经典的**，与 ICLR Thm 2 的 ε→0 证据论证同源，必须引用 | 关键事实"预算 n 的算法，其输出概率是非负系数多项式"是 [KO94]/[NP05]/[GS12]/[HNP11] 这一系的基本工具（[HNP11] Result 3 的多项式夹逼）。m 阶差分论证与 [HNP11] 的"速率 ⇒ 光滑"必要性方向同源。可以表述为 [GS12] 不可能性在多类别重尾类上的**定量化**。 |
| **定理 G：M 输出联合 TV ≥ c·min{1, M n^{−ρ}}** | **新（陈述层面）**：ICLR A.8 明说"not an amortized lower bound for multiple outputs"，§8 把跨输出共享样本列为开放问题；技术同 Z(1) | 不相交事件 A_i 加 Le Cam 式求和是标准手法，没查到多输出联合版本。 |
| **S 重述：极小极大 Θ(min{1, M n^{−ρ}})，单次拟合墙只在 ρ>1 时分离** | **新的综合陈述，分量都是标准的** | 下界来自 G，上界来自 Z(2)+顺序截断，单次拟合墙是 Le Cam 两点法。贡献在于纠正原表述，技术深度有限。 |
| **D7′（时钟线性于 M，含匹配上界）** | **不主张新颖** | 更新报酬定理、Wald 恒等式、Fatou，以及"若干和的最大值"的截尾论证，都是教科书工具。它只是对我们自己原 D7 错误结论的更正。 |

## 给论文的建议措辞（如实）
- 精确性：直接引用 [ICLR] 证明 q_k 精确，[Men19] 证明小数阶精确。我们的新增点只写：惰性交错不改变分布（引理 2–3）、停时门硬币 p_xμ_r/r 的 Wald 恒等式，以及由此得到的成本上界。
- 尾与下界：定位为"在仅凭样本、重尾类、总预算 TV 这一设定下，给出匹配的 n^{−ρ} 上下界与精确常数"。必须同时引用 [NP05]/[HNP11]（光滑性决定速率）和 [GS12]（固定预算不可能），说明我们是它们在多类别重尾设定下的定量版本，**不能**声称"首次揭示多项式尾"。
- 未覆盖的风险：没读到 [ICLR] 正文，若其附录已有尾界或多输出联合 TV 结果，上表需要改。CALM 小数段工厂的具体形式没有逐行核对。

## 全文核对后新增的条目
| 结果 | 判定 | 理由 |
|---|---|---|
| Lemma W（X1 用的下界）第 2 步 N_i ≥ ⌈αm_i⌉ | **ICLR Thm 2 论证的推广**（非整数 α、多重数），必须引用 | 第 1 步 score identity 才是我们自己的。而且 Thm 2 的论证直接给出 E N ≥ µ_{⌈α⌉}，它在 α ≥ 1.75 的部分语境上比 LW 更紧（α=2 时 42% 的语境，最多 1.65×），应取 max |
| α∈(1,2) 的所有结论 | 与 ICLR 不重叠 | 论文只定义 α ≥ 2；我们在 α<2 的"ICLR 臂"实际是 CALM/Mendo（k=1），需要改名 |
