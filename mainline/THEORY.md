# 理论推导索引：样本黑盒精确/可认证幂采样

**问题。** 未知可数分布 p，只能抽 IID 原始标签并比较相等（不给 p、logits 或排序）。目标是输出 $q_\alpha(i)=p_i^\alpha/Z_\alpha$，$Z_t=\sum_i p_i^t$。所有 pilot、失败和重试都计抽数。主算法是 **Wald-Stopped**（停时碰撞门 + Mendo 分数币）。

**状态标签。**
- **已证**：解析证明已写进所列文件，尚未经过独立逐行复核。
- **Lean**：有限核心已在 Lean 中编译，无 `sorry`。
- **草稿**：论证已写，但有一步只给了概要。
- **数值**：只有计算或实测支持。
- **开放**：尚无证明。
- **撤回**：已被反例推翻或属过度陈述。

## 当前主张：有限截止与可修订交付

- [有限截止传输定理](../experiments/a1_fractional/budget_hull/ORAL_FINITE_DEADLINE_TRANSPORT.md)：有限分类、未知 IID 源、有序独立输出组；揭示最终精确时，各个有限抽数截止点的交付率上确界。可行表取任意正松弛后可补全；这不意味着按时交付子组条件精确。
- [二元修订锐界](../experiments/a1_fractional/budget_hull/ORAL_CAUSAL_REVISION_COUPLING.md)：固定可计算 `α>γ≥1`，二元单样本修订率超出边际 TV 的最坏主项为 `(α−γ)²/(4C)`；整组锐常数是在公平源处的局部结论。
- [三分类严格下界](../experiments/a1_fractional/budget_hull/ORAL_MULTICATEGORY_REVISION_GAP.md)：均匀三分类下，全部因果规则的低修订率抽数乘积下界高于 Fisher 下界至少 3.19%；首答成本为总成本低阶量时至少 7.18%。不是全局最优值。

## 1 主文定理链

| # | 结论（一句话） | 状态 | 证明文件 |
|---|---|---|---|
| T1 | **整数 k≥2，全 k 逐实例紧阶**：$F_k(p)/12\le \mathrm{OPT}_k(p)\le 265F_k(p)$，常数与 k、p 无关，由一个只依 k 参数化的批算法达到；M 个独立输出的最优均值为 Θ(MF_k) | 已证 | [C1/C6](../Claude_worksapce/theory_pro/C1_C6_INTEGER_PROOF.md) · [联合输出](../Claude_worksapce/theory_pro/P6_JOINT_OUTPUTS.md) |
| T2 | **固定非整数 α，全部抽数矩最优**：对实数 s≥1，$\inf_A E_pT^s\asymp Z_{\alpha-s}/Z_\alpha$，同一个 Wald 对所有 s 达到，s=1 时为 Θ(R)，其中 $R=Z_{\alpha-1}/Z_\alpha$；无限支持时任何通用精确法都没有正指数矩 | 已证 | [矩与指数尾](../Claude_worksapce/theory_extension_20261204/MOMENTS_AND_EXPONENTIAL_TAIL.md) |
| T2a | 门的信息结构：独立匹配位门 $\Theta(m^{1+\beta})$，全标签门 Θ(m)；order-r 停时门的最坏指数公式，r=k 是保证 Θ(R) 的最低阶 | 已证 | [固定 α 分离](../experiments/a1_fractional/THEOREM.md) · [门阶](../Claude_worksapce/theory_pro/gate_theory.md) · [近整](../Claude_worksapce/theory_extension_20261204/FRESH_SPLIT_BARRIER.md) · [固定 β](../Claude_worksapce/theory_extension_20261204/SHARP_FRESH_GATE_GAP.md) |
| T2b | 固定阶 Wald 门的精确均值 $E[T_r]=(C c_r^{-\beta}+rB)/S$，以及 r 何时优于 Mendo 匹配位（r=1） | 已证 | [论文主干](../experiments/a1_fractional/budget_hull/EXACT_PAPER_SPINE_20261204.md) |
| T3a | 最终精确法的早交付：均匀 $U_N$ 中间窗内最优交付率 $\Theta((n/N)^d)$，$d=\lceil\alpha\rceil-\alpha$；硬 raw cap 下，非整数 α 的**条件精确**不存在非零通用规则 | 已证 | [中间窗](../Claude_worksapce/theory_extension_20261204/UNIFORM_DEADLINE_THEOREM.md) · [硬 cap 障碍](../Claude_worksapce/theory_pro/hard_budget_frontier.md) |
| T3b | 近均匀谱有限预算下的可达凸包与临界窗 | 已证（限所述谱族） | [临界窗与 LP 对偶](../experiments/a1_fractional/budget_hull/FOLLOWUP_THEORY.md) · [有限分层](../experiments/a1_fractional/budget_hull/THEOREM.md) |
| T3c | 厚头族的超线性分离：精确成本 $\Theta(m^{1+(1-\beta)/(r-1)})$，而误差 ≤ε 的通用近似只需 Θ(m) 期望抽数 | 已证 | [头尾反例与证书](../experiments/a1_fractional/budget_hull/INTEGRATED_THEORY_20261204.md) |
| T4 | **有限字母表的硬 cap 最小最大**：固定可计算非整数 α>1，至多 K≥2 个原子、至多 n 抽时，最优边际 TV 为 $\Theta_\alpha(\min\{1,(K/n)^\alpha\})$；下界即使知道字母表也成立 | 已证 | [FIXED_ALPHABET_DEADLINE_MINIMAX](../experiments/a1_fractional/budget_hull/FIXED_ALPHABET_DEADLINE_MINIMAX_20261204.md) |
| T5 | **截止保真度证书**：精确法加硬截止，再用回退 B，有 TV(部署律, q) = f·TV(B∣F, Y∣F) ≤ f，f 为超时率 | 已证 | [DEADLINE_RESIDUAL](../experiments/a1_fractional/budget_hull/DEADLINE_RESIDUAL_20261204.md) |
| T6 | Slack-Wald：固定 slack 得到可处理的修正律，不是精确律；付费辅助币修复和可观测 TV 证书 | 已证；**不作 GPU 主张** | [SLACK_SELF_CALIBRATION](../experiments/a1_fractional/budget_hull/SLACK_SELF_CALIBRATION_20261204.md) |
| Lean | 有限 Wald、有限预算有理幂次数障碍、联合输出重数不等式 | Lean（只覆盖有限核心，不含无限归约） | [Lean 回执](../Claude_worksapce/theory_extension_20261204/lean/README.md) |

## 2 联合批采样与尾部深度（G4 新增，box 快照）

$\alpha=1+b$，$d=1-b$，尾部满足 $\nu(p>x)\sim Ax^{-\theta}$。逐条状态见 [THEOREMS.md](box_g4_20261204/THEOREMS.md) 与 [DEPTH_THEORY.md](box_g4_20261204/DEPTH_THEORY.md)。

| # | 结论 | 状态 |
|---|---|---|
| L1 | Lemma W：对任意精确算法，$E[T\mid Y]\ge\max_i(\lceil\alpha m_i\rceil-\alpha m_i+\alpha Mq_i)/p_i$ | 已证 |
| L4 | Theorem 7 / 7′：联合 Chernoff 型下界，对所有精确算法成立（σ=τ）；推不出 ln k（Prop J1/J2） | 已证 |
| P4–P6 | ln k 均值下界：只对 witness-minimal 被动算法，且只在稀有标签极限下成立，在该类内紧 | 已证（仅渐近） |
| P7 | 去掉 (Wm) 后的 ln k | 开放：已有构造比它低 1.1–2.5% |
| D1 | θ>b 时，经验律 $\hat p_n$ 上 $Z_b$ 按 $n^{\theta-b}$ 增长，floor 发散 | 已证；Zipf 实测指数与 θ−b 一致 |
| D2 | θ>b 时，在真实分布上，独立 floor 和任何精确联合算法的期望成本都无穷 | 已证 |
| D3 | θ>b、M 固定时，随深度增加，任何精确联合算法都打不过 floor | 草稿 |
| D5 | 固定 M 下 simple/floor → 1/d（α=1.25 时 4/3，α=1.5 时 2），多出的部分即失败票拖累 | 草稿 |
| D6 | 交叉点 $M^*(n)\asymp n^{\alpha-\theta}$ | 数值 / 启发式 |
| D8 | CALM-L 语境的 θ≈0.72–0.86，在 α=1.25 和 1.5 时均大于 b | 数值 |

**含义。** CALM 上“联合批打败独立 floor”主要是有限直方图截断的产物；若源确实是满足 θ>b 的无限支持谱，精确期望成本无穷；CALM 的有限深度拟合不能证明该渐近假设。下一步的论文形态应是“不可能定理 + 带 TV/KL 证书的近似精确采样器”，这仍在推进中（开放）。

### 对任意未知可数源的联合精确成本

[联合分数幂定理](../Claude_worksapce/theory_extension_20261204/EXACT_JOINT_ONE_LOG_MAIN_THEOREM.md)：固定非整数 α>1，令 λ=∥p∥α、W_M 为 M 个独立幂样本的最大倒数质量的期望。所有通用精确法至少需 Ωα(M/λ+W_M) 次期望抽样；构造达到 Oα(M/λ+[1+log((M+2)/λ)]W_M)。对指定扩散族及多项式规模 M，低需求区间确实需要对数；不主张每个实例都紧、硬时限可用或墙钟更快。[独立内部逐项复核](../Claude_worksapce/theory_extension_20261204/FINAL_ONE_LOG_abe9529_INDEPENDENT_AUDIT.md)，未做外部审查或整体 Lean 形式化。 [CPU 参考实现与读数](../experiments/a1_fractional/budget_hull/synthetic_hash_check/UNIVERSAL_REFERENCE_READOUT.md)仅验证有限实例的实现准备度，不代替证明。

[均匀源上的阶次反转](../Claude_worksapce/theory_extension_20261204/UNIFORM_POWER_BATCH_ORDER_REVERSAL.md)：算法仍须对所有未知源精确。单输出时 α=1.5 比 α=2 贵（Θ(N) 对 Θ(√N)）；要求 M=N 个独立输出时反而更省（Θ(N⁴ᐟ³) 对 Θ(N³ᐟ²)）。这是抽样复杂度，不是实机速度。

## 3 已撤回的说法

- “低于平坦规模时，所有近似规则都落在整数凸包内”：被 T3c 直接反例推翻。
- “先整数后小数天生低效”“对手没有非整数精确法”：CALM §5 和 ICLR #31517 §8 已有精确构造，我们的贡献在于代价与分离。
- 被动类 ln k 的 G.2(5) 类定理草图：已撤回，由需要 (Wm) 的 P4/P5 取代。
- “词级 TV=.050 即零偏差”“交付率即答对率”：均不成立，见 [实验报告](EXPERIMENTS.md)。

## 4 先行工作边界

见 [同口径先行工作比较](../experiments/a1_fractional/budget_hull/INTEGRATED_PRIOR_ART_20261204.md) 与 [ICLR #31517 审计](../experiments/a1_fractional/budget_hull/ICLR_31517_FAIR_AUDIT_20261204.md)。T1 的新意在于对 k 一致的常数；原 CFTP 固定 k 的逐实例阶没有被推翻。完整的数学优先权查新仍待完成。

更细的旧版索引：[THEORY_INDEX_20261204](../experiments/a1_fractional/budget_hull/THEORY_INDEX_20261204.md)。
