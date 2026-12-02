# A1 · A100 开发快照（2026-12-02）

本目录只记录冻结的开发面板与核对证据，不是留出确认，也不宣称 GPU 加速。

- [阶段报告](../../experiments/a1_colab/REPORT.md) · [实验入口和冻结面板](../../experiments/a1_colab/README.md)
- Mistral-7B 的 24 题 × 64 抽全部收齐；815,725 个生成 token。[评分汇总](pilot.raw.summary.json) · [原始分片哈希](pilot-collection.json)
- 跨家族乘积在两套配对上均输给各自最强固定单源。[Qwen-7B](pilot-accuracy-qwen7b/summary.json) · [Qwen-1.5B](pilot-accuracy-qwen15b/summary.json) · [评分敏感性与失败边界](analysis/CROSS_FAMILY.md)
- 对相同经验 `p^8` 目标，前缀法对完整 CFTP 的中位调用成本比 **11.29×**。[占用数证书](analysis/occupancy_exact/REPORT.md) · [逐题回执](analysis/occupancy_exact/integer_certified_panel.json) · [成本门核验](analysis/COST_GATE.md)。这是经验分布上的期望调用成本比，不能当墙钟加速。
- [截止引入偏差的边界](analysis/DEADLINES.md) · [可中断精确方法](analysis/INTERRUPTIBLE.md) · [双源独立配额与反例](analysis/MARKED_BUDGET.md) · [固定预算实际交付](analysis/BUDGET_DELIVERY.md)。精确交付与尽可能答对不是同一个任务。
- 真实 A100 计时仍在收集，本版不报未收齐的结果。原始输出、在线计时、运行环境与日志留在 M4 Max 的 `results/local_runs/a1-colab-premium-20261202/`，未上传。

在仓库根目录复核文件和两个小规模精确回执，不运行模型：

```sh
(cd results/a1_colab && shasum -a 256 -c SHA256SUMS)
work=$(mktemp -d)
python3 -B results/a1_colab/analysis/deadline.py "$work/deadline.json"
python3 -B results/a1_colab/analysis/marked_budget.py "$work/marked.json"
cmp "$work/deadline.json" results/a1_colab/analysis/deadline.json
cmp "$work/marked.json" results/a1_colab/analysis/marked_budget.json
```

分析笔记中的「仅本机」链接用于定位原件，不是远程依赖。仓库已包含可独立执行的四调用/截止枚举相关算子与紧凑回执；重跑全部经验面板仍需要本机评分池。
