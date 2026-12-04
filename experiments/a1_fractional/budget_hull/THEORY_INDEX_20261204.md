# A1 / A* 理论索引：哪些已经证明，哪些还不能写 · 2026-12-04

**裁决：主文先保住两个结果：全 k 一致的整数逐实例复杂度；固定非整数 α 的全部抽数矩与指数尾分类。** 有限预算作为第三层：近均匀谱有紧的可达前沿；厚头谱有一个严格反例，直接否定“近似比整数凸包更准，就必须花精确成本”。CALM 支持采样效率和分布保真改善的**局部**主张，不支持更高答题正确率、全面墙钟胜利或“不买精确就不行”。

**同一 oracle。** 未知可数分布 p，只见 IID 原始标签，可比较相等；无 p、logits、排序或已知标签赋值。$Z_t=\sum_{p_i>0}p_i^t,\quad q_t(i)=p_i^t/Z_t,\quad R=Z_{\alpha-1}/Z_\alpha$。最终精确指每个 p 都几乎必然返回 q，所有 pilot、失败和重试都计采样数。有限预算另写可否弃权、是否允许返回未观察标签、硬 cap 还是期望 cap。指数以可计算值及明确整数分支实现。下面“已证”指解析证明已落盘，不等同于 Lean 全证明或全面查新。

## 1 · 可入稿的证明链

| 结论 | 可精确表述的范围 | 唯一主引用 |
|---|---|---|
| **T1 整数：全 k 逐实例紧阶** | 全部整数 k≥2、全部 p：$F_k(p)/12\le\mathrm{OPT}_k(p)\le E_pT_{\rm pool}\le265F_k(p)$，常数不依赖 k、p；一个只按 k 参数化的通用批算法达到。均匀 $U_N$ 上 $F_k=kN/(N^{1/k}-1)$；全域最优算法相对首次 k 碰撞的最坏开销 Θ(k)。整数情形 M 个独立输出的最优均值 Θ(MF_k)，不能说复用越多越改变均值阶。 | [C1/C6](../../../Claude_worksapce/theory_pro/C1_C6_INTEGER_PROOF.md) · [联合输出](../../../Claude_worksapce/theory_pro/P6_JOINT_OUTPUTS.md) |
| **T2 非整数：全矩成本及尾相变** | 固定非整数 α>1、实数 s≥1，对所有 p，$\inf_A E_p T_A^s\asymp_{\alpha,s}Z_{\alpha-s}/Z_\alpha$，同一个 Wald 达到所有 s；s=1 即 Θα(R)。无限正支持时任何通用精确法都没有正指数矩（甚至条件于固定正质量输出）；有限支持或整数情形，存在具正指数矩的通用算法，指数常数可依实例。 | [矩与指数尾手证](../../../Claude_worksapce/theory_extension_20261204/MOMENTS_AND_EXPONENTIAL_TAIL.md) |
| **T2a 信息结构：什么门真的慢** | 固定 α=k+β 的两稀有头族，独立匹配位门 $\Theta(m^{1+\beta})$、全类 Θ(m)；独立**全标签**门可达到固定 α 的全类阶。更广的「单候选、丢提案轨迹、各轮重启」类，已经在两种联合极限得到严格分离：逼近上整数及固定 β、k→∞、$N=k^k$。order-r 停时门中，r<k（k≥2）的最坏 R 指数 $1+\frac{\beta(\alpha-1-r)}{r(\alpha-2)}$；r=k 仅是该类保证 Θ(R) 的最低阶，不宣称所有实例最佳常数。 | [固定 α 分离](../THEOREM.md) · [门阶公式](../../../Claude_worksapce/theory_pro/gate_theory.md) · [近整](../../../Claude_worksapce/theory_extension_20261204/FRESH_SPLIT_BARRIER.md) · [固定 β](../../../Claude_worksapce/theory_extension_20261204/SHARP_FRESH_GATE_GAP.md) |
| **T3a 最终精确法的早交付** | 固定非整数 α，$h=\lceil\alpha\rceil,\ d=h-\alpha$。均匀 $U_N$ 的中间窗 $16hN^{1-1/h}\le n\le N$ 内，最优交付率 $\Theta_\alpha((n/N)^d)$；同一个不知 N、n 的通用法可达，且固定 M 个独立输出允许共享样本时指数是 Md。提前交付的条件律不自动精确。另一方面，固定硬 raw cap 且要求全 p 的**条件精确**，非整数不存在非零通用规则。 | [中间窗](../../../Claude_worksapce/theory_extension_20261204/UNIFORM_DEADLINE_THEOREM.md) · [硬 cap 多项式障碍](../../../Claude_worksapce/theory_pro/hard_budget_frontier.md) |
| **T3b 近均匀谱的有限预算凸包** | 硬 cap、置换等变、必输出已见标签；$p_{\max}\le b/N$, $n\sim cN^{1-1/r}$, $N^{r-1}Z_r\to z_r$。可达 $q_1,\dots,q_r$ 混合，TV 误差 $o(1)$，最高阶权重至多 $1-e^{-c^r z_r/r!}$，逐谱可达；相邻门槛间给截断凸包，非永远含 $q_0,q_\infty$。已知支持允许未见名字的旧最小最大结论另列，不能搬量词。 | [临界窗口及 finite LP 对偶](FOLLOWUP_THEORY.md) · [有限分层界](THEOREM.md) · [已知支持/隐藏赋值](../../../Claude_worksapce/A_STAR_Long/core/MULTITIER_FRONTIER.md) |
| **T3c 厚头：直接对目标 qα 的超线性分离** | 所有固定非整数 α=r+β>2，都可令三头质量 $1/m,2/m,4/m$、余质量分给 $\lceil m^{r/(r-1)}\rceil$ 个等尾。精确成本为 $\Theta_\alpha(m^{1+(1-\beta)/(r-1)})$，目标离**整个**整数凸包有正距离，但同一个不知 m、p、标签赋值且对所有可数 p 保证误差 ≤ε 的近似算法，在该族上只需 $\Theta_{\alpha,\epsilon}(m)$ **期望**抽数；ε 可固定严格低于分离距离。α=2.75 的三头例可取任意低于 0.001489 的固定 ε，成本 $m^{5/4}$ vs m；.03 容差的另一构造常数很大，不作实用承诺。 | [目标反例、独立验证证书、未知尺度线性上界](INTEGRATED_THEORY_20261204.md) |

**两条放附录、不得混成全域结论。** [均匀的近整相图](../../../Claude_worksapce/theory_pro/uniform_phase.md) 给 $F_h(U_N)+dN$ 紧阶，正则谱另有匹配结果；将 $F_h+dR$ 强推到任意谱已发现[双向反例](../../../Claude_worksapce/theory_pro/P5_REVERSE_SEPARATION.md)。[有限 LP 层级](../../../Claude_worksapce/theory_pro/histogram_lp.md) 是变分刻画和小例证书，不是任意谱可直接代入的复杂度式。α=11/4 的指定 Wald+CFTP [全谱证书](../../../Claude_worksapce/theory_extension_20261204/WALD_20P57_CERTIFICATE.md)已严格 <20；[均匀族常数](../../../Claude_worksapce/theory_extension_20261204/UNIFORM_CONSTANT.md)在 $[.25N,.2985N+o(N)]$ 夹逼，不能代替全谱或声称 <10。

## 2 · 对 ICLR #31517 的公平边界

- [修订原文](https://openreview.net/forum?id=KegWkHURAG) §8 已有整数候选 + Mendo 匹配位的非整数精确构造。原 CFTP 固定 k 逐实例最优的阶没有被推翻；T1 加的是**随 k 变化仍一致的常数**。B.1 是两标签边界；B.3 指定 CFTP 最坏成本，不是全算法下界。3/4/4 是审稿打分，不是录用结论或我们的优胜证明。原文、归属和强基线见[同口径核验](INTEGRATED_PRIOR_ART_20261204.md)。
- 公平 $U_2,k=2^j$：二叉平衡一致恰 $k^2$，同模型下最优，无胜可报。固定 $U_N,N\ge3$ 上我们对原 CFTP、早停拒绝、平衡递归三者有大 k 阶优势；但 ERS 分组对角特化在全部“幂后无过半头”的谱（含所有均匀谱）也达到 O(F_k)，**三臂分离不能扩成对所有强基线的优势**。ERS 已有删除被选位置后用残余包络精确化的相近原则；论文新意在适用的统一界和代价分析，不在“首次使用留出”。
- [CALM §5](https://arxiv.org/html/2510.27688v1#S5) 已经精确非整数；[Mendo](https://arxiv.org/pdf/1612.08923) 已有分数 Bernoulli coin；[Acharya 等](https://arxiv.org/abs/1408.1000) 已有 Rényi **估计**的整数/非整数二分；碰撞 Poisson、Bernstein 多项式、已知有限支持的 Dice Enterprise 也须区分。这里的新目标是样本黑盒**生成目标标签**的紧抽数、可交付与近似边界。完整数学优先权仍待独立查新。
- [Lean 回执](../../../Claude_worksapce/theory_extension_20261204/lean/README.md)：三块有限核心已编译，无 sorryAx；分别是有限 Wald、有限预算有理幂次数障碍、联合输出重数不等式。未机器检查全定理的无限归约、近均匀可达、所有矩和厚头证书。

## 3 · 已推翻的写法和哪些旧稿不再当入口

| 不再使用 | 正确去处 |
|---|---|
| “低于平坦部分规模，任何分布的所有近似规则都在全整数凸包；低于距离就 Ω(R)” | T3b 只在相应的谱和访问信息成立；T3c 直接反例。不要把旧 `A_STAR_Long/core/MULTITIER_FRONTIER.md` 的已知谱/隐藏赋值定理删掉，它是另一个正确模型。 |
| “先整数后小数天生低效”“对手没有非整数精确算法”“众数就是 $q_\infty$ 所以有限预算的多数票也在 hull 内” | T2a 区分匹配位与全标签；CALM 和修订稿已经构造精确法；$q_\infty$ 是真分布并列众数上的均匀律，有限样本多数票不是它。 |
| “词级 TV=.050 是零偏差”“交付率意味着答对率”“固定预算内成功的输出仍精确” | TV 的分半 .045–.050 量级是参考出入而不是真值误差；删失要独立列出；目标词级和原生 patch 不能互换。最新口径读[整合实证](INTEGRATED_EMPIRICAL_20261204.md)，不是历史汇报。 |
| 旧入口 `Claude_worksapce/THEORY.md`、`theory_pro/README.md`、`a1_fractional/ABSTRACT.md` | 第一和第三是早期窄门故事，仍可作历史；`theory_pro/README.md` 是 Pro 快照（旧 CFTP、27.17 常数），续读 <20、all-law 2.0839888… 的精确**指数底**而非逐 k 倍数。不要复制第二份当前证明。 |
| `budget_hull/STUDY.md`、`FOLLOWUP_STUDY.md`、`REPORT.md`、`FOLLOWUP_REPORT.md` | 保留为预案、旧诊断和复跑记录；最新执行只用[整合计划](INTEGRATED_PLAN_20261204.md)，实验裁决用[整合实证](INTEGRATED_EMPIRICAL_20261204.md)。`budget_hull/THEOREM.md` 中“边界窗口尚开”是旧版本叙述，以 T3b 为准；原文件不动。 |

## 4 · 下一步，只做能改变结论的工作

1. **论文定理闭环（P0）。** 独立逐行核 T1 的留出票据与全域倍增、T2 的逐标签停止倾斜与所有 s 的同一上界、T3c 的全域误差/族内成本两层量词。拿与 ERS、原 CFTP、平衡递归、匹配位门相同的信息权限比；把主文目标压成“一条全域整数定理＋一条全矩非整数定理＋一个有限预算边界”，不是按阶段时间线堆定理。优先形式化的是已识别的归约，不复跑已验证有限枚举。
2. **真缺口（P1）。** 解决或界定**任意谱的硬原始抽数上限**下，标签与质量都未知、输出已观察标签的 $\varepsilon$-可达前沿。在已有的可见标签运输 oracle、共享策略的多谱 LP 和独立头/尾证书上推进：以「头部可见质量、估计它需多少样本、剩余 powered 尾质量」做候选上下界；对 powered 尾质量不可忽略的厚头谱找匹配或最小反例。明确非零容差、硬 cap、统一高概率或期望费用哪个被证明。现有未知尺度 Θ(m) 不能直接当普适硬 cap；不再证明一遍近均匀临界窗。
3. **实用性判别（P1）。** 相同物理 cap 与延迟 SLA 分开，看隐藏 logits 的真实全律参考、独立 CALM 语境和真实付费的最强近似；允许混合与保留失败前缀但分开记偏差。先确认偏差/Wald 承诺确实可分辨，再做一次确认；若近似已达容差，写明该场景不需要精确。随后报告对照是否同等预取、失败/预取/无效是否全计。已有 A100 主例原 2s +60.4pp；同 32768 逻辑抽数复切 +40.6pp [28.1,53.1]，不是硬件等速。半精确同前缀仅有 CPU 回放、跨半改善 .00810；不能据此宣布部署胜。此索引不新增卡/任务，不回头做答题、Table 3、APD。
4. **不优先（P2）。** 固定 α=2.75 的 <10 全谱常数、全部临界区的联合高阶常数、任意谱可计算最优式都仍开放；只有改稿的核心结论或实用性裁决受它改变时再加码。

**门阶数值回执（只检验推导，不作性能证据）。** M4 原 exp2 480 格完整保留；校正低端积分尺度后，独立 sharp ray 300 格、30 条局部拟合。α=5.5、r=2 的实测超额指数 .18019 [.17827,.18211]，理论 .17857；区间只含内部 Monte Carlo，不含网格渐近误差。详见[事件模拟与复跑](../../../Claude_worksapce/a1_theory_exps/EXP2_EVENTS.md)，已读本地 `~/a1_runs/extreme/exp2_sharp_ray_v2/sharp_ray.json`（SHA-256 `795935b69ca105b4ed0a4b52fc83de6f0c9f6ec424ed5d00b2cd953758f733f3`）。此仿真按已知构造谱生成统计量，不是给待评算法提供 p。

**复核入口：** [实证脚本、SHA 和已审计切点](INTEGRATED_EMPIRICAL_20261204.md#reproduction) · [头尾反例的标准库算术](INTEGRATED_THEORY_20261204.md#tiny-arithmetic-reproduction-no-external-dependencies) · [解析常数与 Lean 复跑](../../../Claude_worksapce/theory_extension_20261204/README.md#快速复跑)。机器或没有回执的硬件状态，以其他执行记录为准。
