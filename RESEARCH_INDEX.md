# 证据与去留

## 主线（现役）

| 部分 | 当前结论 | 入口 |
|---|---|---|
| 论文主线 | 以样本黑盒的有限截止交付和可修订首答为主，连接整数/分数幂的抽样复杂度 | [核心结果和手稿](experiments/a1_fractional/budget_hull/CORE_20261205.md) |
| 理论 | 有序整组的有限截止交付上确界；二元修订超额的锐常数；三分类严格超出 Fisher 下界 | [mainline/THEORY.md](mainline/THEORY.md) |
| 证据 | CALM-L 三阶段法提高抽数截止的整组交付比例，全体平均墙钟未变快；混合预览赢固定近似均时，尚未赢强自适应近似 | [mainline/EXPERIMENTS.md](mainline/EXPERIMENTS.md) |
| 先行工作 | 和 ICLR #31517、CALM §5、Mendo、ERS 的同口径边界 | [先行工作](experiments/a1_fractional/budget_hull/INTEGRATED_PRIOR_ART_20261204.md) |
| 在跑 | N7 深度数据与 Joint90 原生强对照尚未封存，不能计作主线结果 | [核心结果](experiments/a1_fractional/budget_hull/CORE_20261205.md) |

## 已停方向（只留会改变决策的负结果，均在 `archive/`）

- **A1 子后验/答题：** 60/60 终稿没有满足预注册的成本与精度。见 [DECISION](archive/a1_rescue_evaluation/DECISION.md)。
- **Agent 正确率：** 四题共 20 个候选，9 个通过，但有两题候选全错，没有选择器增益。见 [archive/dead_directions/agent_correctness](archive/dead_directions/agent_correctness/)。
- **扩散 MDG：** 配对差 +0.00252 [−0.00346, +0.01004]，未赢。见 [e6_summary.json](archive/dead_directions/diffusion_audit/e6_summary.json)。
- **前缀复用 MBPP56、Duet 跨分词器、Duet 读行、APD：** 见 `archive/dead_directions/`。
- **历史审稿与会改变决策的证据：** 见 `archive/`。被替代的计划和操作手册可从提交 `1e26a1a` 找回。

完整的旧快照在 Git 历史里，从 `de2f4d8` 起；本次整理前的备份标签为 `backup/pre-consolidate-20261204`。
