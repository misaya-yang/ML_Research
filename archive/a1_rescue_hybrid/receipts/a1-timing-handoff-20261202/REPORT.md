# A100 首轮判断 · 32 次原始调用的截止

**原前缀法在正式 A100 计时中 0/9 交付。留在同一条样本历史里再做精确校正，有证据值得开发验证。** 原执行会话完成 3 题×3 个种子×3 法，共 27 条回执、860 个正式调用、572,546 个生成 token 和 11,341.7 秒，另有 3 个独立热身。早停拒绝 0/9，普通 CFTP 1/9（第 28 次交付正确的 `1`），逐倍扩展并重启的前缀法 0/9。三法同组共同可见的 284 个位置均有相同种子与文本哈希，两两累计的 856 个共享位置也全部吻合。截尾纳入后的平均秒数依次为 421.36、417.74、421.10。源文件 SHA-256 为 `3555dc84a8774cf5cc7f989bf22764abc6073493ccf102b5cb1be545d291c57d`。[逐项核验](audit.json) · [原执行报告](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/REPORT.md)

### 哪个预测落空

在读第二、三题的在线结果前已锁定 6 条独立种子。在旧 64 抽经验律下，逐倍前缀法预计交付 2.775 次，95% 预测区间 [1,5]，全零概率 2.333%。实测为零，触发了预先写下的反证标准。早停拒绝和普通 CFTP 分别落在 [0,2]、[0,3] 内。Mistral 的 11.29× 是有另一明确定义的、无 32 次截止的经验调用比。[事前锁](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/LIVE_PREDICTION_LOCK.json>) · [完整预测](</Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/icml-goal-20261202/live_prediction.json>)

### 失败发生在哪一步

使用与云端 SHA 相同的 `next_masses` 和整数抽签程序，逐行重演全部 9 条已保存样本流，复核了每个前缀种子的结果。对事前锁定的六条，第一段在首个失配时便清空历史，第二段 16 个有效答案后再清空。在 **4/6** 条流的任何一段都未出现八个相同标签。第五条虽在一段里出现过十次同一答案，精确校正给定其实际顺序后，在有八个以上见证的四步上新增返回概率全为零。余下的一条有 **25/102** 的交付机会，这次私有随机数没有选中。固定这六条真实流、只重掷算法的随机数，全零概率为 **77/102 = 75.49%**。事前的 2.333% 还对未来模型生成取平均，两者所条件的信息不同。[逐条区段、计费与吸收质量](traces_final.json)

原池中两题的最多数答案在 64 个原始样本中分别出现 **33、36** 次；在线三次重复的 96 个原始调用中分别出现 **43、42** 次。即使总数充足，前缀法也只能在当前区段的特定历史上发放剩余概率。这定位了零交付的直接原因。六条流不足以区分真实生成分布变化、64 抽频数估计误差和随机波动所占的比例。

### 同材料、同预算的反事实

将同一套原有前缀核用于**一个持续到 32 次原始调用的历史**，只改变何时清空。使用完全相同的原始样本和私有种子，第二题三次分别在第 **22、15、26** 次返回正确的 `1`；第三题与首题均未交付。锁定六条上的事后反事实是 **3/6**，全部来自同一道题；这项替换是在看完正式结果后分析的。条件在这六条流，积分掉私有抽签，预期交付为 3.03663 次，预期正确交付恰为 3 次。没有为此重跑 GPU，也无法从整次耗时推算这个新时刻的实际墙钟。[算式和复算入口](trace_diagnosis.py) · [下一批实验与批准条件](NEXT.md)

复算从救援工作树根目录执行，输出到新的临时文件。

```bash
old_root=/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027
owner="$old_root/results/local_runs/a1-colab-premium-20261202"
prior="$old_root/results/local_runs/icml-goal-20261202"
handoff=results/local_runs/a1-timing-handoff-20261202
handoff_tmp="$(mktemp -d)"
python3 -B "$prior/read_timing.py" "$owner/live-pilot.json" "$handoff_tmp/audit.json" \
  --prediction "$prior/live_prediction.json" --scored-reference "$owner/pilot.raw.scored.jsonl"
python3 -B "$handoff/trace_diagnosis.py" "$old_root" "$owner" \
  "$prior/LIVE_PREDICTION_LOCK.json" "$handoff_tmp/traces_final.json"
cmp "$handoff_tmp/audit.json" "$handoff/audit.json"
cmp "$handoff_tmp/traces_final.json" "$handoff/traces_final.json"
```
