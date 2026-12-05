# 证据与去留

仓库布局（12-05 整理）：共享的 `theory/`、`scripts/`、`plans/`、`results/`、`paper/` 只收复核 PASS 的材料；各 AI 的草稿在 `assistant_workspace/<ai>_workspace/`；规则见 [AGENTS.md](AGENTS.md)。

## 主线（现役）

| 部分 | 当前结论 | 入口 |
|---|---|---|
| 论文主线 | 以样本黑盒的有限截止交付和可修订首答为主，连接整数/分数幂的抽样复杂度 | [核心结果和手稿](scripts/a1_fractional/budget_hull/CORE_20261205.md) |
| 理论 | 有序整组的有限截止交付上确界；二元修订超额的锐常数；三分类严格超出 Fisher 下界 | [theory/THEORY.md](theory/THEORY.md) |
| 证据 | CALM-L 三阶段法提高抽数截止的整组交付比例，全体平均墙钟未变快；混合预览赢固定近似均时，尚未赢强自适应近似 | [results/EXPERIMENTS.md](results/EXPERIMENTS.md) |
| 先行工作 | 和 ICLR #31517、CALM §5、Mendo、ERS 的同口径边界 | [先行工作](scripts/a1_fractional/budget_hull/INTEGRATED_PRIOR_ART_20261204.md) |
| 12-05 新增 | 均匀源 α=2.75 的停时门改善 ICLR §8 复现的抽数；不能据此宣称对一般源打赢。单输出 P4 墙钟是局部结果。α=1.75 的二分类 LP 数值为 3.253，未给出独立对偶证书；可达上界 3.682。N7 与校准 P0/P3 的预设目标未达成。 | [可立论结果](results/FINDINGS.md) · [理论 §5](theory/THEORY.md) · [实验 §7](results/EXPERIMENTS.md) |
| 尚待回答 | P4 墙钟能否推广、RC 能否在 X1 大批量节省一半、Joint90 能否赢强自适应近似。对称化 LP 已有小 K 探针，不能当作收敛证书。排期是归档时状态，不是实时 GPU 队列。 | [排期](plans/NEXT.md) |
| 运行工具 | 已入库的 Colab 分配脚本与操作说明，和论文实验回执分开维护 | [操作手册](scripts/a1_colab/GPU_CLAIM.md) |

## 已停方向（只留会改变决策的负结果，均在 `archive/`）

- **A1 子后验/答题：** 60/60 终稿没有满足预注册的成本与精度。见 [DECISION](archive/a1_rescue_evaluation/DECISION.md)。
- **Agent 正确率：** 四题共 20 个候选，9 个通过，但有两题候选全错，没有选择器增益。见 [archive/dead_directions/agent_correctness](archive/dead_directions/agent_correctness/)。
- **扩散 MDG：** 配对差 +0.00252 [−0.00346, +0.01004]，未赢。见 [e6_summary.json](archive/dead_directions/diffusion_audit/e6_summary.json)。
- **前缀复用 MBPP56、APD：** 见 `archive/dead_directions/`。
- **Duet 跨分词器、Duet 读行：** 见 [archive/duet/README.md](archive/duet/README.md)。
- **历史审稿与会改变决策的证据：** 见 `archive/`。被替代的计划和操作手册可从提交 `1e26a1a` 找回。

完整的旧快照在 Git 历史里，从 `de2f4d8` 起；12-04 整理前的备份标签为 `backup/pre-consolidate-20261204`；12-04 [box 快照](archive/superseded/box_g4_20261204/)已归档；12-05 [快照来源和九项勘误](assistant_workspace/grok_workspace/results/box_20261205/README.md)保留历史原文，不是实时结果。
