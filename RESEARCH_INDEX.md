# 证据与去留

## 主线（现役）

| 部分 | 当前结论 | 入口 |
|---|---|---|
| 理论 | T1 整数全 k 紧阶，T2 非整数全矩最优，T3 有限预算前沿与厚头分离，T4 有限字母表 cap 最小最大，T5 截止保真度证书，联合批下界与深度不可能性 | [mainline/THEORY.md](mainline/THEORY.md) |
| 实验 | 同等逻辑抽数下 Wald 对 CFTP+Mendo PASS（如 CALM-L α=2.75 为 94/192 对 16/192）；短预算回退回放 PASS；精确整数保底 KILL；墙钟 p95 不占优；联合批打败 floor 的结论随直方图深度变成 FRAGILE 或 KILL | [mainline/EXPERIMENTS.md](mainline/EXPERIMENTS.md) |
| 先行工作 | 和 ICLR #31517、CALM §5、Mendo、ERS 的同口径边界 | [INTEGRATED_PRIOR_ART](experiments/a1_fractional/budget_hull/INTEGRATED_PRIOR_ART_20261204.md) |
| 进行中 | 不可能定理加近似精确采样器的重构（box），Dots 的 integer-crossover 和 moment-proof 分支（未合并），双卡流水线 | [WEEKEND](experiments/a1_fractional/budget_hull/colab_pipeline/WEEKEND.md) · [A1 入口](experiments/a1_fractional/budget_hull/README.md) |

## 已停方向（只留会改变决策的负结果，均在 `archive/`）

- **A1 子后验/答题：** 60/60 终稿没有满足预注册的成本与精度。见 [DECISION](archive/a1_rescue_evaluation/DECISION.md)。
- **Agent 正确率：** 四题共 20 个候选，9 个通过，但有两题候选全错，没有选择器增益。见 [archive/dead_directions/agent_correctness](archive/dead_directions/agent_correctness/)。
- **扩散 MDG：** 配对差 +0.00252 [−0.00346, +0.01004]，未赢。见 [e6_summary.json](archive/dead_directions/diffusion_audit/e6_summary.json)。
- **前缀复用 MBPP56、Duet 跨分词器、Duet 读行、APD：** 见 `archive/dead_directions/`。
- **旧计划、审稿、runbook、被取代的报告：** 分别在 `archive/plans_reviews/`、`archive/runbooks/`、`archive/superseded/`。

完整的旧快照在 Git 历史里，从 `de2f4d8` 起；本次整理前的备份标签为 `backup/pre-consolidate-20261204`。
