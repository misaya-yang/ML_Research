# Agent 正确率：材料与复现入口

目前未在未见任务上证明同预算胜过强基线。这里的已见题、理论模型和未启动协议分开阅读，不合成总分。

| 材料 | 入口 |
|---|---|
| 100 篇论文原始登记表，6 个分包 | [范围](literature/SCOPE.md) · [登记表](literature/packets/) |
| 真正可挽回的候选错误、代码回放和强对照 | [配对天花板](paired_ceiling/README.md) |
| 多个补丁都可接受时的查询模型和实例 | [可接受集合](acceptable_sets/README.md) |
| 四题离线复现及实验清单 | [复现和封存口径](selector_replay/README.md) |
| 原仓的共享盲点研究 | [原实验](../shared_assumption/REPORT.md) |

原始报告、回执与冻结证据保留；配对回放的路径已改为仓内相对路径。旧文档出现 `~/paper_project/ICML_2027-agent-...` 时，按上表改用本仓目录。带绝对路径及冻结 SHA 的历史回执不是可直接跨机器运行的配置。40 题同预算对照未启动。

从仓库根目录运行配对复算：`python3 -B experiments/agent_correctness/paired_ceiling/verify_paired_ceiling.py`。需要原生本机运行数据的脚本仍明确依赖 `results/local_runs/`。
