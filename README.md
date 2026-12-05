# ICML 2027 · 样本黑盒精确幂采样

**核心问题：** 只能反复抽取未知分布 $p$ 的独立样本时，生成 $q_\alpha(x)\propto p(x)^\alpha$ 的一个样本，或从同一源生成一整组独立样本，分别要付出多少原始抽样？Wald-Stopped 是非整数幂的精确算法；整数幂有单独的算法。

**当前证据：** 同一前缀上，共享预算提高了按抽数截止交付整组的比例，但没有在全部留出语境上缩短平均耗时。单输出的 Image 变体在一个 CALM-L 设置上比本地 ICLR §8 复现更快，这与整组端到端提速不是一回事。有限截止定理讨论最终精确的算法何时能交付，不保证只看准时返回者仍服从目标分布。

- [当前核心结果、手稿和复跑命令](experiments/a1_fractional/budget_hull/CORE_20261205.md)
- [理论推导索引（带证明状态）](mainline/THEORY.md)
- [核心实验报告（数字附来源）](mainline/EXPERIMENTS.md)
- [可立论结果与已杀方向（12-05）](mainline/FINDINGS.md)
- [后续实验与理论排期](mainline/NEXT.md)
- [证据与去留](RESEARCH_INDEX.md)
- [Agent 规则](AGENTS.md)

## 目录

| 路径 | 内容 |
|---|---|
| `mainline/` | 理论索引、核心实验报告、可立论结果、排期，以及 box 快照 `box_20261205/`（12-04 快照已归档） |
| `experiments/a1_fractional/` | 主线代码、证明稿和精简回执（`budget_hull/evidence/`）；双卡流水线在 `budget_hull/colab_pipeline/` |
| `Claude_worksapce/` | 理论证明源文件（`theory_pro/`、`theory_extension_20261204/`、Lean 核）和 A100/CALM 实证（`A_STAR_Long/`） |
| `experiments/pro_screen/` | 整数幂与多源单项式的早期完整证明 |
| `theory/proofs/` | A2 展平（0<α<1）组件 |
| `experiments/a1_colab/`、`night_*.py`、`RUNBOOK_COLAB.md` | 答案池夜间流水线与使用说明；运行状态不由本索引记录 |
| `archive/` | 会改变研究决策的历史证据；旧计划和被替代文档可按 Git 历史查阅 |
| `results/local_runs/` | 运行原件，只在本机，不入 Git |

## 检查

```sh
python3 -B verify_core.py
python3 -B experiments/a1_fractional/budget_hull/verify_weekend_core.py
```

两条命令只读已提交回执并复算，不跑模型。
