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

- [有限截止传输定理](../scripts/a1_fractional/budget_hull/ORAL_FINITE_DEADLINE_TRANSPORT.md)：有限分类、未知 IID 源、有序独立输出组；揭示最终精确时，各个有限抽数截止点的交付率上确界。可行表取任意正松弛后可补全；这不意味着按时交付子组条件精确。
- [二元修订锐界](../scripts/a1_fractional/budget_hull/ORAL_CAUSAL_REVISION_COUPLING.md)：固定可计算 `α>γ≥1`，二元单样本修订率超出边际 TV 的最坏主项为 `(α−γ)²/(4C)`；整组锐常数是在公平源处的局部结论。
- [三分类严格下界](../scripts/a1_fractional/budget_hull/ORAL_MULTICATEGORY_REVISION_GAP.md)：均匀三分类下，全部因果规则的低修订率抽数乘积下界高于 Fisher 下界至少 3.19%；首答成本为总成本低阶量时至少 7.18%。不是全局最优值。

## 1 主文定理链

| # | 结论（一句话） | 状态 | 证明文件 |
|---|---|---|---|
| T1 | **整数 k≥2，全 k 逐实例紧阶**：$F_k(p)/12\le \mathrm{OPT}_k(p)\le 265F_k(p)$，常数与 k、p 无关，由一个只依 k 参数化的批算法达到；M 个独立输出的最优均值为 Θ(MF_k) | 已证 | [C1/C6](../Claude_worksapce/theory_pro/C1_C6_INTEGER_PROOF.md) · [联合输出](../Claude_worksapce/theory_pro/P6_JOINT_OUTPUTS.md) |
| T2 | **固定非整数 α，全部抽数矩最优**：对实数 s≥1，$\inf_A E_pT^s\asymp Z_{\alpha-s}/Z_\alpha$，同一个 Wald 对所有 s 达到，s=1 时为 Θ(R)，其中 $R=Z_{\alpha-1}/Z_\alpha$；无限支持时任何通用精确法都没有正指数矩 | 已证 | [矩与指数尾](../Claude_worksapce/theory_extension_20261204/MOMENTS_AND_EXPONENTIAL_TAIL.md) |
| T2a | 门的信息结构：独立匹配位门 $\Theta(m^{1+\beta})$，全标签门 Θ(m)；order-r 停时门的最坏指数公式，r=k 是保证 Θ(R) 的最低阶 | 已证 | [固定 α 分离](../scripts/a1_fractional/THEOREM.md) · [门阶](../Claude_worksapce/theory_pro/gate_theory.md) · [近整](../Claude_worksapce/theory_extension_20261204/FRESH_SPLIT_BARRIER.md) · [固定 β](../Claude_worksapce/theory_extension_20261204/SHARP_FRESH_GATE_GAP.md) |
| T2b | 固定阶 Wald 门的精确均值 $E[T_r]=(C c_r^{-\beta}+rB)/S$，以及 r 何时优于 Mendo 匹配位（r=1） | 已证 | [论文主干](../paper/EXACT_PAPER_SPINE_20261204.md) |
| T3a | 最终精确法的早交付：均匀 $U_N$ 中间窗内最优交付率 $\Theta((n/N)^d)$，$d=\lceil\alpha\rceil-\alpha$；硬 raw cap 下，非整数 α 的**条件精确**不存在非零通用规则 | 已证 | [中间窗](../Claude_worksapce/theory_extension_20261204/UNIFORM_DEADLINE_THEOREM.md) · [硬 cap 障碍](../Claude_worksapce/theory_pro/hard_budget_frontier.md) |
| T3b | 近均匀谱有限预算下的可达凸包与临界窗 | 已证（限所述谱族） | [临界窗与 LP 对偶](../scripts/a1_fractional/budget_hull/FOLLOWUP_THEORY.md) · [有限分层](../scripts/a1_fractional/budget_hull/THEOREM.md) |
| T3c | 厚头族的超线性分离：精确成本 $\Theta(m^{1+(1-\beta)/(r-1)})$，而误差 ≤ε 的通用近似只需 Θ(m) 期望抽数 | 已证 | [头尾反例与证书](../scripts/a1_fractional/budget_hull/INTEGRATED_THEORY_20261204.md) |
| T4 | **有限字母表的硬 cap 最小最大**：固定可计算非整数 α>1，至多 K≥2 个原子、至多 n 抽时，最优边际 TV 为 $\Theta_\alpha(\min\{1,(K/n)^\alpha\})$；下界即使知道字母表也成立 | 已证 | [FIXED_ALPHABET_DEADLINE_MINIMAX](../scripts/a1_fractional/budget_hull/FIXED_ALPHABET_DEADLINE_MINIMAX_20261204.md) |
| T5 | **截止保真度证书**：精确法加硬截止，再用回退 B，有 TV(部署律, q) = f·TV(B∣F, Y∣F) ≤ f，f 为超时率 | 已证 | [DEADLINE_RESIDUAL](../scripts/a1_fractional/budget_hull/DEADLINE_RESIDUAL_20261204.md) |
| T6 | Slack-Wald：固定 slack 得到可处理的修正律，不是精确律；付费辅助币修复和可观测 TV 证书 | 已证；**不作 GPU 主张** | [SLACK_SELF_CALIBRATION](../scripts/a1_fractional/budget_hull/SLACK_SELF_CALIBRATION_20261204.md) |
| Lean | 有限 Wald、有限预算有理幂次数障碍、联合输出重数不等式 | Lean（只覆盖有限核心，不含无限归约） | [Lean 回执](../Claude_worksapce/theory_extension_20261204/lean/README.md) |

## 2 联合批采样与尾部深度（G4 新增，box 快照）

$\alpha=1+b$，$d=1-b$，尾部满足 $\nu(p>x)\sim Ax^{-\theta}$。逐条状态见 [THEOREMS.md](../assistant_workspace/grok_workspace/results/box_20261205/oral_review/THEOREMS.md) 与 [DEPTH_THEORY.md](../assistant_workspace/grok_workspace/results/box_20261205/oral_review/phase/K/DEPTH_THEORY.md)（2026-12-05 快照；12-04 旧快照已移至 `archive/superseded/box_g4_20261204/`）。

| # | 结论 | 状态 |
|---|---|---|
| L1 | Lemma W：对任意精确算法，$E[T\mid Y]\ge\max_i(\lceil\alpha m_i\rceil-\alpha m_i+\alpha Mq_i)/p_i$ | 已证；第 2 步是 ICLR #31517 Thm 2 证据论证的推广，**必须引用**；可用下界改为 $\max(\mathrm{LW},\mu_{\lceil\alpha\rceil})$，见 §5 B2 |
| L4 | Theorem 7 / 7′：联合 Chernoff 型下界，对所有精确算法成立（σ=τ）；推不出 ln k（Prop J1/J2） | 已证 |
| P4–P6 | ln k 均值下界：只对 witness-minimal 被动算法，且只在稀有标签极限下成立，在该类内紧 | 已证（仅渐近） |
| P7 | 去掉 (Wm) 后的 ln k | 开放：已有构造比它低 1.1–2.5% |
| D1 | θ>b 时，经验律 $\hat p_n$ 上 $Z_b$ 按 $n^{\theta-b}$ 增长，floor 发散 | 已证；Zipf 实测指数与 θ−b 一致 |
| D2 | θ>b 时，在真实分布上，独立 floor 和任何精确联合算法的期望成本都无穷 | 已证 |
| D3 | θ>b、M 固定时，随深度增加，任何精确联合算法都打不过 floor | 草稿 |
| D5 | 固定 M 下 simple/floor → 1/d（α=1.25 时 4/3，α=1.5 时 2），多出的部分即失败票拖累 | 草稿 |
| D7 | 原“$E T_{clock}\sim M^{1/\gamma}=o(M)$”**撤回**，改为 D7′：单 packet $E[T_{clock}]/M\to\max_i c_i$，Θ(M)（理论 0.6132，实测 0.6136±0.0007，M=65536） | 撤回+替换；只影响 DEPTH_THEORY §3 的 θ<b 结论 |
| D6 | 交叉点 $M^*(n)\asymp n^{\alpha-\theta}$ | 数值 / 启发式 |
| D8 | CALM-L 语境的 θ≈0.72–0.86，在 α=1.25 和 1.5 时均大于 b | 数值 |

**含义。** CALM 上“联合批打败独立 floor”主要是有限直方图截断的产物；若源确实是满足 θ>b 的无限支持谱，精确期望成本无穷；CALM 的有限深度拟合不能证明该渐近假设。下一步的论文形态应是“不可能定理 + 带 TV/KL 证书的近似精确采样器”，这仍在推进中（开放）。**12-05 更新：** N7 深度收敛实验终判 KILL（NO_CONVERGENCE，见 [实验报告 §5](../results/EXPERIMENTS.md)），D1/D2 的条件性预测与实测一致。

### 对任意未知可数源的联合精确成本

[联合分数幂定理](../Claude_worksapce/theory_extension_20261204/EXACT_JOINT_ONE_LOG_MAIN_THEOREM.md)：固定非整数 α>1，令 λ=∥p∥α、W_M 为 M 个独立幂样本的最大倒数质量的期望。所有通用精确法至少需 Ωα(M/λ+W_M) 次期望抽样；构造达到 Oα(M/λ+[1+log((M+2)/λ)]W_M)。对指定扩散族及多项式规模 M，低需求区间确实需要对数；不主张每个实例都紧、硬时限可用或墙钟更快。[独立内部逐项复核](../Claude_worksapce/theory_extension_20261204/FINAL_ONE_LOG_abe9529_INDEPENDENT_AUDIT.md)，未做外部审查或整体 Lean 形式化。 [CPU 参考实现与读数](../scripts/a1_fractional/budget_hull/synthetic_hash_check/UNIVERSAL_REFERENCE_READOUT.md)仅验证有限实例的实现准备度，不代替证明。

[均匀源上的阶次反转](../Claude_worksapce/theory_extension_20261204/UNIFORM_POWER_BATCH_ORDER_REVERSAL.md)：算法仍须对所有未知源精确。单输出时 α=1.5 比 α=2 贵（Θ(N) 对 Θ(√N)）；要求 M=N 个独立输出时反而更省（Θ(N⁴ᐟ³) 对 Θ(N³ᐟ²)）。这是抽样复杂度，不是实机速度。

### 整批 TV 的整数幂混合投影（内部证明待独立复审）

固定非整数 `α∈(k,k+1)`，整批目标为 `q_α^⊗M`。若对手为同一个固定权重的整数幂混合分布、再独立生成 M 个输出，则其最优联合 TV 可由只含 `q_k,q_(k+1)` 的混合达到，即使权重可以依赖原始谱。证明用光滑 TV 的乘积方向导数与两次符号交叉，不假设乘积目标凸。[证明与审计边界](../assistant_workspace/grok_workspace/theory/box_20261205/integer_product_tv/PRODUCT_TV_PROJECTION.md)。它既不覆盖单个权重跨整批随机化、相关输出或任意非整数近似，也不复活“所有近似都在整数凸包内”的撤回主张。

## 3 已撤回的说法

- “低于平坦规模时，所有近似规则都落在整数凸包内”：被 T3c 直接反例推翻。
- “先整数后小数天生低效”“对手没有非整数精确法”：CALM §5 和 ICLR #31517 §8 已有精确构造，我们的贡献在于代价与分离。
- 被动类 ln k 的 G.2(5) 类定理草图：已撤回，由需要 (Wm) 的 P4/P5 取代。
- D7 “联合时钟成本 o(M)”：撤回，换 D7′ Θ(M)（§2）。
- P1 R3 “CFTP 指数尾”作为我们的贡献：撤回，改引 ICLR #31517 Lemma 10（对 p 一致的是 CFTP 块数的几何尾，不能改作统一的原始抽数指数尾）。
- “α<2 与 ICLR §8 臂比较”：ICLR 只定义 α≥2，α<2 的那一臂其实是 k=1 的一抽加 Mendo，须称 **CALM/Mendo（k=1）**；X1 结论不变。
- “Image 不是定理所证的算法”（p4_verify 10:20 EST）：已被 P7（10:36 EST）关闭，定理 E 覆盖 `interleaved_image_wald`。
- Theorem S(b) 单次拟合墙只对所声明的估计器类成立，不能写成“涵盖一切估计器”。
- “词级 TV=.050 即零偏差”“交付率即答对率”：均不成立，见 [实验报告](../results/EXPERIMENTS.md)。

## 4 先行工作边界

**12-05 ICLR #31517 全文核对（32 页含附录 A–F）：** 本地复刻在 α≥2 忠实；ICLR 无 Lemma W、无分数 α 下界、不覆盖多输出与近似；停时门硬币回应其 §8 L534 / C.1 L1426 的开放问题。见 [ICLR_FULLTEXT_CHECK](../assistant_workspace/grok_workspace/theory/box_20261205/theory_gemini_align/ICLR_FULLTEXT_CHECK.md) 与 [NOVELTY](../assistant_workspace/grok_workspace/theory/box_20261205/theory_gemini_align/NOVELTY.md)。

见 [同口径先行工作比较](../scripts/a1_fractional/budget_hull/INTEGRATED_PRIOR_ART_20261204.md) 与 [ICLR #31517 审计](../scripts/a1_fractional/budget_hull/ICLR_31517_FAIR_AUDIT_20261204.md)。T1 的新意在于对 k 一致的常数；原 CFTP 固定 k 的逐实例阶没有被推翻。完整的数学优先权查新仍待完成。

更细的旧版索引：[THEORY_INDEX_20261204](../scripts/a1_fractional/budget_hull/THEORY_INDEX_20261204.md)。

## 5 2026-12-05 新增：分数幂停时门、α∈(1,2) 上下界、近似/多输出下界（box 快照）

记号：UB = CFTP+Mendo 成本 $(1+Z_b)/Z_\alpha$（α=1+b∈(1,2)，d=1−b；α<2 时 k=1，即一抽加 Mendo = CALM/Mendo，**不是 ICLR #31517 的方法**，见 §3）；LW = Lemma W 下界。编号 A#/B# 对应 box 打包稿中的 T#/L#（改名以免与 §1–§2 冲突；打包稿已删除，见 [box_20261205/README](../assistant_workspace/grok_workspace/results/box_20261205/README.md)）。全部“proved”均为作者推导+自查，**未经外部独立复核**；ICLR 的定理有 Lean，我们这部分没有。来源列路径相对 [box_20261205/data/](../assistant_workspace/grok_workspace/results/box_20261205/)（与 box 上 `/workspace/icml_audit/` 同构），sha256 见 [MANIFEST](../assistant_workspace/grok_workspace/results/box_20261205/MANIFEST.md)。

### 5.1 精确性与成本（上界侧）

| # | 结果 | 状态 | 关键数字 / 说明 | 来源 |
|---|---|---|---|---|
| A1 | **Theorem E 精确性**：interleaved_image_wald（惰性 k=2 CFTP + r=2 碰撞停时门硬币，偏置 p_xμ_r/r，常数归一化消去）输出精确服从 q_α | proved+numeric（H1 已由 P7 关闭） | 回执 C++ 2×10⁶ 输出 χ² p=0.865；P4 核验 15 分布全部未拒 | theory_gemini_align/THEOREMS_ALIGNED.md；proofs/P1、P7 |
| A2 | **Theorem E 成本**：E[T_img] ≤ E[K]·(r/μ_r)^β Z_k/Z_α + r Z_{α−1}/Z_α；ICLR §8 臂 E[T_old]=E[K]Z_k/Z_α+Z_{α−1}/Z_α（恒等式） | proved+numeric | 恒等式 vs MC 5/5 律在 0.5% 内；Image 上界松 9–16% | 同上；numeric/image_cost_check.json |
| A3 | P7：cftp(q_k) 精确性独立证明（泊松化细致平衡 + CFTP）+ 惰性≡急切逐路径等价（引理 2–3） | proved+numeric；**精确性本身是已知结果（ICLR Thm 1），只有惰性交错算新（工程级）** | Fraction 精确枚举 8+20 组恒等；C++≡Python 逐位一致 | proofs/P7_cftp_exactness.md；numeric/p7/exact_chain.json |
| A4 | P1 R2：惰性 ≤ 急切 支配 | proved+numeric | 10⁵ 次耦合 100% 满足 | proofs/P1_receipt_algorithm.md |
| A5 | P1 R3：CFTP 指数尾 | **retracted 为贡献 → 改引 ICLR Lemma 10**（对 p 一致的块数几何尾，不是原始抽数） | — | ICLR_FULLTEXT_CHECK.md §1 |
| A6 | Z(2)：一致尾 TV ≤ P(T>n) ≤ C n^{−ρ}，ρ=α−θ，含 ρ=1 无 log | proved+numeric（P2） | 24 格 MC 与精确一致 \|z\|≤2.48 | proofs/P2_theoremZ_upper_receipt.md |
| A7 | 精确尾常数 κ（gemini_align 的"定理 A/A'"，**注意与 B3 的定理 A 重名，正文须改名**）：P(T>n) ~ cθΓ(k−θ)k^ρ/(Γ(1−β)Z_α)·n^{−ρ} | proved+numeric（P3） | 无限 Zipf 6 格比值 1.00001–1.00095 | proofs/P3_sharp_tail_and_rho1.md |
| A8 | **CFTP+Mendo 在独立重启类中精确最优**（U1）：任何"i.i.d. 重启、提议一次 + 门"方案 E[T] ≥ 1/(cZ_α)+Z_b/Z_α，c≤1 时恰为 UB | draft（源文件为证明草图，紧） | Mendo 在此 Wald 紧：E[N]=p^{−d}；UB−LW 的差额≈被拒门扫描成本，占 UB 10/25/41/33%（α=1.1/1.25/1.5/1.75，X1） | theory_alpha12/upper/RESULTS.md §U0–U1 |
| A9 | RC（recycled CFTP+Mendo）精确；耦合下逐路径不超过基线随机抽数，故期望 E[RC] ≤ UB | proved（Note 10:48）+ χ² numeric | M=1 4/4、M=16 4/4 与相邻对 χ² 全过 | upper/RESULTS.md §U2、Note |
| A10 | 停时门硬币在 α∈(1,2) 无益：E[T]=(r/μ_r)^b/Z_α + rZ_b/Z_α ≥ UB（因 Z_b≥1） | proved+numeric | 实测 1.47–1.65×UB，与预测差 0.1% | upper/RESULTS.md §U3 |
| A11 | 非再生构造的解析障碍（有界时间事件是 p 的多项式 ⇒ 分数 α 无逐点细致平衡链） | draft（证明草图） | NR1/NR2/NR4 有偏（KILL），NR3 精确但 1.87–2.69×UB | upper/RESULTS.md §U2 |

### 5.2 下界侧

| # | 结果 | 状态 | 关键数字 | 来源 |
|---|---|---|---|---|
| B1 | **Lemma W**：E[T\|Y] ≥ max_i(⌈αm_i⌉−αm_i+αMq_i)/p_i；M=1、α∈(1,2) 时 E[T] ≥ dZ_b/Z_α+αZ_{2α−1}/Z_α² | proved（优先权记 Dots 12-03）；**第 2 步须引用 ICLR Thm 2**（N ≥ J_k 的 ε→0 证据论证，我们推广到非整数 α 与多重数） | — | lower/RESULTS.md §1；ICLR_FULLTEXT_CHECK.md §3 |
| B2 | **下界修正：LB = max(LW, μ_⌈α⌉)**（同一证据论证直接给 E N ≥ μ_⌈α⌉=E J_⌈α⌉） | proved+numeric | X1 1024 语境：α=1.75 有 16.8% 语境 μ_2>LW（最大 1.11×），α=2 为 42.4%；α=1.5 为 0%（主判据 C/max 中位仍 1.794）；α=1.75 C/max 中位 1.897→1.869；α=2 为 2.026 | ICLR_FULLTEXT_CHECK.md §3 |
| B3 | **定理 A（下界线）：Lemma W 恰是单标签松弛的最优值**；最优松弛解在 count=2 窗口按 t^{d−3} 选中，p_jτ~Gamma(d) ⇒ 1/d 缺口只能来自跨标签逐路径自归一化 | proved+numeric | LP 6 格全部 ≤ LW（容差 0.3–0.5%）；Laplace 恒等式误差 ≤1e−7；上界线 U2 单方向松弛独立得同结论 | lower/RESULTS.md §2；lower/PROOFS.md；lower/out/single_label_lp.jsonl |
| B4 | **尾常数比**：ν(x)~cx^{−θ} 时一切精确算法 liminf t^{α−θ}P(τ>t) ≥ cθΓ(2−θ)/(Γ(d)(α−θ)Z_α)；CFTP+Mendo 常数 cθΓ(1−θ)/(Γ(d)Z_α)；**比值 = (α−θ)/(1−θ) = 1+b/(1−θ)**（θ=b 时 1/d，θ↑1 趋 ∞） | proved+numeric | 更新方程数值 1.715/2.001/2.674/1.501/2.501/2.227 vs 预测 1.714/2.0/2.667/1.5/2.5/2.25（t=16384；θ=0.7、0.8 两格取 K=2^40，K=2^24 截断时只到 2.642/2.057；θ=0.8 那格随 t 仍在上升，1% 差距属有限 t/K，见 PROOFS.md） | lower/RESULTS.md 结论 3；lower/PROOFS.md；lower/out/tail_const.jsonl、tail_const_big.txt |
| B5 | **K=2 LP 下界（对一切精确算法有效，p*=(½,½)）** | numeric-only（HiGHS；H×1.5、网格×2 变化 <0.01%；K=2 无对偶证书核验） | α=1.75：**LP 3.253 vs LW 2.25 vs UB 3.682**（γ=0.70）；**注**：p* 处 μ_2=E J_2=2.5>LW（源文件 §3 末已注），按 B2 的修正下界 max(LW,μ_2)=2.5，γ′=(3.253−2.5)/(3.682−2.5)=0.64，α=2 处同样 max=2.5；α=2：LP 3.9995 vs 可达 4（紧）；α≤1.5：LP≈LW（γ≤0.04，无信息）；γ=0.21/0.37/0.61/0.70/0.78/0.91/0.96/1.00 @α=1.55/1.6/1.7/1.75/1.8/1.9/1.95/2.0 | lower/RESULTS.md §3；lower/out/k2_*.jsonl |
| B6 | K≥3 网格 LP 弱于 LW（K=3：α=1.25 3.45<3.5；α=1.5 2.998<3.0） | numeric-only | K=3 α=1.75：均匀点 opt 那格首次运行被终止，UNFINISHED；极小极大 LP（参照类 p_min≥0.08，以 LW 为基准）已出：**1.519**（CFTP+Mendo 的 sup 比值 2.112；两者都以 LW 为基准，而均匀 K=3 处 μ_2=26/9≈2.889>LW=2.5，按 max(LW,μ_2) 的比值未重算），α=1.25 为 0.999（CFTP 1.233），α=1.5 数值失败（status 4） | lower/out/k3_runs.jsonl |
| B7 | **不可能性 L1**：p_jE[τ;X_1=j] ≥ q_j(d+αq_j) ⇒ E τ ≥ dZ_{α−1}/Z_α；**α 非整数且 Z_{α−1}=∞ 时对每个 M 有 E τ=∞**（τ 仍可 a.s. 有限）；秩尾 p_(r)≍r^{−1/θ} 时 ⇔ θ ≥ α−1 | proved（Fatou 版，不假设 Eτ<∞）；**非新结果，优先权在 Dots（THEORY.md 8d49bd5，12-03）** | — | oral_review/phase/L/IMPOSSIBILITY.md |
| B8 | Z(1)：任意算法（可近似/弃权）边际 TV ≥ c·min{1,Ac0^ρn^{−ρ}} | proved+numeric（P4） | 小实例 LHS/RHS ≥ 219；常数极小（α=1.5 c'=2.5e−7） | proofs/P4_lowerbounds_Z1_and_G.md |
| B9 | 定理 G：M 输出联合 TV ≥ c·min{1, Mn^{−ρ}} | proved+numeric（P4） | 小实例 LHS/RHS ≥ 74 | 同上 |
| B10 | S 重述：联合 TV 极小极大 Θ(min{1,Mn^{−ρ}})，顺序截断达到；单次拟合墙只在 ρ>1 分离（**不是一般下界**） | proved（阶匹配，非常数最优） | 精确卷积 P(T_M>n)/(Mκn^{−ρ}) =1.000–1.114（M≤64，n=65536） | proofs/P5_theoremS_restated.md |

### 5.3 开放问题

- G-a：liminf E[T]·Z_α/Z_b ≥ 1？（CFTP+Mendo 渐近最优与否）——**INCONCLUSIVE**，需跨标签逐路径预算论证。
- G-b：K≥3 数值真值（对称化 LP 在跑，见 NEXT.md）。
- G-c：B3（下界线定理 A）有限 ε 时的精确可达性；B4 尾常数中真实最优常数在 [κ_LB, κ_C] 的位置。
- α=2 处最优代价是否连续：ICLR Thm 1 在均匀 n 上 Θ(√n)，CFTP+Mendo 在 α→2⁻ 是 ~n ⇒ 近 2 处可能可回收部分 1/d 缺口。**假设，无证据。**
- Image 在一般输入上的 instance optimality（目前只有均匀输入阶匹配）。
