# 实验交接快照｜2026-12-04 UTC

**已回传并校验：** Qwen 32 dev / 256 holdout，共 288 个静态谱；[来源哈希](../../../experiments/a1_fractional/budget_hull/evidence/weekend/state.json)、[逐指数成本与区间](../../../experiments/a1_fractional/budget_hull/evidence/cbr/independent256_summary.json)。CALM 词级 smoke 有归档；截至此快照，严格同批处理 patch 不能算已完成。旧队列与早期 PID 不是当前在线证明。

[周末重跑入口](../../../experiments/a1_fractional/budget_hull/colab_pipeline/WEEKEND.md)。下面仅保留历史事件，更新以匹配输入哈希的阶段产物为准。

- 11:48 UTC：A100 新静态真 CUDA 第一批 4 个已记录 SHA，远端状态随后确认新 32 dev / 256 holdout 共 288 个 NPZ。全量回传 M4 尚待最后校验。原双温 CUDA 仍运行，首批时状态 1,012 个 shard。
- 11:49 UTC：Granite 997/997 已退出；CALM 词级 smoke 成功，已有校验回执。原队列词级 dev 启动过快撞上 CUDA 进程退出窗口，按计划自动转严格 patch。仓库新入口已把严格 patch 隔离到子进程，并在自己的阶段间等待 CUDA 真正释放。此修复不重启运行中的远端队列。
