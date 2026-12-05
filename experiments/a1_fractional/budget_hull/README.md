# A1｜当前主线、证据与下一步

[周末：从干净仓库开跑、分清哪些结果已经回传](colab_pipeline/WEEKEND.md)

**裁决：** 主文押「全整数阶逐实例复杂度 + 固定非整数阶的最优抽数矩」。有限预算的临界前沿和可认证近似是新增贡献。CALM 已在同抽数下赢旧精确法；还没拿到新语境下同时满足短时限与保真度的真机结果。不能写成整篇已超过 ICLR #31517，也不再主张数学答题更准。

## 已完成，可核对

- [理论索引](THEORY_INDEX_20261204.md) · [长尾新定理](INTEGRATED_THEORY_20261204.md) · [最强先行工作](INTEGRATED_PRIOR_ART_20261204.md)。固定非整数 α>2 的长尾见证给出全域精确超线性和全域误差受控近似线性；后者不需要知道 m。整数相对 CFTP、平衡递归和分组 ERS 区分，不从均匀族外推全胜。
- [实验索引](EXPERIMENT_INDEX_20261204.md) · [G4 CPU 原报告](FOLLOWUP_REPORT.md) · [原始对照复核](INTEGRATED_EMPIRICAL_20261204.md) · [Git 内精简机器回执](evidence/20261204_summary.json)。同 32,768 次逻辑抽样，CALM-L α2.75 Wald 94/192 对 CFTP+Mendo 16/192；墙钟的预取差仍需同设置实测。旧 48 语境 CPU 同前缀回退的跨半 top16+尾 TV 改善 .00892；不是新的盲测或真实完整 TV。
- [旧支线保留的结果](evidence/20261204_summary.json)：Exp2 480 格历史原件不改；新射线回执与[事件驱动校验](../../../Claude_worksapce/a1_theory_exps/EXP2_EVENTS.md)用于复核理论斜率。整数联合精确的 2/4/8 输出在冻结 30 个经验分布上的结果单列；[复跑代码](batch/integer_joint_replay.py)，原输入需要本机固定 SHA 的旧答案池，不用于答题质量主张。

## 接下来只做三件

1. **先封住主证明。** 固定计费和访问模型，交叉审查全 (k) 结果、固定 (alpha) 最优矩，以及长尾近似证书；明示三块 Lean 核的覆盖范围。不要再推广已被反例否定的全谱凸包。
2. **G4 把 CALM 真机做完。** 新语境、开发集锁定短截止、预取一致，对最强可部署近似，交付/TV/p95 同表。没有独立精度门就不把小幅改善写成胜出。[现役协议](INTEGRATED_PLAN_20261204.md) · [执行代码](calm_confirmation.py)。
3. **A100 用隐藏 logits 解除参考噪声。** 非数学 Qwen 下一词元，只向候选提供样本；全 logits 只用于构造评估目标。不要把这个统计控制实验当 CALM 部署胜利或共享 GPU 墙钟比较。[采集](qwen_hidden_logit_collect.py) · [评分](qwen_hidden_logit_score.py)。完成情况只认实际 CUDA 产物与可复核结果。

## 历史、归档和边界

- [旧 CPU 简报](../../../archive/superseded/budget_hull/STUDY.md)、[旧扩展计划](../../../archive/superseded/budget_hull/FOLLOWUP_STUDY.md)、[最初 48 语境结果](../../../archive/superseded/budget_hull/REPORT_48ctx_hull.md)是历史和复跑入口，不重新触发旧队列。现在只认上面的现役协议。
- 原始 ZIP、答卷池、模型缓存、进程记录和运行时数据留各自的本机/卡上，不入 Git。文档里的 results/local_runs 链接指向本机证据；仓库中可独立查看的是上面的精简回执和源码。
- 早期 Gemini 交接快照已移到 M4 同级归档，不再与本页争当前入口；M4 夜分支的原件仍在 Git 历史，不把重复的旧目录和状态快照重新合并到 main。
