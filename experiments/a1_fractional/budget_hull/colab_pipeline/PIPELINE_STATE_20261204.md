# 当前交接（不替代真机回执）

- G4 当前队列已装入原生 CALM 严格 patch 优先逻辑，等 Granite；不得以本文入口重复起进程。本机输入在 results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_confirmation_patch_ready；原运行的已冻结输入及回传在 a1-calm-pro-g4-20261204-JdHrfl，对照 dispatch 回执。面板与历史 SHA 由 launcher 锁定。
- A100 新面板本机输入 results/local_runs/a1-selective-temperature-20261204/static_panel.jsonl，32/256；是否运行以真实落盘 npz 为准。旧双温任务保留。
- CPU 32 语境探索已完，见 ../EXACT_PAPER_SPINE_20261204.md。不是新独立确认。
- 11:48 UTC：A100 新静态真 CUDA 第一批 4 个已记录 SHA，远端状态随后确认新 32 dev / 256 holdout 共 288 个 NPZ。全量回传 M4 尚待最后校验。原双温 CUDA 仍运行，首批时状态 1,012 个 shard。
- 11:49 UTC：Granite 997/997 已退出；CALM 词级 smoke 成功，已有校验回执。原队列词级 dev 启动过快撞上 CUDA 进程退出窗口，按计划自动转严格 patch。仓库新入口已把严格 patch 隔离到子进程，并在自己的阶段间等待 CUDA 真正释放。此修复不重启运行中的远端队列。
