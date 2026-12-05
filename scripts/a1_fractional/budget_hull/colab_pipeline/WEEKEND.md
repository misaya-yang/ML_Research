# 周末从 main 开跑｜2026-12-04

**主问题：只给 IID 标签，不给概率时，达到同一幂分布需要多少抽？** 本包同时保留胜出和反转。独立 Qwen 256 条留出中，α=2.25 时 Wald 对 CFTP+Mendo 的截断平均抽数为 51.75 对 47.92；α=2.75 为 58.32 对 113.55；α=3.5 为 113.36 对 193.99。它们不是毫秒或答题正确率。[各层与配对区间](../evidence/cbr/independent256_summary.json)；[原始输入与产物 SHA](../evidence/weekend/state.json)。

| 已解决 / 待验证 | 从哪读起 |
|---|---|
| 整数与非整数的样本成本、主张范围 | [证据与论证边界](../EXACT_PAPER_SPINE_20261204.md)、[理论索引](../THEORY_INDEX_20261204.md) |
| 截止返回为何有偏、回退应近似谁 | [缺失质量恒等式](../DEADLINE_RESIDUAL_20261204.md)、[固定字母表 minimax 的假设和范围](../FIXED_ALPHABET_DEADLINE_MINIMAX_20261204.md) |
| 低阶替换提案在 Qwen 开发集未赢；高阶条件下出现反转 | [低阶拆解](CBR_REVIEW_20261204.md)、[高阶 CPU 与多步 mock，非真机墙钟](MULTICHUNK_AND_HIGH_K_20261204.md)、[数字](../evidence/weekend/high_k_and_rollover.json) |
| 通用样本调温不等于数学正确率、均值不等于尾部 | [先前同预算判断](SLACK_DECISION_20261204.md)、[AR/静态范围](../evidence/weekend/state.json) |
| 同碰撞率但最佳方法不同，硬 cap 影响条件分布 | [碰撞反例与分段分析](../../core_readout/m4/COLLISION_CERTIFICATE.md)、[直接拒绝的截尾重算](../../core_readout/m4/loss/DIRECT_RAW_CAP.md) |

## 无卡：先确定拉到的版本、看得到的证据

在项目根目录，用已有 Python 环境（NumPy、SciPy；现役 Colab 入口不创建 venv）：

```sh
git rev-parse HEAD
B=experiments/a1_fractional/budget_hull
P="$B/colab_pipeline"
python3 -B verify_core.py
python3 -B "$P/test_launch.py"
python3 -B "$P/test_weekend_inputs.py"
python3 -B experiments/a1_fractional/core_readout/m4/collision_counterexample.py
python3 -B experiments/a1_fractional/core_readout/m4/direct_cap.py
```

归档的 Qwen 有限预算 AR 采集器（旧协议，不是新 CALM 多步、也不是新独立 256 语境）：

`PYTHONPATH=Claude_worksapce/A_STAR_Long/calm_quality python3 -B experiments/a1_fractional/budget_hull/qwen_ar_logit_collect.py --help`。整数阶成本与理论尺度在固定留出子集上的排序可另见[Spearman 审计](../evidence/weekend/integer_scale_audit.json)，不据此推断普适运行时间。

## G4：恢复冻结 CALM 面板，再接严格同预取真机实验

需要现有 CALM-L 权重及可用的 CUDA 环境。面板锁定 2 smoke、16 dev、48 holdout；仓内只有样本 ID 与哈希。以下命令在原卡上**仅在没有同一运行时**使用。DATA 与 RUN 指向私有、可写目录；各不同输入用不同 RUN。

```sh
: "${DATA:?set DATA}" "${RUN:?set RUN}"
B=experiments/a1_fractional/budget_hull; P="$B/colab_pipeline"
python3 -B "$P/restore_calm_panel.py" --cache "$DATA/lambada_test.jsonl" --out "$DATA/calm_panel" --download-if-missing
python3 -Bu "$P/launch.py" g4 --panel "$DATA/calm_panel/fresh_panel.json" --history "$DATA/calm_panel/history.json" --out "$RUN/calm" --exact-only
```

恢复脚本校验数据 SHA、每个提示的 SHA、最终面板和历史 SHA；不能用旧 Stage2a 的 patch_panel.json 代替。源不可下载时，使用已缓存的同 SHA 源。后续多步必须先通过[原生 smoke](MULTICHUNK_AND_HIGH_K_20261204.md)；已有 600 个模拟轨迹不是 CALM 墙钟结果。

## A100 / CPU：已完成的 288 个谱优先复用，不重复付卡费

使用现有非公开静态面板（M4：`results/local_runs/a1-selective-temperature-20261204/static_panel.jsonl`，SHA-256 `bb7c79f7067dca2d64619f7e03e14466ca4243225fa96a6cb59b41c691594b6c`）。周末更换主机时，在私人通道复制该面板或已归档的 NPZ；**Git 本身不携带模型权重、原始段落或 NPZ**。这是 32 个英文开发语境、256 个越南文维基留出语境，每个语境 32,768 个样本；不是四个模型或四个测试集。[面板勘误](../evidence/weekend/panel_source_correction.json)：32 条来自 13 个文档，256 页互不相同，其中旧时间段 253、新时间段 3；留出是同一来源家族，不是跨语料复现。CPU 输入目录须含两个 split 的 NPZ，不含其他面板数据。

```sh
B=experiments/a1_fractional/budget_hull; P="$B/colab_pipeline"
# 只在需重采时：把 QWEN_288_JSONL 指向上述冻结面板。
python3 -Bu "$P/launch.py" a100 --panel "$QWEN_288_JSONL" --out "$RUN/qwen" --micro 4
python3 -Bu "$P/launch.py" cpu --npz "$QWEN_NPZ" --out "$RUN/cpu" --reps 128
python3 -Bu "$B/high_k_architectures.py" "$QWEN_NPZ" "$RUN/high_k.json" --n 96 --reps 64
```

旧 32 留出上的停时消融：`python3 -B "$B/stop_time_ablation.py" "$B/paired_replay_controls.py" "$RUN/stop_time.json" --npz "$QWEN_OLD_NPZ"`。不要把旧面板复算当 256 留出的独立结果。脚本保留所有截尾，按论文协议区分逻辑抽数、物理批量与真机时间。完整任务排列和输入冻结见 [双卡入口](README.md)。

后续 A100 的精确续写对照：[同预算脚本与启动条件](QWEN_EXACT_AR.md)。
