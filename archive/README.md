# 归档

这里放已经停止的题。内容按原样保存：2026-11-30 整理时只做了移动，没有改任何结果、日志或代码。为了让导航可用，修了 git 跟踪的 Markdown 里的相对链接；哈希封存的包和未跟踪的包一个字节都没改。各题的结论见 [RESEARCH_INDEX.md](../RESEARCH_INDEX.md)。

**只读。** 不要在这里写新结果。要复跑某个包，先移回原处，例如 `mv archive/first_passage experiments/first_passage`，因为包内脚本和账本写的仍是原路径 `experiments/<名字>/`。

## 内容

| 文件夹 | 原路径 | 题（RESEARCH_INDEX 编号） | 先读 | 在 git 里 |
|---|---|---|---|---|
| `audit_lab/` | `experiments/audit_lab/` | 1 冷启动 IMH | 代码（x1–x3） | 是 |
| `audit_ext/` | `experiments/audit_ext/` | 1 冷启动 IMH | 代码（x1e、x8–x11） | 是 |
| `paper/` | `paper/` | 1、2、3 | [research_notes/](paper/research_notes/)，[旧 PDF](paper/manuscripts/README.md) | 是 |
| `plans/EXPERIMENT_PLAN_zh.md` | `experiments/EXPERIMENT_PLAN_zh.md` | 1 | — | 是 |
| `plans/EXPERIMENTS_README.md` | `EXPERIMENTS_README.md` | 1、6 | 旧的实验入口和本机依赖说明 | 是 |
| `first_passage/` | `experiments/first_passage/` | 2 精确首达 | 代码 | 是 |
| `speculative_mh/` | `experiments/speculative_mh/` | 2 精确首达 | [笔记](paper/research_notes/speculative_first_passage_20261123.md) | 是 |
| `first_answer/` | `experiments/first_answer/` | 3 First-answer | [README](first_answer/README.md) | 是 |
| `first_answer_localized/` | `experiments/first_answer_localized/` | 3 First-answer | [README](first_answer_localized/README.md) | 是 |
| `prefix_sampling/` | `experiments/prefix_sampling/` | 4 前缀分叉 | [README](prefix_sampling/README.md) | 是 |
| `verified_evidence_actions/` | `experiments/verified_evidence_actions/` | 5 | [README](verified_evidence_actions/README.md) | **否** |
| `verified_evidence_actions_round2/` | `experiments/verified_evidence_actions_round2/` | 5 | 无 README，原始日志在 `results/` | **否** |
| `diffusion_audit/` | `experiments/diffusion_audit/` | 6 扩散 | [README](diffusion_audit/README.md) | 是 |
| `dot_analysis_pack/` | `dot研究/` | 8 外部分析包 | [README_先读这个](dot_analysis_pack/README_先读这个.md) | 是 |
| `resolution_law/` | `experiments/resolution_law/` | 10 Resolution law | [FINAL_REPORT](resolution_law/FINAL_REPORT.md) | **否** |
| `plans/WEEKEND_MASTER_PLAN.md` | `WEEKEND_MASTER_PLAN.md` | 10 | 周末计划原文 | **否** |
| `prospective_rank_reversal/` | `experiments/prospective_rank_reversal/` | 12 反超预报 | [KILL_REPORT](prospective_rank_reversal/KILL_REPORT.md) | **否** |
| `rank_reversal_decisions/` | `experiments/rank_reversal_decisions/` | 12 反超预报 | [FINAL_REPORT](rank_reversal_decisions/FINAL_REPORT.md) | **否** |
| `benchmark_witness_transfer/` | `experiments/benchmark_witness_transfer/` | 11 评测配比迁移 | [FINAL_REPORT](benchmark_witness_transfer/FINAL_REPORT.md) | **否** |
| `kb_cache_updates/` | `experiments/kb_cache_updates/` | 13 KB 缓存 | [METHOD_DECISION](kb_cache_updates/METHOD_DECISION.md) | **否** |

标“否”的包只存在于这台 Mac。要长期保存，需要提交进 git 或另行备份。

## 已知问题

- 3 处链接因移动而失效，都在没有改动的封存包里：`resolution_law/FINAL_REPORT.md`、`KILL_REPORT.md`、`RESEARCH_QUESTION_PROPOSAL.md` 里的 `../../WEEKEND_MASTER_PLAN.md`，现在指向 [plans/WEEKEND_MASTER_PLAN.md](plans/WEEKEND_MASTER_PLAN.md)。
- `first_answer_localized/README.md` 的哈希与 `RUN.sha256` 不一致。这在整理前就存在：文件与 git HEAD 中的版本逐字节相同，最后一次改动在提交 `595cbd4`。`first_answer/configs/FROZEN.sha256` 与 `../results/diffusion_audit/SHA256SUMS` 移动后复核全部一致。后者里 5 个代码文件的路径已改成 `archive/diffusion_audit/`。

## 2026-11-30 删除的东西

只删了能重新生成的东西，共约 3.0 GB：

- `verified_evidence_actions/.venv/`：虚拟环境，可按 `requirements.txt` 重建。
- `experiments/pro_screen/c1/.cache/{model,ranges}/`：未下载完的 Qwen3.5-0.8B 权重分片。`fetch_ranges.py` 保留。
- `results/model_cache/`：11-23 未下载完的模型权重（`*.part`）和空目录。
- `verified_evidence_actions_round2/checkpoints/` 里未写完的 `round2_core_20261126_0717.tar.xz.part`。
- `results/local_runs/` 之外的所有 `__pycache__/`。

`results/local_runs/` 里没有删任何东西，见 [results/README.md](../results/README.md)。
