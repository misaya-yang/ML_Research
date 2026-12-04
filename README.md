# ICML 2027 · 研究主仓

**[周末开跑入口：精确采样、双卡实验和已验结果](experiments/a1_fractional/budget_hull/colab_pipeline/WEEKEND.md)**

**目前没有已经通过投稿门槛的主线。** 当前版本不是运行日志备份，只保存两条可复用的研究线、能改变决策的负结果和最小证据。这次整理不启动实验，不恢复定时任务。

1. **精确采样：旧子后验应用停止；单源分数幂理论与实证已分线。** [目前统一入口](experiments/a1_fractional/budget_hull/README.md)。 [单源整数幂定理](experiments/pro_screen/theory_review_20261130/exact_powering_complete_theorem.md) · [异质多源定理](experiments/pro_screen/theory_review_20261130/exact_monomial_instance_optimality_full.md) · [A2 展平边界](theory/proofs/a2_power_flattening.md)。[60 题终稿裁决](archive/a1_rescue_evaluation/DECISION.md)和[逐题强基线对照](archive/a1_rescue_hybrid/receipts/a1-recursive-control-20261202/audit.json)只回答各自的访问条件和成本口径，不证明实际提速。
2. **Agent 正确率：保能改变实验设计的证据，不宣称已经赢。** [四题作者评分](results/shared_assumption/official-score-receipt.json)与 [Astropy 格式对照原始运行](experiments/agent_correctness/paired_ceiling/format-tests-13453/runs.json.gz)说明何时根本没有候选可挑，何时自测没触发契约。没有未见、同预算的胜出结果。

其他旧方向只保 [关键结果及去留](RESEARCH_INDEX.md)。可运行的仓内小检查：

```sh
python3 -B verify_core.py
```

这会从已保存的逐题回执复算，不运行模型，不等同于重做原始采样。精确整数幂的采样器代码和 A1 的三基线复算输入也在仓内。旧 Colab 入口单独保留以免影响现有未提交工作，不视为现役路线。

## 路径

- 日常开发：M4 Max 上 `~/paper_project/ICML_2027`，新增成果按主题随 Git；只有获批才开新实验。
- 运行原始数据：`results/local_runs/`，仅本机，不进 Git。
- 完整旧快照：本机同级 `~/paper_project/archive/ICML-2026-12-02/pre-prune-de2f4d8.tar.gz`（含 SHA-256），以及 Git 历史 `de2f4d8`。旧文中的归档和本机路径以该快照为准。当前版本不再同步这些原件。
- 确需并行工作树，统一在 `~/paper_project/archive/worktrees/`，不用顶层同名前缀目录。
