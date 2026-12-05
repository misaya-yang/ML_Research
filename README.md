# ICML 2027 · 样本黑盒精确幂采样

**主线：** 只能抽未知分布 p 的 IID 样本时，精确或可认证地生成 $q_\alpha\propto p^\alpha$。我们的采样器是 Wald-Stopped。理论部分包括整数 k 的全 k 紧界、非整数 α 的全矩最优、有限 cap 下的最小最大与保真度证书，以及联合批采样的不可能性。论文目标是 ICML 2027，摘要 2027-01-15 截止，全文 2027-01-23 截止。

- [理论推导索引（带证明状态）](mainline/THEORY.md)
- [核心实验报告（数字附来源）](mainline/EXPERIMENTS.md)
- [证据与去留](RESEARCH_INDEX.md)
- [Agent 规则](AGENTS.md)

## 目录

| 路径 | 内容 |
|---|---|
| `mainline/` | 理论索引、核心实验报告、G4 联合批快照 |
| `experiments/a1_fractional/` | 主线代码、证明稿和精简回执（`budget_hull/evidence/`）；双卡流水线在 `budget_hull/colab_pipeline/` |
| `Claude_worksapce/` | 理论证明源文件（`theory_pro/`、`theory_extension_20261204/`、Lean 核）和 A100/CALM 实证（`A_STAR_Long/`） |
| `experiments/pro_screen/` | 整数幂与多源单项式的早期完整证明 |
| `theory/proofs/` | A2 展平（0<α<1）组件 |
| `experiments/a1_colab/`、`night_*.py`、`RUNBOOK_COLAB.md` | 答案池夜间流水线。仍有进程在用，保持原位 |
| `archive/` | 停掉的方向、旧计划和审稿、runbook、被取代的文档 |
| `results/local_runs/` | 运行原件，只在本机，不入 Git |

## 检查

```sh
python3 -B verify_core.py
```

这个脚本从已归档的回执复算历史负结果，不跑模型。
