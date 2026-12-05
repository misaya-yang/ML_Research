# CALM 原生续写：各自调优后的精确基线

**调度：现有 G4 strict patch 与已排的原生 rollover 优先。** 使用现有 runner 和锁，确认释放后接本项；不要并发抢占或更换 GPU，不修改 M4，结果按 Air 现有归档流程回传。若原生 8 块还未有成功真机 smoke，先完成那个 smoke。无需重跑 Qwen 或数学题。

**两个问题分开：**
- 开发集同一套语境，Wald 和 CFTP+Mendo 各跑预取 128/1024（同 128 微批），给出两种算法 × 两种配置的矩阵，拆分算法与预取效应。开发结果不能当独立确认。
- 在开发集给两种算法各自选配置：交付率最高优先，再看受限时间均值、实际抽数。固定后，每个独立留出语境跑等重复的两种最优配置，不拿 holdout 调参。未比较更大搜索空间，不称全局最优。

使用同一已冻结的原生 CALM fresh panel，默认 8 块（32 tokens）、共 32,768 物理抽、3 秒整段截止；固定每步额度以隔离 batch，结转效果由上一项实验独立回答。本轮纯精确臂不上经验回退，超时和抽数截尾都算未交付，分开记录原因，并统计整段交付率、受限时间均值/p95、物理样本和按语境配对区间。运行在空闲的同一 GPU，不与另一工作负载混算论文墙钟。p95 到截止即明确说截止内无法识别更大的真实 p95；不要只按成功样本算。两边无截止都精确，不代表按时完成的条件分布仍精确。不加新近似臂或 EOS 条件。

```sh
B=experiments/a1_fractional/budget_hull
python -Bu "$B/calm_tuned_exact.py" --mode native --panel "$CALM_PANEL" --out "$TUNED_EXACT" --split dev
python -Bu "$B/calm_tuned_exact.py" --mode native --panel "$CALM_PANEL" --out "$TUNED_EXACT" --split holdout
```

先回写双方冻结配置和 first CUDA cell，再回写完整 holdout 摘要与 SHA。如果冻结留出交付优势没站住，就不写“真实端到端更快”；若有交付优势但墙钟证据不支持，只写该截止下的交付差，不把省抽数当墙钟。对强近似方法的保真取舍由 rollover 对照单独报告，不从本试验外推。
