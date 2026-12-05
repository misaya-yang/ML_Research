# ICML 2027 · 样本黑盒精确幂采样

**核心问题：** 只能反复抽取未知分布 $p$ 的独立样本时，生成 $q_\alpha(x)\propto p(x)^\alpha$ 的一个样本，或从同一源生成一整组独立样本，分别要付出多少原始抽样？Wald-Stopped 是非整数幂的精确算法；整数幂有单独的算法。

**当前证据：** 同一前缀上，共享预算提高了按抽数截止交付整组的比例，但没有在全部留出语境上缩短平均耗时。单输出的 Image 变体在一个 CALM-L 设置上比本地 ICLR §8 复现更快，这与整组端到端提速不是一回事。有限截止定理讨论最终精确的算法何时能交付，不保证只看准时返回者仍服从目标分布。

- [当前核心结果、手稿和复跑命令](scripts/a1_fractional/budget_hull/CORE_20261205.md)
- [理论推导索引（带证明状态）](theory/THEORY.md)
- [核心实验报告（数字附来源）](results/EXPERIMENTS.md)
- [可立论结果与已杀方向（12-05）](results/FINDINGS.md)
- [后续实验与理论排期](plans/NEXT.md)
- [证据与去留](RESEARCH_INDEX.md)
- [Agent 规则](AGENTS.md)

## 目录

| 路径 | 内容 |
|---|---|
| `theory/` | 共享理论：[THEORY.md](theory/THEORY.md) 索引、`proofs/`（A2 展平，0<α<1）、`pro_screen_20261130/`（整数幂与多源单项式的早期完整证明） |
| `scripts/` | 共享实验代码：`a1_fractional/`（主线代码、证明稿和精简回执，双卡流水线在 `budget_hull/colab_pipeline/`）、`a1_colab/`（答案池流水线与 GPU 抢卡脚本）、`a1_a100_pivot/`、`calm_native_275/`（CALM-L α=2.75 冻结复现） |
| `plans/` | 共享排期：[NEXT.md](plans/NEXT.md)、[FOLLOWUP_LOCAL_GLOBAL.md](plans/FOLLOWUP_LOCAL_GLOBAL.md)、`ORAL_PIVOT_PLAN_20261205.md`（未入库，待核） |
| `results/` | 共享汇总与报告：[EXPERIMENTS.md](results/EXPERIMENTS.md)、[FINDINGS.md](results/FINDINGS.md)、`a1_colab/`；`local_runs/` 是本机运行原件，不入 Git |
| `paper/` | 手稿：[MANUSCRIPT_FINITE_DEADLINE_POWERING.md](paper/MANUSCRIPT_FINITE_DEADLINE_POWERING.md)、[EXACT_PAPER_SPINE_20261204.md](paper/EXACT_PAPER_SPINE_20261204.md)；当前核心结果见 [CORE_20261205.md](scripts/a1_fractional/budget_hull/CORE_20261205.md) |
| `assistant_workspace/` | 各 AI 工作区：[grok_workspace](assistant_workspace/grok_workspace/README.md)、[codex_workspace](assistant_workspace/codex_workspace/README.md)、[Gemini_workspace](assistant_workspace/Gemini_workspace/README.md) |
| `archive/` | 会改变决策的历史证据和已停方向；Duet 历史在 [archive/duet/](archive/duet/README.md) |
| `Claude_worksapce/` | Claude 的理论证明源文件和 CALM 后端（`A_STAR_Long/calm_quality` 被大量脚本按此路径导入，暂不迁移） |
| 根目录 `night_*.py`、`night_plan.json`、`RUNBOOK_COLAB.md`、`requirements_colab.txt`、`verify_core.py` | 夜间答案池流水线与核心复算；按文件位置定位仓库根，留在根目录 |

写入和提升规则见 [AGENTS.md](AGENTS.md)：各 AI 只写自己的工作区，独立核验 PASS 后才提升到顶层；`results/` 只放汇总，原始数据上传 Google Drive，不入 Git。

## 检查

```sh
python3 -B verify_core.py
python3 -B scripts/a1_fractional/budget_hull/verify_weekend_core.py
```

两条命令只读已提交回执并复算，不跑模型。
