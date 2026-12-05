# Agent 规则

**入口：** 先读 [README](README.md)，再读 [RESEARCH_INDEX](RESEARCH_INDEX.md)，然后是 [理论](mainline/THEORY.md) 和 [实验](mainline/EXPERIMENTS.md)。

## 硬规则

1. **数字可追溯。** 每个数字都要附上结果文件路径，可以是 Git 内回执，也可以是本机 `results/local_runs/…` 加 SHA-256。不编造、不改动数字。
2. **引用真实。** 引用前先核对原文，不编造文献、定理编号或页码。
3. **如实判定。** 判定只用 PASS / KILL / FRAGILE / INCONCLUSIVE / UNFINISHED。标准和留出集在看结果前冻结。负结果照实记录，被证伪的想法不换个名字重跑。理论结论要标明状态：已证、Lean、草稿、数值或开放。
4. **不碰冻结证据。** 不覆盖已有回执和别人的运行。新运行写进新的 `results/local_runs/<名字>/`，这个目录只在本机，不入 Git。
5. **不动别人的进程。** 不终止、不暂停别人启动的进程或会话。

## 算力与数据

- 用户的 M4 Max 和 MacBook Air 是日常工作机，不在上面跑重的 GPU 批量推理。重活放到 G4、A100、Colab 或 Kaggle，配额按平台实际上限用。
- 原始答案池、模型缓存、ZIP 和直方图不入 Git。Git 里只放精简回执和 SHA-256。
- 不调用付费 API，不公开发布。

## 仓库

- 主线文档在 `mainline/` 和 `experiments/a1_fractional/`。过时的计划、审稿、runbook 和停掉的方向用 `git mv` 移进 `archive/`，不直接删除。
- 并行工作用单独的分支或 worktree，合入前先跟上最新的 main。不 force-push，不改写已推送的历史。
