# 核心实验报告：Wald-Stopped 精确幂采样

截至 2026-12-04 21:50 EST。每个数字后面给出来源文件。

- `evidence/…` 是 Git 内的精简回执。
- `results/local_runs/…` 只在本机，不入 Git，其 SHA-256 记录在 Git 内回执里。
- 判定只写 **PASS / KILL / FRAGILE / UNFINISHED**。

简称：
- `S` = [evidence/20261204_summary.json](../experiments/a1_fractional/budget_hull/evidence/20261204_summary.json)
- `G4` = [box_g4_20261204/G4_RESULTS.md](box_g4_20261204/G4_RESULTS.md)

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

**墙钟。** 旧词级 A100 上，纯 Wald 对 factorial-640 的全请求 pooled p95 为 155.24 对 61.22 ms。在 50 ms 截止下，交付率为 60.55% 对 0%。精确法在尾延迟上不占优，不能写成全面赢近似。来源：[FOLLOWUP_REPORT](../experiments/a1_fractional/budget_hull/FOLLOWUP_REPORT.md)。

**Slack-Wald：数学成立，不作 GPU 主张。** 在 32 个旧 Qwen 谱上，TV 保证 0.03 时的付费自校准平均比 Wald 多花约 1.1%，0/32 个语境预测更便宜。来源：[SLACK_DECISION](../experiments/a1_fractional/budget_hull/colab_pipeline/SLACK_DECISION_20261204.md)。

**不主张答题正确率提升。** 数学任务没有打赢同预算多数票，见 [A100 历史报告](../Claude_worksapce/A_STAR_Long/A100_RESULTS_20261203.md)。

## 5 联合批采样对独立 floor（G4，box 快照，2026-12-04）

这一节比较的是批量 M 个输出的 simple 联合门与独立下界 floor（成本比，小于 1 即打败 floor）。目标律是 CALM 经验直方图 $\hat p$。

| 试验 | 结果 | 判定 |
|---|---|---|
| N2-C：156 个新 CALM-L 语境，$\hat p$ 取 2^20 | M=128 时 0.718 [0.689, 0.750]；M=512 时 0.406 [0.384, 0.431] | PASS（仅对 $\hat p$） |
| N3/N4：CALM-XL 复现 | M=128 时 0.604 / 0.617 | PASS（仅对 $\hat p$） |
| N5：深度加到 2^22（32 个语境） | M=128 时从 0.748（2^20）升到 1.004 [0.949, 1.072]；抽稀回 2^20 又回到原值 | FRAGILE |
| N6：深度 2^24，M=1024，8 个语境 | α=1.25 时 0.198 [0.161, 0.267]；α=1.5 时 0.730 [0.654, 0.876]。随深度单调上升：α=1.5 下 2^20 / 2^23 / 2^24 依次为 0.278 / 0.560 / 0.730 | PASS，但被深度侵蚀 |
| N7 中期（嵌套抽稀 2^20→2^24） | ratio 一直在涨，预注册的 $a-bN^{-c}$ 拟合不收敛 | KILL（中期）；2^25 和 2^26 终判为 UNFINISHED |
| S11：Qwen 精确 logits，α=1.5 | 对 floor 为 1.80 / 1.59 / 1.42（M=8/128/256）；对精确 CFTP-Mendo 为 0.90 → 0.71 | 对 floor KILL，对 Mendo PASS |

**解释。** 这与 [THEORY.md §2](THEORY.md#2-联合批采样与尾部深度g4-新增box-快照) 的 D1/D2 一致：CALM 尾部 θ≈0.72–0.86，大于 b，所以“打败 floor”主要来自直方图截断；在真实分布上，任何精确算法的期望成本都是无穷。原始 JSON 留在 box 和 G4 上，路径见 `G4` 各节。预注册文件在 [prereg/](box_g4_20261204/prereg/)。

## 6 尚未进入本报告

以下内容在进行中或尚未合并，本报告没有引用其中任何数字：

- `experiments/a1_fractional/budget_hull/REPORT_20261204_AIR.md`：另一个 agent 21:31 仍在写，未提交。
- Dots 分支 `dots/a1-integer-crossover-20261204` 和 `dots/a1-moment-proof-20261204`：仍在活跃提交，未合并。

更细的逐项索引：[EXPERIMENT_INDEX_20261204](../experiments/a1_fractional/budget_hull/EXPERIMENT_INDEX_20261204.md) · [INTEGRATED_EMPIRICAL](../experiments/a1_fractional/budget_hull/INTEGRATED_EMPIRICAL_20261204.md)。
