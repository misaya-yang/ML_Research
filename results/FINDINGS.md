# FINDINGS — 论文能站住的东西 vs 已被杀掉的东西（2026-12-05；含 11:02 EST 快照及之后的 Air 补证）

> 原始数据：不入 Git。Air 本机 `results/local_runs/`、box `/workspace/icml_audit/`；待上传 Google Drive，暂存清单 `~/a1_runs/raw_for_drive_20261205/README.md`。
详细数字与来源见 [THEORY](../theory/THEORY.md) / [EXPERIMENTS §7–8](EXPERIMENTS.md)（12-04 及以前的主线结论见两文件前几节和 [CORE](../scripts/a1_fractional/budget_hull/CORE_20261205.md)）；源文件副本在 [box_20261205/data/](../assistant_workspace/grok_workspace/results/box_20261205/)；所有"已证"均为作者推导、未经外部复核。

## A. 可以立论的 solid results
1. **停时门硬币（interleaved_image_wald）精确且直接回应 ICLR #31517 的开放问题。** ICLR §8 L534 把"分数幂的碰撞尺度"列为开放问题，C.1 L1426 称分数幂没有类似停止规则。均匀输入 α=2.75：Image/§8 = 0.151/0.085/0.040（n=10³/10⁴/10⁵），Image Θ(n) 与 Lemma W 同阶（常数约 10×），§8 为 n^1.25。精确性 proved（P7 关闭 H1）+ χ² 全过。**限制**：只有均匀输入的阶匹配；α∈(1,2) 上该门反而劣于直接 Mendo（THEORY A10）。
2. **真机 P4（CALM-L 词级，α=2.75，M=1）**：64 个冻结留出前缀×8 次/臂；Image 13.781 ms、512/512 交付，本地 ICLR §8 为 50.787 ms、509/512（平均耗时快 3.69×，中位数快 2.5×）。内部 Prechecked 是 14.514 ms、512/512，未达比它快 10% 的门槛。四臂预取均为 256（[确认集封存数表](../assistant_workspace/grok_workspace/results/box_20261205/p4_verify/native_receipts/p4-m1-confirm/complete.json)）。该回执未存输出标签，不验证原生输出律；P7 论证的是未封顶算法。只主张此单模型单指数上的墙钟结果，不外推到整段、多输出或近似法。
3. **α∈(1,2) 的结构性理解（下界 + 上界两线一致）**：
   - 定理 A（THEORY B3，与 A7 的"定理 A/A'"重名，正文须改名）：Lemma W = 单标签松弛的最优值 ⇒ 1/d 缺口只能来自跨标签自归一化；
   - CALM/Mendo（k=1）在独立重启类中最优是证明草图（THEORY A8），不是全部精确算法的最优性结论，其与 LW 的差额 ≈ 被拒门扫描成本；
   - 尾常数比 (α−θ)/(1−θ)=1+b/(1−θ)；
   - K=2 LP：α=1.75 任何精确算法 ≥3.253 抽（LW 2.25，但修正下界 max(LW,μ_2)=2.5；UB 3.682），α=2 紧。数值解，无对偶证书。
4. **近似/多输出下界是新的**（ICLR A.8 明说其下界不覆盖多输出与近似）：Z(1)、定理 G、S 重述 Θ(min{1,Mn^{−ρ}})；重尾类一致尾 Z(2) 与精确常数 κ（技术经典，须引 NP05/HNP11/GS12/FKZ13/GHP07）。
5. **联合 TV 高精度区（既有 Qwen/Granite/Mistral 谱，非真机）**：α=2.75，M=32/128，ε=0.5% 时对 plug-in 系列在测试抽数网格上的保守预算比为 1.6–3.1×（点估计 3.3–5.5×）；ε=1% 只有 4/6 格通过，ε=5% 点估计转向近似。hybrid 的 1.45–9.3× 只是同一投影下的点估计；另一种 H2 构造的命题不认证这些数。
6. **整数幂 k 的交叉点（CALM-L/XL）**：在测试的 k=2、3 上 CFTP 少抽，k=4、5、6、8 上 LeaveOut 少抽；k=8 时两模型的 10 秒交付率分别为 82.6% 对 39.6%、78.6% 对 36.7%。18,432 是重复、配置与方法均计入后的试验数，前缀每模型 96 个。
7. **RC**：每次扫描的新抽数逐路径不超过其模拟扫描长度，因此每输出的**期望**代价 ≤UB，而非每条轨迹都不超过常数 UB；批量下小谱 M=128 为 0.58–0.83×UB（描述性旁证），回应 ICLR L534 "跨输出共享样本"开放问题（X1 规模未测）。

8. **固定整数混合的批量局限（48 个 CALM-L 经验词谱，非原生模型判定）**：α=2.75、M=128、上限 131,072 抽，整数幂独立混合的平均联合 TV 至少 19.74%，带回退算法至多 11.21%，差值下界 **8.53 个百分点**（条件于归档谱，联合置信度至少 95%）。M=32 尚无分离，也没有排除自适应近似。见[可复算证书](../assistant_workspace/grok_workspace/theory/box_20261205/integer_product_tv/archive-certified-gap.json)。

## B. 已杀 / 降级
- X1 路由（α<2 增益 0%，α≥2 ≤5.7%）：KILL。α=1.5 主判据 INCONCLUSIVE。
- RC 单输出 M=1：KILL（预注册 PASS 未达成，源记 FAIL；α=1.5 只到 0.966×UB）。非再生构造 NR1–NR4：全 KILL。
- CALM 上"击穿独立 floor"：N5 FRAGILE → N7 KILL（截断伪影）。
- U_N 顺序反转：测试的 N=64/256/1024、M=512/2048/4096/8192 未观测到（最低比 1.50）；不据此否定渐近定理。PoE (1,1) 这项同目标成本比较 KILL。
- 联合 TV "4.3–7.2×"：不成立；CFTP+Mendo 无联合 TV 卖点。
- 校准/UQ：P0 KILL（G3），P1-sim FRAGILE（G4），P3 KILL；G5/G1 文献 KILL。UQ 只能作应用小节，除非 P2 PASS。
- D7 原结论 o(M)：撤回，换 D7′ Θ(M)。
- P1 R3 指数尾：降级为引用 ICLR Lemma 10。L1 不可能性：非新（Dots 优先）。

## C. 新颖性表摘要（[NOVELTY](../assistant_workspace/grok_workspace/theory/box_20261205/theory_gemini_align/NOVELTY.md)，已按 ICLR 全文更新）
| 结果 | 判定 |
|---|---|
| cftp 对 q_k 精确 | 已知（ICLR Thm 1/Lemma 6–7，Lean） |
| CFTP 指数尾（R3） | 已知（ICLR Lemma 10 更强）→ 引用 |
| 惰性交错保持分布 | 新，工程级 |
| sample_old 精确 + E[T_old] 恒等式 | 已知 / 直接推论（Wald + Mendo Thm 2） |
| **停时门硬币 + 成本上界** | **新，直接回应 ICLR 开放问题**（主卖点候选） |
| Z(2) 一致尾 n^{−ρ} | 设定新，方法标准 |
| κ 常数、ρ=1 无 log | 常数新，机制经典 |
| Z(1) 近似/弃权 TV 下界 | 新（技术同 ICLR Thm 2，须引用） |
| 定理 G 多输出联合 TV | 新（陈述层面） |
| S 重述 | 新的综合陈述 |
| D7′ | 不主张新颖 |

## D. 必须带进正文的诚实限定
- Lemma W 第 2 步引 ICLR Thm 2；下界用 max(LW, μ_⌈α⌉)。
- α<2 不得写"对 ICLR"；改称 CALM/Mendo（k=1）。
- ICLR 臂是本地复现（逐式忠实，Fraction 精确复现其论文成本 5、33/2、93/2、50/7），非作者二进制。
- [三个有限核心的 Lean 编译回执](../Claude_worksapce/theory_extension_20261204/lean/README.md)存在；12-05 的整套新增定理和无限分布推广并未形式化。ICLR 的已有形式化不能移用到我们的算法。
