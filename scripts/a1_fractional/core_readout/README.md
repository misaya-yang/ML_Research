# A1 理论与核心实验入口

范围：单源样本访问的整数和非整数升幂；不把旧两源子后验的失败、抽样交付率、目标分布误差和答题正确率混在一起。不在主工作树复制原始答卷。

[2026-12-04 统一入口：理论、实验、取舍与下一步](../budget_hull/README.md)。本页后半的旧运行记录保留作时间线。

## 理论与复核材料

- [Pro 完整稿](../../../Claude_worksapce/theory_pro/PAPER_THEORY.md)和[审计](../../../Claude_worksapce/theory_pro/RECONCILIATION.md)：完整 b181f44 的目录快照，包含 72 个文件，不是早期公开分支的片段。
- [本轮架构分离、交付前沿、20 倍证书与 Lean 回执](../../../Claude_worksapce/theory_extension_20261204/README.md)。
- [后续矩定理和指数尾分类](../../../Claude_worksapce/theory_extension_20261204/MOMENTS_AND_EXPONENTIAL_TAIL.md)：任意 `s≥1` 的最优矩阶是 `Z_(α−s)/Z_α`（常数固定 α、s）；同一个 Wald 程序达到。有限均值不推出无限正支持上的指数尾。
- [M4 碰撞证书](m4/COLLISION_CERTIFICATE.md)、[硬截尾基线](m4/loss/DIRECT_RAW_CAP.md)、[失败域与复跑](m4/loss/REPORT.md)。它们是回放或合成，逻辑抽数不是 GPU 墙钟。

## 核心实验

| 证据 | 确认结果 | 放在哪 / 怎么查 |
|---|---|---|
| A100-80GB CALM-L 四 token，α=2.75、2 秒 | Wald 71.88% 交付 vs CFTP+Mendo 11.46%；RMST 0.988 vs 1.851 秒；没测答对率 | [跨配置与口径](../../../Claude_worksapce/A_STAR_Long/A100_RESULTS_20261203.md) · [M4 已验 SHA](m4/a100_local_manifest.json) |
| A100-80GB 词级 48 语境、87,552 次 | 同均值延迟 Wald 比 factorial-640 低经验 TV .0326（95% CI [.0175,.0472]），p95 输；不声称零 TV | [冻结实机主表](../../../Claude_worksapce/A_STAR_Long/A100_RESULTS_20261203.md#4-frozen-word-frontier-holdout-a100-80gb) |
| Air 19 份完整答案池 | 422,400 行，复算摘要和清单在 Git；原始答卷留 Air/实验分支。7B、1.5B 的优势区比例区分深度、题组和两半稳定，不把定向 137 题与独立总体混池 | [报告、脚本、SHA 清单](../air_readout/AIR_EXPERIMENT_REPORT.md) |
| G4 CPU，同 512 抽，100 题×2 模型 | 多次 Wald 投票加兜底 vs IID 多数票：1.5B 16.79% vs 16.95%，7B 36.05% vs 36.13%；两组按题配对 95% 区间跨 0 | 详细脚本、按题回执与种子在 Air `results/local_runs/g4-multiwald512-20261203-PfgDQr`。脚本与回执见下方位置说明。 |
| M4 CPU 冻结状态 | exp1 1285/1550 暂停；exp2 480/480；exp3 871/1367 已登记（490 数值、378 预算跳过、3 解析检查；另 496 因键冲突未建）；exp7 291/291。不启动重计算或 MLX | 选入可重用结果与快照，其余完整历史保留在 `dots/m4-night-20261203@4040a87`。 |

## G4 运行与接力

- 10:40 北京时间在 Air 已验：Qwen1.5B 定向 MATH500 137×1024 全量，Granite 难题 b1–b7 至少 320/700 分片已回传并核验；[当次 Git 断点](https://github.com/misaya-yang/ML_Research/commit/4fdaada63dc12e1d8eb5276389bdce422abf0f19)。
- 之后持久数据断点为 [5933188](https://github.com/misaya-yang/ML_Research/commit/5933188306832d2f8caae705b5167d441938d48e)（北京时间 11:11），11:24:06 心跳显示 95% GPU、正在跑 Granite8B hard b1–b7、无错误。**这是最后确认时刻，不等于现在仍在线，也不等于已回收。** 下一段队列为 Granite T=0.7 b0。
- Air 原始状态和队列在 `results/local_runs/colab-night-pipeline-20261203-S8eJu4/{state,publish}`。原始分片留原位，不从 Git LFS 指针反推数据存在。公开实验分支的正常回传工作树与双机整合工作树不相互覆盖。

## 操作与边界

统一代码和文档通过 Git fast-forward 同步。已完成实验保留固定 SHA；不可从未封口的分片推出准确率。不同的两台 Mac 本地 `results/local_runs/` 不强行同步或清理。此页不授权起卡、停卡或更改正在运行的队列。

## 有限预算凸包 · 2026-12-04

[最新版实验与回执索引](../budget_hull/EXPERIMENT_INDEX_20261204.md)。最初的 48 语境回放保留为 [旧诊断](../../../archive/superseded/budget_hull/REPORT_48ctx_hull.md)，不是新盲测。
