# A1 Colab 阶段汇报

**固定 24 题中，Qwen × Mistral 的乘积准确率低于最强单源。前缀法的 $p^8$ 中位调用成本比修正为 11.29×，GPU 计时继续。**

A100 40 GB 的 BF16 采样已下载并校验 **24/24 题、1,536/1,536 条**。共 815,725 个生成 token，全部自然结束。Mistral 单抽正确率为 198/1,536（12.89%），40 条未提取到 boxed，8 条 boxed 为空。 [实验记录](../../results/local_runs/a1-colab-premium-20261202/RUN_LOG.md)（仅本机） · [原定实验设计](../../results/local_runs/parallel-research-20261202/A1_EXPERIMENTS.md)（仅本机）

| 实验 | 开发试点结果 |
| --- | --- |
| 1. 跨模型答案正确率 | Qwen-7B 配对时，乘积 43.68%，最强固定单源 86.77%，差 −43.09 个百分点，题级 95% 区间 [−61.63, −24.90]。四次调用内，乘积配对 13.81%，Qwen 四票 75.76%，两源各两票 64.00%。Qwen-1.5B 配对的差为 −28.25 个百分点。两对各有 13/24 题在交集内含正确标签，因此交集内选择的正确率上限均为 54.17%。 |
| 2. 精确采样成本 | Mistral 的 $p^8$ 条件经验分布上，认证完整 CFTP 均值后，中位调用比为 11.29×，题级重抽区间 [8.19, 14.85]。24/24 题达到 3% 数值相对半宽，最低逐题区间下端 1.624×。保留原有前缀积分误差。 |
| 3. 加速上限 | 比较前先算出的逐题上限都允许 1.5×，最低上限 2.42×。24 个实测成本比均在各自上限内。 |
| 4. 真实 GPU 耗时 | 短验证的三个方法各调用 12 次、生成 9,592 token，均在预算处截尾。公用请求的输出哈希全部吻合。三题 × 三重复 × 三方法的完整试点正在执行。 |

前三项原始读数见[Qwen-7B 对照](../../results/a1_colab/pilot-accuracy-qwen7b/summary.json)、[Qwen-1.5B 对照](../../results/a1_colab/pilot-accuracy-qwen15b/summary.json)、[CFTP 数值证书](../../results/a1_colab/analysis/occupancy_exact/integer_certified_panel.json)和[逐题上限](../../results/a1_colab/pilot-ceilings.json)。

**后续决策。** 安排聊天已写好[首轮后的实验安排](../../results/local_runs/icml-goal-20261202/NEXT_A100.md)（仅本机）。原执行继续收齐 GPU 计时。成本是否进入一次性留出确认，由用户根据需求、功效和 GPU 预算决定。
