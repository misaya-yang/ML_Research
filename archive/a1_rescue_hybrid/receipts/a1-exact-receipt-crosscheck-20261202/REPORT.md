# A1 单源理论与冻结 24 题的交叉复核

**把平衡递归一致加入逐题对照后，24 个冻结 Mistral 经验分布的中位调用成本比仍可确定性证明至少为 1.868516343461×。** 至少 13/24 题严格超过 1.5×。使用已有前缀积分的点估则为 9.46842×、20/24。这些比率按一个无截止精确输出所需的期望调用计，分子取对照、分母取现行 A1 progressive 前缀。[24 行有理数与输入散列](results.json)

**确定性证书从何而来。** 同题 64 抽中保留非空答案，共 1,488 个有效标签。以 \(Z_j=\sum_xp_x^j\) 表示该题经验幂矩。取已认证的 CFTP 有效调用下端、早停拒绝的 \((1+\sum_{j=1}^7 Z_j)/Z_8\)、平衡递归的 \(8Z_2Z_4/Z_8\) 三者最小，除以原有的确定性前缀调用上界。前缀上界在归档前先向上舍到十进制格点，再转 binary64，读取后向正无穷取一个相邻浮点恢复保守方向。分子、分母使用同题同一有效答案分布，换到有放回的原始抽样费用时同乘 \(64/n_{\rm valid}\)。24 个下界排序后的中间两项为 1.547448677466… 和 2.189584009455…。题面抽样误差与线上交付率另有分母。[确定性前缀上界及原算法](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/cost_gate.py>) · [整数 CFTP 证书](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/occupancy_exact/integer_certified_panel.json>) · [冻结频数](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/a1-colab-premium-20261202/pilot-accuracy-qwen7b/law_counts.json>)

**有限阶分离。** 在均匀 \(N_k=\lceil e^{9k/25}\rceil\)、\(k\ge16\) 且算法须对未知可数源普遍精确的合同下，整批留出均费至多 \(857kN_k\)。原文 CFTP、早停拒绝、每棵固定二叉递归一致树以及 F.4 用过去选择下个全新采样器的混合，均费至少 \(kN_k2^k/48\)。最小认证比为 \(4096/2571=1.5931544\ldots\)。CFTP 的下界分别来自首次碰撞均费 \(kN_k/16\) 和指定标签对单块合流率至多 \(3\,2^{-k}\)。均匀门控已达相同渐近阶，强头部分布上平衡递归可以胜出。反向边界 \(k=2,N=3\) 时早停与递归均费为 6，CFTP 为 \(50/7\)，整批留出仅前三批已至少花 \(190/27\)。这里比较的是整批留出，24 题面板用可提前返回的前缀。[原命题与完整证明入口](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/exact-powering-audit-20261202/REPORT.md>)

**两标签快路的退线理由。** 设快路无条件返回 \(x\) 的质量为 \(A_x\)，目标为 \(\pi_x\)，回退概率为 \(a=1-\sum_x A_x\)。两枚补偿硬币共同通过的概率为 \(A_x/\pi_x\)，据此拒绝一个新的精确提议，平均接受率为 \(\sum_x\pi_x(1-A_x/\pi_x)=a\)。至少三个标签有正概率时 \(a>0\)，故每次完整交付期望调用 \(a/a=1\) 个原完整采样器，另付快路和两币。支撑至多为二时回退概率为零。最小三标签反例 \(k=2,U_3\) 有 \(A_x=11/63\)，两币通过率分别为 \(55/63,3/5\)，回退概率 \(10/21\)，每次触发回退平均重试 \(21/10\) 次。此恒等式针对所审的补偿方案。[有理数复算](receipt.py) · [两币构造](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/exact-powering-audit-20261202/REPORT.md>)

**均匀门控也作了同批对照。** \(U_3,k=2,n=4\) 上，整批留出成功率 5/9，给门控免费调到最佳阈值仍为 4/9；跨算法比较时，早停与递归比这两种整批方法都省。24 题中，加入均匀门控稿的字面日程也不改变已认证的面板下界。已调小常数、换过日程的门控性能另需评价。[同批支配定理、紧反向例与覆盖范围](GATE.md)

## 执行方可接续的安排

| 研究问题 | 输入、入口与规模 | 判据和批准条件 |
|---|---|---|
| 去掉重启能否改善 32 调用内的正确交付？ | 冻结 24 题去掉三道计时题，用其余 21 题，每题两条各 32 抽的现有带，五法共享。`recursive_control.py evaluate`，新增 GPU 费用为零。[五法入口](../a1-recursive-control-20261202/REPORT.md) | 分开报总交付与正确交付。相对最强固定对照的交付差 95% 下端大于零、正确交付点估不降、至少两题有正贡献。须用户批准进入开发阶段。 |
| 若 CPU 门槛通过，短预算收益能否迁移到实时生成？ | 预选新 24 道 Mistral development 题，每题串行 32 次，至多 768 调用，实测均速外推约 2.81 A100 解码小时，另计加载等。`serial.py pack/run` 后 `serial_five.py` 共带重放。[采集器与合成验收](../a1-serial-ready-20261202/README.md) | 先用 21 题配对方差和不一致数核定所需样本量，再由用户批题数、墙钟和经费。共用带支持同请求的交付比较；实测算法间成功输出墙钟比还需要足够的共同成功。 |
| 无截止的经验成本能否跨未见题保持？ | 独立 Mistral reserve 250×64（16,000 次），`ready.py reserve` 分片 0–62。按旧批生成速度约 9.78 A100 解码小时，全部到 4,096 token 且同吞吐时约 75.44 小时。[原入口](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/ready.py>) | 单独批准阶段 D 及预算。开集前锁模型、三基线逐题取小、\(k=8\)、逐题 3% 数值精度、1.5×、功效及一次性计分。单侧 5% 至少 139/250 过线。 |

原 A100 首轮已有 27 条完整回执，32 调用内早停拒绝 0/9、CFTP 1/9、逐倍前缀 0/9。这一试点没有一组中两法共同完成，实际成功输出墙钟比仍缺直接比较。[首轮汇报](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/REPORT.md>) · [原始记录](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/a1-colab-premium-20261202/RUN_LOG.md>)

在本目录运行 `python3 -B receipt.py /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027` 可重算全部数字回执。计算仅读已公开于本项目的旧面板与证书。
