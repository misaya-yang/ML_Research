# KILL_REPORT · 独立榜单逐对预报

## What was tested

在 LiveBench 上先冻结具体模型对、反超方向及任务配比，再整批揭开留出题。预报对象是同一配比使同一个模型从严格落后变为严格领先。

## Evidence

主方法报 17 对，命中 4 对，误报 13 对。实际 68 对反超，漏报 64 对。最好简单对照以相同预算命中 5 对。[完整结果](../../results/local_runs/prospective_rank_reversal_20261129/evaluation/results.json) · [独立审计](../../results/local_runs/prospective_rank_reversal_20261129/audit/G1.json)。

## Why killed

精确率 23.5%、召回率 5.9%，分别低于预注册的 50.0% 与 20.0%。方法对最强对照的增益和题目重采样稳定性也未达标。

## What survives

上轮关于平均分差跨题迁移的结果可独立成文。此次档案给出逐对主张所需的额外条件与实测误报，保存了每个方向的冻结配比、真实胜负和漏报清单。[首轮研究](../benchmark_witness_transfer/FINAL_REPORT.md) · [逐对明细](../../results/local_runs/prospective_rank_reversal_20261129/evaluation/pair_outcomes.csv)。

## Next step

将这一负结果作为同一篇论文中“能否提前点名反超”的实证结论，正文段落已完成。若以后要考查新的预测规则，需另取独立的封存题池，本次留出题已完成其验证用途。[正文段落](PAPER_SECTION.md)。
