# ICML 2027 研究仓库

这页是入口：当前状态、每个文件夹装什么、去哪里找东西。最后更新：2026-12-02，已停的题都移进了 `archive/`。

## 当前状态

- **A1 继续，主投未定。** [A100 开发快照](results/a1_colab/README.md)区分了三件事：跨家族乘积没赢准确率；保留精确目标的前缀法改善了调用成本；实际墙钟计时还没有结论。此前的 [M4 1.5B 基准](experiments/pro_screen/a1_pool_snapshot/REPORT.md)仍单列。
- **Agent 备选。** [固定候选的共享错误解释](results/shared_assumption/README.md)保留条件定理和可复核的失败案例；目前没有比同材料强基线更准。
- **截止：** 摘要 2027-01-14，全文 2027-01-22（AoE）。

## 目录

```
ICML_2027/
├── README.md            本页
├── RESEARCH_INDEX.md    全部题目的结论、关键数字和证据位置
├── RESEARCH_QUESTION.md 11-25 的研究问题（已被实验否定，原文保留）
├── AGENTS.md            给 agent 的规则：分工、A→B→C→D 研究流程、诚信
├── CLAUDE.md            让 Claude 会话导入 AGENTS.md
├── experiments/         仍在用的代码 → experiments/README.md
├── theory/              全部证明，按题分组 → theory/README.md
├── results/             冻结证据和本机运行 → results/README.md
├── archive/             已停的题：代码、计划、旧稿、外部分析包（只读）→ archive/README.md
└── numeric_receipts/    旧线的数值见证（不进 git）
```

| 想找 | 去哪里 |
|---|---|
| 某个题做了什么、结果如何 | [RESEARCH_INDEX.md](RESEARCH_INDEX.md) |
| A1 的证明 | `theory/proofs/two_source_*.md`，[一般定理](theory/proofs/two_source_product_complexity.md) |
| A1 的实验 | [A100 快照](results/a1_colab/README.md) · [早期对照](results/pro_screen/README.md) |
| Agent 备选 | [证据快照](results/shared_assumption/README.md) · [复现](experiments/shared_assumption/REPRODUCE.md) |
| 某个旧题的代码或报告 | [archive/README.md](archive/README.md)，有原路径到新路径的对照表 |
| 某个本机运行目录属于哪个题 | [results/README.md](results/README.md) |
| 旧论文（冷启动 IMH）的复现 | [experiments/REPRODUCE_zh.md](experiments/REPRODUCE_zh.md) |

## 规则摘要

完整规则见 [AGENTS.md](AGENTS.md)。

- 不改任何数字，不覆盖冻结证据：`results/{disclosure,ewt,finite_state,diagnostics,pro}/`、`archive/`，以及不是自己创建的 `results/local_runs/*`。
- 新运行写进新的 `results/local_runs/<名字>/`，这个目录不进 git。
- 新题先按 [experiments/STUDY_TEMPLATE.md](experiments/STUDY_TEMPLATE.md) 写简报，用户批准后才跑。第一个实验先量天花板。
- Agent 不得自行换题或扩大范围。卡住就停下报告。
- 一个题结束或被停，就把代码移到 `archive/`，并在 RESEARCH_INDEX.md 补一行。
