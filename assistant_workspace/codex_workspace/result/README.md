# Codex 的实验结果

[结论和边界](EVIDENCE.md)：哪些是已知真值，哪些是有限池回放，分别回答什么。

| 独立实验 | 已封存的结果 |
|---|---|
| 接近二阶 · 未知支撑的付费抽数 | [468 分片 G4 CPU 汇总](near-two-opaque-cost.json) |
| 已知真值 · 6 个强近似及其固定混合 | [Air 原始汇总](confirm_joint_tail.json) · [Air 混合界](confirm_mixture_floor.json) · [G4 独立种子 60 格](known-tail-g4.json) · [G4 混合界](known-tail-g4-mixture.json) |
| 共享 Poisson 原型 · 复用 CALM 开发池 | [256 次分组试验](poisson-dev-summary.json) · [STOP_DO_NOT_SCALE 回执](poisson-dev-seal.json) |

真机未完成的作业不记为结果。新旧 G4 的官方逐前缀原件继续存在 [队列](../plan/queue.json) 的 `new_g4.progress` / `old_g4.progress`（相对于仓库根目录）；不移动在写文件，也不跨助手机械复制。运行 [巡检](../script/watch.py) 可重新验证官方逐文件哈希。今后的临时大原件可放 [raw/](raw/)，它不跟 Git；本目录只保存核心汇总和回执。
