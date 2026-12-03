# 给 A100 执行方：先判定 32 次调用内能否交付

**下一批用现有 21 道开发题做 CPU 配对检验，GPU 预算为零。** 单个不重启前缀可能改善短预算交付；目前观察到的三次修回全部来自同一道题。重复原来的三题计时，或打开 250 题 reserve，都不能回答这个改法是否能迁移。

## 首轮负结果已核实

正式回执 `SHA-256 3555dc84a8774cf5cc7f989bf22764abc6073493ccf102b5cb1be545d291c57d` 含 3 题×3 重复×3 法的全部 27 条；25 份中途记录逐字段与终版相同，另外两条亦在终版。32 次原始调用内，**早停拒绝 0/9、完整碰撞 CFTP 1/9、逐倍重启前缀 0/9**。唯一交付是 1747 的第二次重复，CFTP 第 28 次返回正确标签 `1`。三法合计 860 调用、572,546 个生成 token、11,341.75 秒（3.1505 A100 方法计时小时）。另计加载 24.31 秒及 3 次一 token 热身。同组各法共有的 284 个种子与输出哈希全部一致，早停和前缀的 288 个位置也全部匹配。没有两个方法在同组都成功，无法据此估计成功输出间的墙钟速度比。现有回执没有 A100 实付 CU 或货币账单。[正式阶段报告](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/REPORT.md) · [含中途存档与费用边界的运行日志](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/a1-colab-premium-20261202/RUN_LOG.md) · [终版计时原件](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/a1-colab-premium-20261202/live-pilot.json)

**两个全零概率的条件不同。** 开分前锁定 1747、128 两题，各三个种子。旧 64 抽经验律下，逐倍法在两题 32 次内的返回率分别为 0.51906、0.40587；若各重复独立，则六次总交付期望 2.775、全零概率 **2.333%**，实际 0 落在预先的 [1,5] 区间外。改为条件在已实际生成的六条回答带，只对算法私有硬币积分，五条带不可能交付，第六条机会是 **25/102**，故全零概率为 **77/102 = 75.49%**。128 的第一条带曾在同批出现某标签 10 次，增量接受质量仍为零；达到八次重复本身不足以保证交付。[事前锁](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/LIVE_PREDICTION_LOCK.json) · [事前预测](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/live_prediction.json) · [九条带的逐步有理数](traces_final.json)

独立复核直接删去当前计数向量中每一种可能的末样本，按其出现频数加权前一层接受质量，再从当前整批质量中扣除，逐位置还原了两种前缀的所有交付概率和原种子选择。**事后**改为一段连续前缀、保持 32 次原始调用，1747 三条带在原种子上分别于 **22、15、26** 次返回正确的 `1`；128 三条带均未返回。只重新抽取私有硬币，六条带上预期正确交付恰为 3。原件只有每种算法的整次耗时，无法从这三个停止位置恢复新法的实测秒数。本例也不推翻无截止、经验 \(p^8\) 的 11.29× 调用成本结果。[反事实方法与结果](REPORT.md) · [无截止成本的整数证书](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/a1_colab/analysis/occupancy_exact/integer_certified_panel.json)

## 待批准的唯一下一批

1. **问题与输入。** 先由用户确认这项开发检验及判据，再用本机已经评分的 Mistral 24 题文件，排除全部三道计时题。剩余 **21 道、每道 64 抽**都曾用于成本等开发分析；按原 `sample_idx` 固定切为 `[0,31]`、`[32,63]` 两条不重叠的原始回答带，共 42 条。空 boxed 消耗一次调用并弃权。同时比较单连续前缀、已部署逐倍重启前缀、原早停拒绝、原 CFTP；两种前缀精确积分各自的私有随机性。每题先平均两条带，再对题等权。[可运行的本地入口](shadow_prefix.py)
2. **一次裁决。** 建议事前冻结主指标为 32 次内的交付率，保护指标为全题正确交付率，未返回均计零。对每个既有固定对照报告配对差，重抽以 21 道题为单位，每次重选对照中均值最高者；42 条带不能当作独立的 42 道题。只有相对最强固定对照的主指标配对 95% 下端大于 0、正确交付点估不降、且至少两道题有正贡献，才申请新的在线开发检验。这是新增规则的拟议筛选线，需用户先同意。空结果、单题驱动或仍跨零即收口；这次只复用答案序列，不产生墙钟证据。
3. **复算命令。** 在救援工作树根目录运行下列命令，输出必须使用未占用路径。入口已用三种合成回答带检查四臂，并用三组合成题级分数检查配对重抽与入选门槛。预设以 20261202 为种子重抽 5,000 次。21 道开发题等待批准。

```sh
source_root=/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027
run_dir="$source_root/results/local_runs/a1-colab-premium-20261202"
handoff=results/local_runs/a1-timing-handoff-20261202
python3 -B "$handoff/shadow_prefix.py" "$source_root" "$run_dir" "$handoff/shadow21.json"
```

**何时才值得付费验证短预算。** 若上述门槛通过，先用逐题差和翻转率核算样本量。可申请一次**新的 24 道 Mistral 开发题×1 个独立的 32 调用串行带**，取现有 development 分片 10–15 的固定 ID（与旧 Mistral pilot 零交集），每次请求记录实际起止时间、种子、token 及输出哈希，让所有算法共用。合计最多 768 个真实调用。按已测串行均值 13.19 秒/调用，约 **2.81 A100 小时**，另计加载、热身与租用开销。24 个无平题的单侧 5% 符号检验需至少 17 胜，若真实胜率 0.75，功效约 76.6%；许多题同为零时，有效不一致数更小。依据 21 题结果若预算达不到约定功效，先提交所需规模；不把 24 题当成必然充分。现有 `live.py` 和 `ready.py live-pilot` 固定取旧 pilot 前三题；正式采新串行带前须实现并核对新 ID、逐请求时间和明确宽度 1 的入口，再由用户批准。共用原始带可验证按截止的交付及配对解码时间，独立方法进程的成功墙钟比仍需足够的真实共同成功记录。[原串行实现](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/live.py) · [现有计时/分片范围](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/ready.py)

**250 题 reserve 单独审批。** 该面板与 250 道 development、24 道 pilot 及已登记旧开发 ID 无交集。若用户决定确认的是**无截止经验 oracle 的调用成本**，先冻结 Mistral 版本、\(k=8\)、逐题较优的 CFTP/早停拒绝、1.5× 和 3% 数值精度，再以 `ready.py reserve` 取 0–62 号分片，最后一片 2 题。250×64 为 16,000 次生成；按 24 题批生成的实测 241.3 tokens/s 与现有平均长度，约 **9.78 A100 解码小时**，每条都达 4,096 tokens 且吞吐保持时约 **75.44 小时**。该预算适用于批量生成，不适用于完整实时逐法计时。250 题单侧 5% 至少需 139 题成本比严格过线，胜率 0.60 时功效约 93.1%，0.548 时约 42.7%。两组跨源准确率扩算已收口。本次保留 A100 会话不代表留出、后续计费或新方法已获批准。[冻结面板](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/panel.json) · [成本与功效预算](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/NEXT_A100.md)
