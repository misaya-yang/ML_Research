# 同一个前缀，共同比较单位改变了什么？

GPT‑2 和 Qwen2.5‑Math 的完整下一 token 实验中，两个关于年份的文段令精确配对异常昂贵。这项事后诊断固定了两个模型、64 个文段、每一行未截断概率和所有特殊 token 的处理，只改变普通输出的比较单位。将普通原始字节串映射为它的第一个字节，每个原有的来源专有标记仍保留各自的独立标签。全程只读取已经冻结的本机数据。[原词表与规则](../a1_cross/README.md) · [映射与质量守恒代码](../../../experiments/pro_screen/product_batch/byte_resolution.py)

| 文段 | 完整 token 字节串的碰撞概率 | 第一个字节的碰撞概率 | 独立配对每输出的期望总查询数 |
|---|---:|---:|---:|
| Nerva | 0.00001009 | 0.999092 | 198,120 → 2.002 |
| Tatwine | 0.00004359 | 0.997765 | 45,880 → 2.004 |

Nerva 的前缀末尾为 “from 96 to”。GPT‑2 常把空格与后续数字合成一个 token，Qwen 常先发独立空格。两种输出在首字节上高度一致。64 篇等权计，独立配对的解析期望由 4,047.16 降至 23.56 次。第一个字节协议下，四法各完成 65,536 个输出，平均总查询数分别为独立配对 23.45、标记 CFTP 57.61、逐项上界 ERS 73.57、本轮紧上界 33.84。[逐篇重叠与目标](resolution_by_document.csv) · [四法完整账本统计](summary.json)

输出粒度是一项任务定义。先乘积再合并与先合并再乘积得到的首字节目标也可能不同。64 篇中两者 TV 的中位数为 0.000316，最大为 0.7965（Attalea）。预测下一个字节只交付一个字节，整 token 查询数的下降不等于以同样成本交付了原来的文本或完整答案。

在仓库根目录运行以下离线命令可重新生成结果。第一步复用原双模型实验保存的概率矩阵和词表。

```sh
python3 experiments/pro_screen/product_batch/byte_resolution.py
python3 experiments/pro_screen/a1_real/evaluate.py --laws results/local_runs/pro-a1-cross/first_byte_distributions.npz --documents results/pro_screen/a1_cross/documents.csv --draw-dir results/local_runs/pro-a1-cross/first_byte_draws --out results/pro_screen/byte_resolution --seed 2026112708
```
