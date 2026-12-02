# Agent 候选选择 · 证据快照（2026-12-02）

[阶段报告](../../experiments/shared_assumption/REPORT.md) · [条件定理](../../experiments/shared_assumption/THEOREM.md) · [复现入口](../../experiments/shared_assumption/REPRODUCE.md)。

- 四个前瞻题、20 个历史候选；自由查证、主动查证、强模型直接判读与机械基线均选对 **2/4**，达到这批候选池上限，没有测出主动查证强于同材料基线。[逐题盲选](paired_scores.json) · [原作者评分连接](official-score-receipt.json)
- [矩条件独立核验](moment_lp.json)和[任务分层紧界](strata/AGENT_STRATA.md)支持条件性结论，不是四题上的总体提升证据。
- Git 保存公开任务的紧凑回执与可复算代码；完整补丁、模型会话和日志不入库。

```sh
(cd results/shared_assumption && shasum -a 256 -c SHA256SUMS)
python3 -B experiments/shared_assumption/panel/compare.py results/shared_assumption/panel_bank.json
```
