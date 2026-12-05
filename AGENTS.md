# 仓库协作

从 [README](README.md) 进入主线；[理论](theory/THEORY.md)、[实验](results/EXPERIMENTS.md) 和 [当前研究结论](scripts/a1_fractional/budget_hull/CORE_20261205.md) 各有证据入口。

## 目录与写入位置

| 路径 | 用途 | 谁写 |
|---|---|---|
| `theory/` | 共享理论推导与分析（[THEORY.md](theory/THEORY.md) 是带证明状态的索引） | 只放经独立核验的内容 |
| `scripts/` | 共享实验代码、复跑入口和精简回执 | 同上 |
| `plans/` | 共享实验与理论排期 | 同上 |
| `results/` | 共享实验汇总、结论和报告（不放原始数据） | 同上 |
| `paper/` | 论文稿、手稿和 LaTeX；只引用顶层 `theory/`、`scripts/`、`results/` 的内容 | 用户指定的执笔者 |
| `archive/` | 会改变决策的历史证据、已停方向；Duet 历史在 [archive/duet/](archive/duet/) | 归档时写入，之后只读 |
| `assistant_workspace/<ai>_workspace/` | 各 AI 自己的工作区（如 `grok_workspace/`、`codex_workspace/`、`Gemini_workspace/`），目标模板：`scripts/`、`theory/`、`plans/`、`results/`、`README.md` 索引。目前只有 `grok_workspace/` 已按此模板；`codex_workspace/`、`Gemini_workspace/` 暂沿用旧目录名，由各自所有者迁移 | 只写自己的工作区，不改别人的 |

根目录的 `night_*.py`、`night_plan.json`、`requirements_colab.txt`、`RUNBOOK_COLAB.md`、`verify_core.py` 用文件所在目录定位仓库根，必须留在根目录。`Claude_worksapce/` 暂留原位（大量代码和已部署远端按此路径导入），迁移须先与在跑流水线协调。

## 提升规则

- 各 AI 先在自己的工作区写代码、推导、计划和结果。
- 只有经过独立复核并判为 PASS 的材料，才能提升到顶层 `theory/`、`scripts/`、`plans/`、`results/`；提升时注明来源工作区、复核人和提交号。FRAGILE、INCONCLUSIVE、UNFINISHED 留在工作区。
- `paper/` 只从顶层取材，不直接引用工作区。
- 存量说明：顶层 `theory/THEORY.md`、`plans/NEXT.md`、`plans/FOLLOWUP_LOCAL_GLOBAL.md`、`results/EXPERIMENTS.md`、`results/FINDINGS.md` 是整理前就存在的主线文档，仍有约 43 处链接指向 `grok_workspace/` 的证据（含未完成的快照）；它们待重新复核后再按本规则提升或改引用。

## 结果与原始数据

- `results/`（顶层和各工作区）只放汇总、结论和实验报告。每份结果注明生成脚本、提交号和一行“原始数据”位置。
- 原始数据（逐次日志、jsonl、npz、压缩包、运行目录、超过约 1 MB 的输出）不入 Git，上传 Google Drive；上传前暂存在本机 `~/a1_runs/raw_for_drive_<日期>/` 或原运行目录。`results/**/raw/` 和 `results/`、`assistant_workspace/*/results/` 下的 jsonl、npy、tgz、tar、parquet、pkl、h5 已被忽略（只限这些目录；别处的小型测试数据照常入库）。

## 工作规则

- 围绕论文主张推进。实验与同口径强基线比较，报告结果、适用范围和复跑入口；证明、数值证书与实测分别标注。不为填算力或重复确认安排实验。
- 不覆盖已有回执，不打断正在运行的作业。原始池、模型和运行目录不入 Git；提交复现代码、精简结果和原件校验值。
- 上共享 GPU 前先查卡上是否有其他 AI 的 CUDA 进程；有就让行，不挤掉别人的作业。
- 并行改动用独立分支；只合经过核对的内容，不改写已推送的历史。
