# experiments/

只放仍在用的代码。已停的题在 [../archive/](../archive/README.md)，各题结论见 [../RESEARCH_INDEX.md](../RESEARCH_INDEX.md)。

| 路径 | 是什么 | 状态 |
|---|---|---|
| `pro_screen/` | A1 双源精确乘积采样（`a1*`、`product_batch`、`rare_efficiency`），以及同一轮筛掉的 C1、A4 | A1 精确交付在开发验证，结果见 [results/pro_screen/README.md](../results/pro_screen/README.md)，审查见 [REVIEW_20261130.md](pro_screen/REVIEW_20261130.md) |
| `a1_colab/` | A1 A100 运行、评分、计时和固定面板 | [报告](a1_colab/REPORT.md) · [证据](../results/a1_colab/README.md) |
| `shared_assumption/` | Agent 固定候选、共享盲点和条件定理 | [报告](shared_assumption/REPORT.md) · [复现](shared_assumption/REPRODUCE.md) |
| `ewt/`、`finite_state/` | 旧论文（冷启动 IMH）的复现代码 | 冻结结果 `results/ewt/RESULT.md` 链接到这里，所以留在原处 |
| `REPRODUCE_zh.md`、`FILE_MAP.tsv` | 旧论文的复现说明和文件迁移表 | 同上 |
| `summarize_local_evidence.py` | 生成 `results/evidence/local_screening_snapshot.json` | 证据工具 |
| `check_three_vote_sampling.py` | `results/evidence/single_pass.md` 引用的检查脚本 | 证据工具 |

旧线的运行命令和本机依赖说明在 [../archive/plans/EXPERIMENTS_README.md](../archive/plans/EXPERIMENTS_README.md)。其中 `experiments/finite_state` 和 `experiments/ewt` 的命令仍然有效。

新题先复制 [STUDY_TEMPLATE.md](STUDY_TEMPLATE.md) 到 `experiments/<名字>/STUDY.md` 填写，用户批准后才能跑；输出写进新的 `results/local_runs/<名字>/`。题结束后移到 `archive/`。流程见 [../AGENTS.md](../AGENTS.md)。
