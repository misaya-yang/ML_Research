# 选出来的评测配比，换一批题还有效吗？

在 MMLU-Pro 上，发现题上的分差增益为 **4.28** 个百分点，剩余全部题目上兑现 **1.31** 个百分点。在 BBH 上，对应结果是 **6.45** 和 **3.78** 个百分点。任务专长确实随题目迁移，但只看选权重时用的题，会明显夸大模型对之间可移动的分差。

预注册 G0 与 G1 均为 **PASS**。独立审计结论为 `agree=true`。[独立复算](../../results/local_runs/independent_directions_20261128/witness_transfer/audit/G1.json) · [逐条数字来源](claims.json) · [五行状态](status/G1.md)。

## 一批题用来选配比，另一批题用来验证

从 RouterEval 固定版本中取同一批 23 个系统，按模型标识中的名称分为 9 组，共 232 个跨组模型对。每对模型在每个任务上回答相同的题。以各任务等权的平均正确率之差为参照，只改变任务权重，归一化后单项权重介于等权的一半与一点五倍之间。每一对模型分别拟合最有利的权重，并在新题上沿用。表中“增益”指模型间分差相对等权移动了多少个百分点。

| 基准 | 源题数 | 身份筛选后题数 | 任务数 | 每个发现面板题数 | 确认题数 | 验证目标的全部余题 |
|---|---:|---:|---:|---:|---:|---:|
| MMLU-Pro | 12032 | 11282 | 14 | 448 | 672 | 10274 |
| BBH | 5761 | 5753 | 24 | 768 | 1152 | 4025 |

在每个任务中，先保留 8 道原始评分探针，各取 32 道题组成两个互斥发现面板。两套配比和开发期对照先封存，再开放每任务 48 道确认题 H。确认估计与区间再次封存后才开放 R。最后普查 H∪R，得到固定配比在所有余题上的精确优势。H 是普查的一部分，两列回答的是同一目标。规范化后重复出现的题干全部剔除。分组取自模型标识中的名称，用于平衡比较权重；架构血缘并未核验。[原始数据发布](https://huggingface.co/datasets/linggm/RouterEval) · [作者论文](https://aclanthology.org/2025.findings-emnlp.208/) · [内容和模型清单](../../results/local_runs/independent_directions_20261128/witness_transfer/design/manifest.json)。

## 分差中有多少能够迁移？

| 基准 | 发现增益 | 确认增益 [同时区间] | 同题乐观偏差 [同时区间] | 精确余题增益 | 原增益缩水比例 |
|---|---:|---:|---:|---:|---:|
| MMLU-Pro | 4.28 | 1.56 [1.12, 2.01] | 2.72 [2.27, 3.16] | 1.31 | 69.33% |
| BBH | 6.45 | 3.47 [3.10, 3.85] | 2.97 [2.60, 3.35] | 3.78 | 41.35% |

分差及偏差均为百分点。固定发现题后，乐观偏差等于发现增益减去确认增益。预注册要求两套基准的迁移下界均至少为 0.50 个百分点，偏差下界均至少为 1.00 个百分点，且偏差下界占发现增益至少 25.00%。两套余题普查值都在对应区间内，并同时满足实质效应阈值。区间按题目计算同题下所有模型对的共同贡献，采用有限总体修正、Welch 近似及跨基准的 Bonferroni 校正。条件总体、估计量和同面板交叉估计恒等式见 [数学说明](THEORY.md)。

## 哪些配比真的翻转了顺序？

每个模型对在每个发现面板得到一个有利端点，同时检查其相对于等权的镜像端点。严格翻转要求同一面板上的等权、加权分差异号；平局不计。下表的重复翻转还要求同一端点再次翻转。

| 基准 | 模型对 × 发现面板 | 发现题翻转 | H 上翻转（全部） | 发现与 H 同端点 | 普查翻转（全部） | 发现与普查同端点 | 发现与普查同端点且同方向 |
|---|---:|---:|---:|---:|---:|---:|---:|
| MMLU-Pro | 464 | 62 | 14 | 8 | 7 | 2 | 2 |
| BBH | 464 | 93 | 32 | 20 | 36 | 26 | 26 |

在发现题已翻转的见证中，余题普查重复翻转的比例为 MMLU-Pro **3.2%**、BBH **28.0%**。各行共用同一组模型，多对模型也作答了同一道题，故这些计数只描述这份归档。即使一组配比稳定地移动了分差，它也必须克服原先的等权胜负边际才能改变顺序。

## 哪些发现期对照估得准？

表内为“估计 − 精确余题增益”，单位为百分点。原面板估计、交叉互评、Efron 校正、袋外评估和 H 均以原始发现配比的跨题收益为目标。等权、循环移位和合并拟合各有自己的配比，误差相对于各自普查计。

| 基准 | 原面板估计 | A↔B 互评 | Efron 校正 | 袋外 | 确认 H | 等权 | 循环移位 | 合并拟合 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MMLU-Pro | 2.97 | 0.05 | 0.82 | -0.23 | 0.25 | 0.00 | -0.34 | 1.87 |
| BBH | 2.67 | -0.19 | 0.69 | -0.31 | -0.31 | 0.00 | -0.21 | 1.42 |

交叉互评在两个发现面板间交换已经选定的配比，每个方向使用另一组题。循环移位保留了各任务权重的取值和总预算。其精确余题增益在 MMLU-Pro 为 0.98 个百分点，与所选配比仅相差 0.34 个百分点；在 BBH 为 -0.62 个百分点。与同一组权重的这种固定移位相比，MMLU-Pro 上针对任务分配权重所增加的优势很小。给合并拟合每个任务 64 道发现题后，精确增益分别为 1.59 和 4.25 个百分点。

## 稳健性与适用范围

| 基准 | 重分割普查增益（最小 / 中位 / 最大） | 重分割乐观偏差（最小 / 中位 / 最大） | 逐一移除名称组后的普查增益范围 |
|---|---:|---:|---:|
| MMLU-Pro | 1.11 / 1.33 / 1.53 | 2.61 / 2.98 / 3.52 | 1.09–1.43 |
| BBH | 3.58 / 3.78 / 3.95 | 2.13 / 2.51 / 2.97 | 3.51–4.12 |

表内为百分点。64 次预设重分割反复使用同一归档，反映分题敏感性。原始归档的逐题加权正确率、去重后的逐题分数，以及等任务权重分数均逐模型单列。[敏感性和全部逐模型分数](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/sensitivity.json) · [源题数、剔除原因与模型名单](../../results/local_runs/independent_directions_20261128/witness_transfer/design/manifest.json)。

结论适用于冻结的模型、任务、作答记录、可行权重幅度和余题池。共同模板、近重复、训练污染及发布者选择纳入的系统，都限制外推。MMLU-Pro 采用原始准确率，BBH 采用原作者记录的归一化选择正确性；模型输出和提示随发布版本固定。各模型对有各自的配比，不能把逐对结果拼成一个共同排行榜。

## 正文定位与可复核证据

分布假设敏感性、基于家族 DIF 重组题目，以及选优后统计校正已有直接先例。本研究能支撑的贡献是：在相同任务、模型和输出下，用互斥题目与余题普查量出有利配比的可迁移部分，并检验实际翻转是否兑现。把结论扩展到未来模型或新任务，需要另取独立采集的系统与基准。这些扩展不属于本轮的 G1。[Ailem 等](https://arxiv.org/abs/2404.16966) · [Zheng 与 Yang](https://arxiv.org/abs/2609.00482) · [SIREN](https://arxiv.org/abs/2605.05973) · [样本平均优化](https://doi.org/10.1016/S0167-6377(98)00054-6)。

[主结果与判据](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/G1_provisional.json) · [发现期与 bootstrap 明细](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/development.json) · [确认结果与逐对翻转](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/holdout.json) · [精确普查与各基线误差](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/census.json) · [计算作业回执](../../results/local_runs/independent_directions_20261128/witness_transfer/jobs) · [冻结和运行台账](LEDGER.md) · [正文骨架](PAPER_SKELETON.md)。

[选题与落选理由](RESEARCH_QUESTION_PROPOSAL.md) · [每个候选一页的提案](../../results/local_runs/independent_directions_20261128/selection/proposal_pages/candidates.pdf)。

[论文图（PDF）](../../results/local_runs/independent_directions_20261128/witness_transfer/figures/witness_transfer.pdf) · [图点与各文件校验和](../../results/local_runs/independent_directions_20261128/witness_transfer/figures/manifest.json)。

## 本机执行与复现

本机识别为 Apple M4 Max，物理内存为 36 GiB。该研究的正式计算使用 CPU，GPU 模型计算为 0 小时。从预注册冻结至图件完成经过 28.2 分钟，受锁作业累计 220.8 秒。前者包含准备与独立审计的等待时间。两个测量口径分别保存。原始探针取自 RouterEval 制作者发布的详细评测记录，核查的是留存的逐题评分字段；未进行人工重新阅卷。下载的公开版本按字节校验，实验计算和复核均在本机完成。

从仓库根目录执行以下只读核验，检查原始输入、各阶段冻结先后、审计签名、图件、报告数值、预算及锁释放。

```sh
~/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/verify_package.py
```

独立复核的首次尝试因提示文件的归档成员名而退出。修正读取器后，独立实现从原始发布记录重算，对照 47,155 个字段并签字同意。[读取器修复回执](../../results/local_runs/independent_directions_20261128/witness_transfer/audit/a2_repair.json) · [原始输入版本及探针来源](../../results/local_runs/independent_directions_20261128/witness_transfer/raw/SEALED.json) · [运行账单](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/operations.json) · [协议变更登记](PROTOCOL_DEVIATIONS.md)。
