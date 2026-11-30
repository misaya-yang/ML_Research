# G0　原始评分与合成对照

**PASS**。选取 23 个系统，分属 9 个预先定义的名称组。

题目按规范化后的原始题干全局去重，保留 17035 个不同题干。锚点分别为 Llama-3.1-8B-Instruct 与 SmolLM2-1.7B-Instruct。下表把每道探针题在两个模型上的单元都纳入核对。

| 基准 | 合格任务 | 原始评分单元 | 不一致 | 原始逐题答对数 | 精简矩阵答对数 |
|---|---:|---:|---:|---:|---:|
| MMLU-Pro | 14 | 224 | 0 | 61 | 61 |
| BBH | 24 | 384 | 0 | 169 | 169 |

闭式配比与通用线性规划做了 256 次对照，最优目标值最大绝对误差为 1.33e-15。已知正效应与零效应的有限总体实验中，两套基准区间同时覆盖的比例分别为 92.38% 和 95.31%。G0 只使用探针分数和合成数据。

[原始逐项核验与门槛](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/G0.json) · [内容清单](../../results/local_runs/independent_directions_20261128/witness_transfer/design/manifest.json) · [不可变代码清单](../../results/local_runs/independent_directions_20261128/witness_transfer/design/CODE_LOCK.json)。
