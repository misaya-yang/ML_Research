# ICML 2027 研究仓库

这页是入口：当前状态、每个文件夹装什么、去哪里找东西。2026-11-30 整理过一次，已停的题都移进了 `archive/`。

## 当前状态

- **主线未定。** 11-22 至 11-30 共开过 14 个题，逐题结论见 [RESEARCH_INDEX.md](RESEARCH_INDEX.md)。唯一没被门槛杀掉的是 A1 双源精确乘积采样（第 9 节），尚未决定是否作为主投。
- **仍挂着的进程：** 11-23 启动的 Goedel 进程，在 `results/local_runs/first-proof-study-20261123/` 下，其中一个处于暂停状态。Codex 已于 11-30 停止。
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
| A1 的实验 | [results/pro_screen/README.md](results/pro_screen/README.md)，代码在 `experiments/pro_screen/` |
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
