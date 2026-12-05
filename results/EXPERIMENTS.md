# 核心实验报告：Wald-Stopped 精确幂采样

> 原始数据：不入 Git。Air 本机 `results/local_runs/`、box `/workspace/icml_audit/`；待上传 Google Drive，暂存清单 `~/a1_runs/raw_for_drive_20261205/README.md`。

2026-12-05：§7 收录 11:02 EST 的 box 快照；§8 单列之后可在 Air 复算的归档证书。原生实验、经验谱回放、数学推导和在途任务分开列示。

- `evidence/…` 是 Git 内的精简回执。
- `results/local_runs/…` 只在本机，不入 Git，其 SHA-256 记录在 Git 内回执里。
- 判定只写 **PASS / KILL / FRAGILE / INCONCLUSIVE / UNFINISHED**；没有预注册判据的描述性结果记为 **DESCRIPTIVE（no preregistered verdict）**。

简称：
- `S` = [evidence/20261204_summary.json](../scripts/a1_fractional/budget_hull/evidence/20261204_summary.json)
- `G4` = [grok_workspace/results/box_20261205/g4_calm/RESULTS.md](../assistant_workspace/grok_workspace/results/box_20261205/g4_calm/RESULTS.md)

## 原生实验：有序整组交付

- **α=2.75 三阶段 vs 串行精确，原生 G4。** 32 个新 CALM-L 二选一语境、每臂 384 次。192 抽前交付 142/384 vs 44/384（+25.52 pp，95% 区间 [13.80, 36.46]）；256 抽时 +26.82 pp [10.42,42.45]。全体平均 4.477 vs 4.465 ms，没有墙钟优势。[回执与分析](../scripts/a1_fractional/budget_hull/colab_pipeline/ORAL_ALPHA275_NATIVE_RESULT.md)
- **可修订预览 vs 固定近似，独立原生 G4。** 24 个语境、每臂 288 次。平均首答 3.618 vs 4.072 ms，p95 4.164 vs 4.142 ms；288/288 最终有序标签与精确对照相同，18 个真正预览全修订，没有可复用的整组提前量。[原生回执](../scripts/a1_fractional/budget_hull/colab_pipeline/ORAL_ALPHA275_HYBRID_HOLDOUT_RECEIPT.json)
- **不能外推的部分。** 这些实验限制在固定前缀的二元标签，并不证明整段自由生成更好。Joint90 对强自适应近似的原生试验未封存；目前只有 [CPU 证书](../scripts/a1_fractional/budget_hull/adaptive_approx_275/README.md)。完整决策与复跑入口见 [CORE](../scripts/a1_fractional/budget_hull/CORE_20261205.md)。

## 整组服务外推：强基线没有被击败

- **H1，CALM 原生 48 个语境，4 秒且 65,536 物理抽上限。** Simple 73/192、加权前缀 81/192、CFTP-Mendo 对照 40/192。Simple 对最强对照为 −4.17 pp [−11.46,+3.13]（逐比较配对 95% 区间），不能用打赢 Mendo 代替打赢调好的对照。[封存回执](../scripts/a1_fractional/budget_hull/evidence/calm-native-unrestricted/h1.json)
- **Domain-L，WikiText 的 48 篇文章、每篇 6 次。** Simple 185/288、加权前缀 175/288、Mendo 139/288；预注册判定未建立跨域迁移。这不是整段语义质量评估。[封存回执](../scripts/a1_fractional/budget_hull/evidence/calm-native-unrestricted/domain-l.json)

## 1 同等逻辑抽数下，Wald-Stopped 对 CFTP+Mendo：PASS

CALM 原生四 token，旧 A100 归档按 32,768 次逻辑抽样重切，每臂 192 次试验，区间为语境配对 95%。这里比的是抽数，不是墙钟。来源：`S.stage2_same_physical_cap`。

| 设置 | Wald 交付 | CFTP+Mendo 交付 | 差 [95%] |
|---|---|---|---|
| CALM-L α=2.75 | 94/192 | 16/192 | +40.6 pp [28.1, 53.1] |
| CALM-L α=2.50 | 89/192 | 29/192 | +31.3 pp [21.9, 40.6] |
| CALM-L α=2.25 | 91/192 | 72/192 | +9.9 pp [3.6, 16.1] |
| CALM-XL α=2.75 | 83/192 | 16/192 | +34.9 pp [23.4, 46.9] |

## 2 短预算：Wald 加同前缀回退，对固定 2/3 混合：PASS（回放）

这是 48 个旧留出语境的 CPU 同源回放，640 抽封顶。它不是新盲测，也不是墙钟结果。来源：`S.g4_calm_fallback.vs_mix640.wald_same640_corrected`，原件为 `results/local_runs/a1-critical-frontier-20261204-y4ag2myo/wald640_reconcile_receipt/result.json`。

- 全词表 TV 差 −0.00687 [−0.01149, −0.00135]。
- top16+尾 TV 差 −0.00892 [−0.01352, −0.00335]。

## 3 精确整数保底 448→160→32：KILL

总 cap 为 640，跨半全 TV 比经验 2/3 混合差 +0.02670 [+0.00913, +0.04854]，不进入确认组。来源：`S.independent_integer_fallback.contrasts.plug_mix23`。

## 4 实用性边界

**墙钟。** 旧词级 A100 上，纯 Wald 对 factorial-640 的全请求 pooled p95 为 155.24 对 61.22 ms。在 50 ms 截止下，交付率为 60.55% 对 0%。精确法在尾延迟上不占优，不能写成全面赢近似。来源：[FOLLOWUP_REPORT](../scripts/a1_fractional/budget_hull/FOLLOWUP_REPORT.md)。

**Slack-Wald：数学成立，不作 GPU 主张。** 在 32 个旧 Qwen 谱上，TV 保证 0.03 时的付费自校准平均比 Wald 多花约 1.1%，0/32 个语境预测更便宜。来源：[SLACK_DECISION](../scripts/a1_fractional/budget_hull/colab_pipeline/SLACK_DECISION_20261204.md)。

**不主张答题正确率提升。** 数学任务没有打赢同预算多数票，见 [A100 历史报告](../Claude_worksapce/A_STAR_Long/A100_RESULTS_20261203.md)。

## 5 联合批采样对独立 floor（G4，box 快照，2026-12-04）

这一节比较的是批量 M 个输出的 simple 联合门与独立下界 floor（成本比，小于 1 即打败 floor）。目标律是 CALM 经验直方图 $\hat p$。

| 试验 | 结果 | 判定 |
|---|---|---|
| N2-C：156 个新 CALM-L 语境，$\hat p$ 取 2^20 | M=128 时 0.718 [0.689, 0.750]；M=512 时 0.406 [0.384, 0.431] | PASS（仅对 $\hat p$） |
| N3/N4：CALM-XL 复现 | M=128 时 0.604 / 0.617 | PASS（仅对 $\hat p$） |
| N5：深度加到 2^22（32 个语境） | M=128 时从 0.748（2^20）升到 1.004 [0.949, 1.072]；抽稀回 2^20 又回到原值 | FRAGILE |
| N6：深度 2^24，M=1024，8 个语境 | α=1.25 时 0.198 [0.161, 0.267]；α=1.5 时 0.730 [0.654, 0.876]。随深度单调上升：α=1.5 下 2^20 / 2^23 / 2^24 依次为 0.278 / 0.560 / 0.730 | PASS，但被深度侵蚀 |
| N7 终判（嵌套抽稀 2^20→2^26，PRED_N7_v3 sha 129375dd 预注册） | 比值（ratio of sums）2^20→2^26：α=1.25 时 0.083→0.277；α=1.5 时 0.281→0.993（mean-of-ratios 1.168）；预注册拟合 100% 落在边界 | **KILL（NO_CONVERGENCE）**：CALM 上“击穿 floor”是截断伪影 |
| S11：Qwen 精确 logits，α=1.5 | 对 floor 为 1.80 / 1.59 / 1.42（M=8/128/256）；对精确 CFTP-Mendo 为 0.90 → 0.71 | 对 floor KILL，对 Mendo PASS |

**解释。** 有限直方图上观察到的成本优势随深度缩小；这与 D1/D2 的条件性预测一致。若源确为满足 θ>b 的无限支持谱，任何精确算法的期望成本无穷。CALM 拟合本身不证明此条件。原始 JSON 留在 box 和 G4 上，路径见 `G4` 各节。N7 v3 预注册在 [PRED_N7_v3](../assistant_workspace/grok_workspace/results/box_20261205/oral_review/phase/K/PRED_N7_v3_20261204_211652.md)，终判拟合在 [n7final/](../assistant_workspace/grok_workspace/results/box_20261205/g4_calm/n7final/)；v1/v2 预注册随旧快照在 `archive/superseded/box_g4_20261204/prereg/`。CALM floor 比值有两种口径：per-context 均值 0.145/0.46 与 ratio of sums 0.083/0.278（`G4` §28 已调和），引用须写明口径。

## 6 仍需完成

N7 已终判 KILL（§5）。Joint90 对强自适应近似的原生验证仍未完成，不列为结果。12-05 新的在跑项见 §7 末尾与 [NEXT](../plans/NEXT.md)。

更细的逐项索引：[EXPERIMENT_INDEX_20261204](../scripts/a1_fractional/budget_hull/EXPERIMENT_INDEX_20261204.md) · [INTEGRATED_EMPIRICAL](../scripts/a1_fractional/budget_hull/INTEGRATED_EMPIRICAL_20261204.md)。

## 7 2026-12-05 新增（box 快照）

判定按各自 PREREG。G4 N5/N6/N7 已并入 §5，此处不重复。来源列路径相对 [box_20261205/data/](../assistant_workspace/grok_workspace/results/box_20261205/)（与 box 上 `/workspace/icml_audit/` 同构），sha256 见 [MANIFEST](../assistant_workspace/grok_workspace/results/box_20261205/MANIFEST.md)。

| # | 实验 | 判定 | 协议要点 | 关键数字 | 来源 |
|---|---|---|---|---|---|
| E1 | **CALM all-k v3（LeaveOut vs CFTP，整数指数 k）** | **DESCRIPTIVE（no preregistered verdict）**；已完成，交叉点 k=3→4 | 历史面板每模型 96 前缀×6 个指数×2 模型×4 臂×4 重复 = 18,432 次计分，不是 18,432 个独立前缀；G4，09:29 EST 结束；ledger sha 9a4f770c… | 付费抽数 LO−CFTP（L）：k2 +2539 [1685,3509]、k3 +4331（CFTP 便宜）；k4 −12725、k5 −42763、k6 −55456、k8 −79435（LO 便宜，CI 均不含 0）；XL 同号。10 s 交付率 k8：L 上 82.6% 对 39.6%，XL 上 78.6% 对 36.7%。k≥5 的 CFTP/BR 均值受 262144 截断，是下界 | g4_calm/allk_v3/RESULTS_allk_v3.md |
| E2 | **PoE Qwen7B×Qwen1.5B（词表对齐）** | Gate A PASS；(2,2) PASS 2.2×；(1,2) PASS 小；(2,1) INCONCLUSIVE；(1,1) KILL | 64 ctx×512 reps，cap 2^18，0% 截断，G4 CPU；PREREG sha 867d487d… | mono/naive：(1,1) 1.27、(2,1) 0.96、(1,2) 0.89、(2,2) 0.447（差值 95% CI [−72.1,−26.1]）。只比 naive 拒绝，无实用胜出主张；单项式采样器精确性未重测 | g4_poe_orderrev/RESULTS.md |
| E3 | **U_N 顺序反转（M≤8192）** | KILL（范围内无反转） | N∈{64,256,1024}，M∈{512..8192}，48 reps/格 | r=cost(α=1.5 joint)/cost(k=2 CFTP) 最小 1.50（CI 下界 1.36），从不 <1；非单调 | 同上 |
| E4 | **P4 iclr-m1 复核（Image vs 本地 ICLR §8 复现，CALM-L，α=2.75，M=1）** | **FRAGILE**（数字 PASS，头条有条件） | dev 16/confirm 64 前缀，预注册，共同随机数配对，同卡 RTX PRO 6000；原始回执 sha 全部吻合 | 512 次/臂，Image 512 次交付、13.781 ms、506 行；本地 §8 为 509 次、50.787 ms、2,517 行。全尝试平均耗时比 0.271（前缀配对单侧 95% 上界 0.316）；仅双方交付 0.286，失败罚满 SLA 0.234，中位数比 0.399；集中/弥散层 0.549/0.226。内部 Prechecked 为 512 次、14.514 ms、546 行，**未达对它快 10% 的门槛**。各臂独立选出的预取都是 256。15 个模拟分布 χ² 未发现偏差；原生时延回执未记录输出标签 | [封存数表](../assistant_workspace/grok_workspace/results/box_20261205/p4_verify/native_receipts/p4-m1-confirm/complete.json) · [复核报告](../assistant_workspace/grok_workspace/results/box_20261205/p4_verify/VERIFY_REPORT.md) |
| E5 | **均匀输入 α=2.75：Image vs §8 标度** | proved-order + numeric（回执 C++） | n=10³/10⁴/10⁵ | Image/§8 = **0.151 / 0.085 / 0.040**；§8 ≈3.4–3.7·n^1.25，Image ≈2.5–3.1·n（Θ(n)，与 LW≈0.25n 同阶，常数约 10×） | theory_gemini_align/numeric/p7/uniform_frac_scale.json；ICLR_FULLTEXT_CHECK.md §2 |
| E6 | **联合 TV 同等-TV 曲线（纯 Wald vs plugin 族）** | **FRAGILE** | α=2.75，3 个已存全词表谱家族×各 64 前缀；M=32/128；比较预设抽数网格。Monte Carlo，Hoeffding 99% 族内、Bonferroni K=2607 | ε=0.5%：6/6 PASS，点比 3.3–5.5×、认证 1.6–3.1×；ε=1%：点比 1.7–2.8×，认证 4/6（Granite 0.91/0.99）；ε=2% 打平；ε=5% plugin 更省。交叉点 n*≈2.6–3.6×E[T_M]。"4.3–7.2×"不成立。CFTP+Mendo 在 ε=1% 无联合 TV 卖点（0.96–1.50） | jointtv_equal/RESULTS.md、tables.md |
| E7 | **Wald+plugin 补齐 hybrid** | 点估计强，**未认证**（UNFINISHED：TV 上界在做） | 同上 | 同等 TV 下近似/hybrid：ε=0.5% 7.1–9.3×、1% 4.3–5.4×、2% 2.6–3.4×、5% 1.45–1.9×；ε=1% 只需 1.37–1.52×E[T]。点估计比较的是 top-1 计数投影，不能充当全联合 TV 上界。另一个预留新样本的 H2 设计有 Proposition 1；toy 200/200 成立，朴素 H1 66/200 失败，不追认用全部 n 条计数补齐的旧实验 | jointtv_equal/RESULTS.md；hybrid_bound/PROPOSITION.md |
| E8 | **X1：α∈(1,2) 差距诊断（4 模型×256 语境，数值求积）** | α=1.5 主判据 **INCONCLUSIVE（R4）**；路由 **KILL** | PREREG 08:15 EST sha 9ff557fd… | C/LW 中位 1.111/1.332/1.794 [1.776,1.808]/1.897（α=1.1/1.25/1.5/1.75），≈1/d；路由增益 α=1.5 0.0%，α≥2 1.8–5.7%（<15%）；W 门/C 门成本恒为 2.000（r=2 门 1/r 效率损失）。**注**：α<2 的"C"应改名 CALM/Mendo；α=1.75 用 max(LW,μ_2) 后 C/max 1.869 | x1_gap/RESULTS.md；x1_summary.json |
| E9 | **RC 上界线 M=1** | **KILL**（预注册 PASS ≤0.9·UB @α=1.5 未达成；预注册只定义 PASS，源文件记作 FAIL） | X1 1024 语境数值求积（非 MC；α≤1.25 的网格截在 10¹⁵，扫描长度恒等式相对差最高 4.6%，近 1 比值不宜宣称精确到小数末位） | RC/UB 中位 1.0000/0.9992/0.9656 [0.9644,0.9674]/0.8653 [0.8597,0.8717]（α=1.1/1.25/1.5/1.75） | theory_alpha12/upper/RESULTS.md；out/rc_x1_M1.json |
| E10 | **RC 批量（小谱，旁证）** | **DESCRIPTIVE（no preregistered verdict）**；Zipf V=20000 为 MC 噪声；**X1 规模 UNFINISHED** | 单输出成本/UB | [.5,.3,.15,.05]：α=1.25 M=1/16/128 = 0.971/0.829/0.781；α=1.5 0.943/0.851/0.829。Zipf V=2000：α=1.25 0.98/0.92/0.585；α=1.5 1.11±0.11（噪声）/0.88/0.738。V=20000：M=1 1.12±0.19、M=16 1.30±0.18（重尾 MC 噪声，可证 ≤1） | upper/RESULTS.md Batch；out/rc_exact.json、rc2_batch_zipfV20000.json |
| E11 | 非再生构造 NR1–NR4 | 全部 KILL | 2×10⁵ 样本/格 χ² | NR1 χ² p≤1e−216；NR2 p≤1e−41；NR3 精确但 1.87–2.69×UB；NR4 z=−27.6 | upper/RESULTS.md §U2；out/nr_exact.json |
| E12 | **校准/UQ P0（精确 q_α 作为校准解码目标）** | **KILL（G3）** | Monkey Business MATH，5 模型×128 题×10k 样本 | 多数投票在同等或更低成本下比精确 q_1.5 准 2.5–9 pp（5/5 模型）；ECE 随 α 单调上升 | calib_uq_scan/PILOTS.md；p0/ |
| E13 | **校准/UQ P1-sim（近似采样器是否扭曲 UQ）** | **FRAGILE（G4）** | SIR16/SIR64 vs 精确 | SIR16 α=1.5/2 DISTORTION-REAL（ΔECE 至 +0.076）；SIR64 消失（≤0.022）；精确目标本身 vote-share ECE 0.11–0.50 ≫ 采样器扭曲 | 同上；p0/p1sim_results.json |
| E14 | **校准/UQ P3（小 n 语义熵估计）** | **KILL** | n=10，门槛 ≥20% RMSE 增益 3/5 | 最大增益 0.9% | calib_uq_scan/p3/RESULTS_P3.md |
| E15 | 校准/UQ G5、G1 | 文献 KILL | — | G5 已被 e-process 工作覆盖；G1 split-conformal 与采样器精确性无关 | calib_uq_scan/PILOTS.md |
| E19 | X2–X4、S5–S9、SA/SC（12-04 G4 CPU 系列） | 见源文件（X1 精确 PASS；α≥2.25 KILL；X4 KILL；SC 成本 KILL） | — | — | g4_calm/RESULTS.md |

**在跑 / 已预注册未出数（UNFINISHED）**

- RC 批量 X1 规模（PREREG 10:55，box CPU 验证阶段）— theory_alpha12/upper/batch/
- 对称化 LP（PREREG_SYM ~11:00）：探针 K=4 α=1.75 LP 4.185（LW 2.75，E J_2 3.219，UB 6.828，对偶界吻合）；K=3 α=1.9 4.426；K=4 α=1.9 4.990。**探针数字，未过 H 收敛检查** — lower/sym/probe.jsonl
- hybrid TV 认证上界 — jointtv_equal/hybrid_bound/
- 校准 P2（TriviaQA 语义熵，新 G4，PREREG 10:40）— calib_uq_scan/p2/
- P4 跨模型/指数推广（PREREG 10:40）见 [冻结设计](../assistant_workspace/grok_workspace/results/box_20261205/p4_general/PREREG.md)。不要混同旧 G4 单独的 M=32 批量实验：后者 8 s/131,072 行，[旧卡开发集封存](../assistant_workspace/grok_workspace/results/box_20261205/p4_verify/native_receipts/p4-m32-dev/complete.json)：Image、Prechecked、§8、pair 交付 32/32、32/32、30/32、11/32。Air 留存状态已进入 confirm；截至 16:20 UTC 本机尚无该实验的 confirm 封存件。以上不是确认集成绩，也不是另一份 2 s/32,768 行开发集。

## 8 12-05 补充：何时只混合整数幂不够（CPU 归档，非真机）

固定 α=2.75、48 个 CALM-L 词级前缀，每个前缀有两半存档经验分布。目标是同一经验源上 M 个独立输出的联合律。比较方可为每个经验谱任选固定整数幂混合权重，每个输出独立使用同一组权重；**不是**对任意近似算法的下界。另一方让精确算法在抽数上限内运行，若超限则回退；通过与不封顶版本耦合，整体 TV 至多等于超限概率，不假定按时返回组条件精确。

| M / 物理抽数上限 | 任意上述混合：平均联合 TV 下界 | 带回退算法：平均联合 TV 上界 | 差的下界 |
|---|---:|---:|---:|
| 32 / 32,768 | 0.07696 | 0.13701（26/384 超限） | −0.06005：未建立分离 |
| 128 / 131,072 | 0.19741 | 0.11214（32/576 超限） | **+0.08527** |

置信度对每个比较至少 95%，条件是这些存档谱固定；不是新前缀或原模型真实词分布的置信度。M=128 确认的是这类混合的保真上限，不能推出墙钟更快、生成更好，或击败自适应近似。见[适用范围与推导](../assistant_workspace/grok_workspace/theory/box_20261205/integer_product_tv/PRODUCT_TV_PROJECTION.md)、[数值证书](../assistant_workspace/grok_workspace/theory/box_20261205/integer_product_tv/archive-certified-gap.json)。从仓库根目录复算：`python3 assistant_workspace/grok_workspace/theory/box_20261205/integer_product_tv/recompute_gap.py`。
