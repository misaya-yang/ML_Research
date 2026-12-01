# A1 · M4 Max 1.5B 答案池快照（2026-12-01）

**Qwen2.5-1.5B-Instruct 的 MATH500 和 AIME60 已生成并完成评分；没有从这两池得出采样成本门槛或多模型准确率门槛的 PASS/KILL。**

| 数据集 | 题数 × 每题生成 | 正确样本 / 总数 | 单抽准确率 | 每题最高频 boxed 字符串占比：中位 / 均值 | 占比 >0.7 | 无 boxed / 达长度上限 |
|---|---:|---:|---:|---:|---:|---:|
| MATH500 | 500 × 64 | 13,956 / 32,000 | 43.61% | 0.406 / 0.468 | 139/500（27.8%） | 449 / 33（0.10% 达上限） |
| AIME60 | 60 × 256 | 136 / 15,360 | 0.89% | 0.082 / 0.109 | 0/60 | 254 / 63（0.41% 达上限） |

答案频率以**原始 boxed 字符串**计数，分母包括该题所有生成，缺失 boxed 不充当一种答案，不合并数学等价字符串。准确率沿用原评分器的数学判等，不是上述精确字符串匹配。MATH500 有 455 题至少一条正确；AIME 有 24 题至少一条正确，36 题一条也没有。低模型准确率与答案分散并存，不能把 AIME 上的分散当成算法收益或强模型表现。

## 来源与复核

- M4 原始数据：`~/a1_pools/pools/qwen2.5-1.5b-instruct/` 的两个 raw JSONL、两个 scored JSONL、两个原评分 summary；[汇总](summary.json)列出样本数、评分统计和六个文件的 SHA-256，[逐题表](per_problem.csv)包含 560 行、不含答案或生成文本。原始生成、逐条评分和模型权重均留在原机。
- 本次逐项核验了 raw/scored 的唯一键、每题完整抽样索引、长度、结束原因、原统计的逐题计数和全部汇总。未重跑模型或改变评分。
- 原运行入口：`~/a1_pools/scripts/{driver.sh,pool_gen.py,score_pool.py}`；生成日志及偏差见 `~/a1_pools/{logs,README_DEVIATIONS.md}`。MLX/M4 Max、1.5B bf16、temperature 1.0、top-p 1.0、不限 top-k、最多 4,096 个生成 token；Qwen chat 模板，抽取最后一个 boxed 答案；原运行有本地 tokenizer 补件，具体见运行说明，不声称与其他论文设置相同。AIME60 来自 AIME 2024 和 2025 各 30 题。7B 4-bit 另行生成，未混入本表。
- 从 M4 冻结文件重算，不会写入原目录：

```sh
python3 experiments/pro_screen/a1_pool_snapshot/summarize.py \
  --pool-dir "$HOME/a1_pools/pools/qwen2.5-1.5b-instruct" \
  --output-dir results/local_runs/a1-1p5b-m4-20261201
```

## 门槛仍缺什么

按[简报](../STUDY.md)分别验证：在固定经验分布上，按每个完成输出计所有查询，对照 CFTP 与早停拒绝中逐题更便宜者；再独立比较异质乘积与最强单源幂采样的目标准确率。前者的成本比、后者的 2 个百分点价值门槛均未在这份快照验证。模型单抽准确率不是上述任一比较的结果。[理论存档](../theory_review_20261130/README.md)。
