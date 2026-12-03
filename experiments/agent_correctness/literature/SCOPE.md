# 强 Agent 正确率研究 · 100 篇原文

本轮只读论文、作者代码与已发布结果，目标是找到有真实失败依据、可在相同工具和推理预算下提高最终正确率的操作。近期发现优先覆盖 2025-12-02 至 2026-12-02，同时保留更早的直接先例。较新网页日期不能替代论文发表日期。六份名额按主要贡献归属，预印本、正式版和改题版本合并为一篇。

| 包 | 名额 | 范围与重叠归属 |
|---|---:|---|
| 01 | 17 | SWE/仓库级代码基准、评测数据缺陷及真实失败解剖。候选验证、生成算法另归 02/03。 |
| 02 | 17 | 固定候选的排序、自写测试、验证、证据与选择。CodeMonkeys、TiCoder、TestGRAD、公开程序修复的过拟合及独立测试基线在此。 |
| 03 | 17 | 候选生成、搜索、探索、覆盖、从失败恢复。Agentless、Reflexion、LATS、代码生成和修复搜索在此。 |
| 04 | 17 | 推理预算、投票、多代理协作与评测方法。计算扩展、评分及等预算对照在此；环境/工具基准归 06。 |
| 05 | 16 | skills、memory、上下文和 harness。SWE-agent、Voyager、上下文文件及检索/记忆消融在此。 |
| 06 | 16 | 工具与环境交互、规划和长流程。ReAct、Toolformer、WebArena、OSWorld、τ-bench、GAIA、Terminal-Bench 在此。 |

先向 `packets/NN_registry.csv` 写候选台账，字段 `title,date,paper_id,primary_url`。从正式出版页、arXiv、OpenReview、作者论文核验题名及日期才登记。各包随后把原文阅读结果写 `packets/NN.csv`，UTF-8 CSV，字段原样如下。先完成的行可先写，写文件时用临时文件再替换，避免读到半行。

```
title,date,date_basis,paper_id,primary_url,evidence_url,locator,observed,authors_limit,our_repair,falsifier,strongest_baseline,equal_budget,code_url
```

`date` 用首次 arXiv 提交日或注明口径的正式发布日期，只有年月则保留原精度。`paper_id` 填 arXiv 无版本号 ID、DOI、OpenReview ID 或正式出版的稳定标识。`evidence_url` 为实际核读的原文链接，`locator` 给出节、表、图或定理。`observed` 用中文写原文实测/所证对象、关键对照及条件，不能从摘要外推。作者未明确某项限制时，在 `authors_limit` 标明，不能把推断署给作者。`our_repair`、`falsifier`、`strongest_baseline`、`equal_budget` 是本组提出的、可执行并可被否决的意见。`code_url` 仅填实际核实的作者项目或代码，可留空。每包另存 `packets/NN_mechanisms.md`，至少两条跨论文候选，要给来源、最近已实现竞争者、何种证据会取消该项主张。全文读取应该能定位上述证据；仅元数据或摘要核实只计台账。主表、轮次检查点由主研究者合并。所有目录均位于主仓外。
