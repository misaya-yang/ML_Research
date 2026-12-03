# 快速版回执（2026-12-03，云端 CPU）

`python run_all_cpu.py --quick` 的输出，只用来确认代码能跑、方向对。**这些数字不能进论文**：网格小、重复次数少。
文中引用的快速版数字（exp1 斜率、exp2 η、exp4 被拒格数）都出自这里的 `SUMMARY.md`，原始记录是 `cells.jsonl.gz`，校验和见 `SHA256SUMS`。
exp5 只用假答案池测过代码，结果没有意义，不放在这里。

exp7（常数差搜索）是后加的，用 `python exp7_constant_gap.py --quick --workers 4` 单独跑出，同样只作代码检查。
