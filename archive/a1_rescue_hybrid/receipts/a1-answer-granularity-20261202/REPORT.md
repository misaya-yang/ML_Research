# 在 24 个开发题上核对最终答案与完整文本的粒度

**Qwen‑7B 与 Mistral 的已有 24×64 面板中，17 题有完全相同的最终 boxed 答案，0 题有相同的完整生成文本。** 在这批有限经验表上，若把完整文本概率相乘再投影到答案，所有题的归一化常数均为零；若先在答案内聚合再相乘，则 17 题的目标存在。逐题是否有共同答案，与原执行方的 24 个覆盖标记全部一致。真实模型未观测文本的概率无法从这个样本池判定。[核对前定义](AUDIT.md) · [逐题原始结果](panel.json)

在单一 Mistral 源上，两种顺序都有定义，因而可以直接比较概率。所有 24 题的有效完整文本在该题内都互不相同。1,488 条有效输出中，518 条属于至少有两种完整表述的答案类。将经验文本分布平方后聚合，由于每个文本只有一张票，会恰好还原原来的答案频率；先聚合再平方则对答案频数平方。在 **23/24** 题上，两种答案分布不同，中位总变差为 **8,841/44,144 = 0.20027637**。这是同一批生成的可观测差异，支持把“能否读到最终答案质量”列为真实应用的准入条件。一个前缀查询要付多少才能恢复这种质量，另有与模型样本无关的理论反例。[完整下一 token 接口的下界](../../../experiments/a1_rescue/ANSWER_SCORES.md)

两侧分别按题与抽样编号连接完整文本和原评分，核对 token 计数与结束原因，非空答案才进入条件经验律。原始和评分文件的 SHA-256 均保存在回执中。从本救援 worktree 运行下列命令即可复算，输出须使用新路径。

```bash
audit_dir=results/local_runs/a1-answer-granularity-20261202
a1_root=/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027
qwen_pool=/Users/misaya.yanghejazfs.com.au/a1_pools/pools/qwen2.5-7b-instruct-4bit
audit_tmp="$(mktemp -d)"
python3 -B "$audit_dir/audit.py" \
    "$a1_root/results/local_runs/a1-colab-premium-20261202/pilot.raw" \
    "$qwen_pool/math500" "$audit_tmp/panel.json"
cmp "$audit_tmp/panel.json" "$audit_dir/panel.json"
```
