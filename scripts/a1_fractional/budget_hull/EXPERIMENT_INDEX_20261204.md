# ICML 2027 · 2026-12-04 实验结果索引（M4 Max）

**核对快照：2026-12-04 09:36 UTC（北京时间 17:36）。** 工作树 `ICML_2027`，基线 `c0790d5`。这个索引按证据归档，不改原始数据、运行队列或 Git。只将已经有完成回执的结果称为已完成；部分分片、panel、冒烟脚本不算实验结论。

## 一眼看结论

1. **精确采样胜点：真实 CALM 原生四 token 的同抽数优势。** 旧 A100 归档按相同的 32,768 次逻辑抽样重切，Wald 在 CALM-L/α2.75 的交付 **94/192 vs 16/192**，差 **+40.6pp [28.1, 53.1]**。L/α2.50、L/α2.25、XL/α2.75 分别 +31.3、+9.9、+34.9 pp。4 组在此 cap 都没有不可判定的右截尾。原 2 秒结果仍可列，但不能替代相同预取的墙钟确认。
2. **短预算唯一留下的应用候选：Wald + 同前缀 factorial 回退。** G4 用旧 CALM 独立半池重算，相对固定 2/3 混合，全词表 TV 差 **−.00687 [−.01149, −.00135]**，top16+尾 **−.00892 [−.01352, −.00335]**；约 **345 vs 640** 原始抽样。固定 640 抽封顶下属于同源回放收益，不是新盲测或墙钟结果。
3. **不是答题更准，也不是全面赢近似。** 原词级 A100 在平均约 59 ms 时对 factorial-640 更保真，但全请求 pooled p95 **155.24 vs 61.22 ms**；下游猜词正确率未过门。真实 CALM 的理想整数凸包差低于参考分辨率，不能把理论分离或模拟回退说成真实业务必须精确。
4. **今日真正新增的是理论相应的 G4 CPU 证书与对旧真机的复算；尚未收到两项新 CALM 真机数据、也未收到隐藏 logits A100 的 CUDA 首批回执。** 资源探针只证明进程和分片，不证明结论。

## 完成且已核验的证据

以下路径相对于仓库根。G4 CPU 原件统一在 [`results/local_runs/a1-critical-frontier-20261204-y4ag2myo/`](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo)，各主结果的 `done.json` 检查码与本机文件（压缩结果取解压字节）一致。逐项配置、复跑及 CI 口径见 [FOLLOWUP_REPORT](FOLLOWUP_REPORT.md) 与 [INTEGRATED_EMPIRICAL](INTEGRATED_EMPIRICAL_20261204.md)。

| 条线 | 主结果 / 边界 | 唯一优先回执 |
|---|---|---|
| 临界碰撞（G4 CPU） | 144 格×3,072 次。近均匀、几何分层随规模增大趋于泊松；厚头直接泊松误差约 .1882，单列厚头计数降到 .00584。标度观察对应有假设的定理，不外推到任意重尾。 | [critical_collision/result.json](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/critical_collision/result.json) · [证明](FOLLOWUP_THEORY.md) |
| 终点 / 流 LP（G4 CPU） | 24 终点格 / 40 流格，最大上下证书差 2.01×10⁻⁸ / 6.70×10⁻¹¹，10 个相同硬预算格互验。只对指定有限谱族有效。 | [终点](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/terminal_lp/result.json) · [流](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/flow_lp/result.json) · [互验](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/verify_frontiers/result.json) |
| 反例与硬截止（G4 CPU） | 7,200 格反例搜索；48 个精确风险格、150 个压力格。首碰撞输出一般不等于 `q_r`；有回退时 TV≤失败率，往往远低于失败率；这个结论不是“按时交付条件下精确”。 | [反例](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/long_tail/result.json) · [风险](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/finite_risk/result.json) |
| CALM 四预算/双指数回放（G4 CPU） | 16 旧开发 / 48 旧留出，两个独立参考半池换向；1,152 记录。α2.75、640 抽，已见三碰撞 99.76%，保守门仅开 5.09%，只选恰好次数的规则排掉大部分头部；自适应路由/简单头尾未超越固定混合。 | [回放](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_tv/result.compact.json.gz) · [半池校验](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_source_receipt.json) · [oracle 拆账](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/projection_oracle/result.json) |
| 同池回退与鲁棒性（G4 CPU） | 640 抽的新版回退复核支持表首结果；直接等输出估计 top16+尾差 **−.00722 [−.01173, −.00183]**，带控制变元全词表 **−.00687**。将末 128 抽置无效，TV96 退化 mix/Wald 分别 .00772/.00652。 | [主复算](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/wald640_reconcile_receipt/result.json) · [固定版压力](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/prefix_stress_fixed/result.json) |
| 参考误差（G4 CPU） | 480 折/规模明细，12 个覆盖校准格；32,768 参考原抽下，指定经验法差的 96 旧折中位区间半宽 .01983，0/96 证实超过 .03、88/96 可排除超过 .03。对象不是新方法或理想凸包真实间隙。 | [reference_intervals/result.json](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/reference_intervals/result.json) |
| 同池独立本机核算（M4 CPU） | 同 48 旧留出、独立模拟随机流，控制变元估计 top16+尾 **−.00810 [−.01287, −.00274]**；固定独立小保底较差。支持 G4 方向，不计作第二个真实来源。 | [failed_paths_result.json](../../../results/local_runs/a1-integrated-empirical-audit-20261204/failed_paths_result.json) |
| 精确整数保底（CPU） | 448 三阶→160 二阶→32 独立 raw 的总 cap640；各接受阶段条件精确，总体非精确 α。平均 481 抽，但跨半全 TV .09703 vs 经验 2/3 .07033，差 **+.02670 [+.00913,+.04854]**；不进入确认组。 | [结果](../../../results/local_runs/a1-integrated-exact-batch-20261204/result.json) · [实现](exact_batch_frontier_replay.py) |
| 同抽数与旧 SLA（M4 CPU 重读真机） | 4 组 Stage2 归档用逻辑抽数去除预取解释；旧词级固定近似相对 Wald 的真实 TV 劣势的事件下界约 .0341，单侧 97.5% 下端 .0204，不依赖 R2 词频。旧短 SLA 曲线相交：50ms Wald/Factorial640 60.55%/0%，75ms 77.76%/99.98%。不是新真机。 | [抽数重切](../../../results/local_runs/a1-integrated-empirical-audit-20261204/cap_recut_result.json) · [词级重切](../../../results/local_runs/a1-integrated-empirical-audit-20261204/word_recut_result.json) |
| 真实确认样本量（CPU） | 用旧 top5 配对估计方差，96 请求/语境时 2pp 差约需 49 个语境，1pp 约 194、0.8pp 约 302。「48×96」不能先承诺精确识别 .008 的小收益，尤其不是全 TV 的功效计算。 | [脚本与结果](../../../results/local_runs/a1-integrated-sla-power-20261204) |
| 未知尺度（CPU） | 4,000 前缀轨迹，碰撞 pilot 大规模拟合斜率 .985–1.019；α2.75/m8192 pilot 平均 .652m。此范围未到 (R) 渐近交叉；即使头标签找对，未经证书的比例 TV 仍 .0485。只验证 pilot，不把它当完整算法实测。 | [结果](../../../results/local_runs/a1-integrated-unknown-scale-20261204/result.json) · [实现](unknown_scale_stress.py) |

## 真机、旧线和当前资源

| 项目 | 最近可证状态（UTC） | 查开放项 / 归档 |
|---|---|---|
| **G4 现役 GPU：Granite8B 深 MATH500** | 09:29 preflight，vLLM PID 260597、父 PID 260427，3 次 GPU 采样均 100%（92,554 MiB），**708 个非空分片**；事件追加到 09:29:53。未见完整结束回执。不是 CALM。 | [G4 作业与旧线区分](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_g4_shard_inventory.json) |
| **G4 旧 GPU：Granite T=.7 b0** | 07:44 正常退出，现有 100 个远端分片。心跳里的 `valid_shards=100` 来自此旧路径，不是现役只完成 100 片。旧答题线留档，不新增分析。 | [同一 G4 inventory](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_g4_shard_inventory.json) |
| **A100 既有 GPU：Qwen1.5B 双温数学池** | 09:28 心跳 PID 8486 / 505 有效分片；本机已核对 5 ZIP 的 SHA 与冻结 manifest：冒烟、开发、留出 .00–.02。留出每包 8 题，本机已封存 **24/96**；不是完整回放或留出结论。 | [运行根](../../../results/local_runs/a1-qwen-temp-a10080-20261204-0w278e00) · [双卡探针](../../../results/local_runs/a1-a10080-guarded-20261204-xjt5hd7j/health.jsonl) |
| **A100 非数学后续：隐藏 logits 的自然文本** | *准备，不是数据*。09:32 冻结 2 冒烟/16 dev/32 holdout、50 个不同 Wikipedia 源页和 50 个不同 prompt SHA。本机 `panel.jsonl` SHA 与回执一致；仅见准备目录、collector 与 launcher，尚无真机颗粒/评分回执。A100 旧线的 505 分片不是这条。 | [面板回执](../../../results/local_runs/a1-a100-hidden-logit-20261204/panel_receipt.json) · [收集](qwen_hidden_logit_collect.py) · [评分](qwen_hidden_logit_score.py) |
| **新 CALM 词级 640 抽，G4 候选** | *准备，未见真机冒烟*。2/16/48 fresh 语境已与 252 个旧 word IDs、30 个旧 patch prompt SHA 核对，交集 0；候选 48 语境不是已经冻结的充分样本量。真实短截止和重复数等 dev。 | [去重回执](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_confirmation_ready/panel_dedup.json) · [入口](calm_confirmation.py) |
| **新 CALM 四 token 1024 同预取** | *准备，未测*。2/4/24 个 Stage2a 原语境和相同 prompt tokenizer SHA 对齐；目标是修原墙钟对照，不叫新模型/分布确认。不要把旧同抽数切表说成此实验已跑。 | [原提示复核](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_confirmation_patch_ready/patch_panel.json) · [入口](calm_confirmation.py) |
| **Air 夜间池 / M4 旧紧急线** | Air 19 份原件已在 Air 快照核过，本仓派生报告已就位（AIME/AMC 深池 1.5B/7B 32/100 vs18/100 入优势区；不同于正确率）；M4 夜间留本机断点 exp1 **1285/1550** 暂停、exp2 **480/480**、exp7 **291/291** 已完、exp3 **871/1367** 因重复配置键停，旧 MLX 权重下载失败而无正式池。从未完成处不得标完成。 | [Air 19 池](../air_readout/AIR_EXPERIMENT_REPORT.md) · 本机 `~/a1_runs/extreme/extreme-two-slots-state.json`、Git `dots/m4-night-20261203:M4_STATUS.md` |

历史负对照集中在 [A100 词/块和下游实机报告](../../../Claude_worksapce/A_STAR_Long/A100_RESULTS_20261203.md)、[交接的已封存 Granite 回放](README.md)。后者的资源快照是 **07:32 UTC**；已被上表的进度覆盖。其中数学任务未打赢同预算多数票，保留为历史适用边界，不安排追加。

## 去重、保留和导航

- **先看** [目前 G4 总报告](FOLLOWUP_REPORT.md) 和 [统一施工门槛](INTEGRATED_PLAN_20261204.md)，再下钻原始回执。无随机重来的条线并没有新增证据。早期 [凸包报告](../../../archive/superseded/budget_hull/REPORT_48ctx_hull.md) 与新报告用的是同一批 CALM 旧语境，前者保留回归锚点，不作为独立第二个研究样本。
- `a1-critical-frontier-20261204` 无后缀目录主要是 Codex 启动/会话日志；真正科学主回执在带 `-y4ag2myo` 的根。不要把两目录各统计一次。硬件申请根 `a1-g4-safe-ccmBPs`、`a1-g4-guarded-request-8Vybbo` 是运营日志，不是实验。
- **替代版，不计结果：** `prefix_stress/` 首稿被 `prefix_stress_fixed/` 代替；`wald640_reconcile/`、`wald640_reconcile_fixed/` 各有非零退出，由 `wald640_reconcile_receipt/` 代替；整数臂 `unit-test-failure-before-fix.log` 不是最终实现。可以后续做归档路径清理，保留失败证据；本次未移动、删除或覆盖。
- **不同计量对象不可直接相减：** 旧 A100 96 次实际输出的经验全 TV .0888，G4 同/跨半的带控制变元估计 .0592 等，既不同臂又不同估计口径。词 law、patch law、数学答案 law 各自报，不把抽数比写成墙钟或精度收益。
- **需要先做出的决定：** 当前卡均有现役任务；新 CALM 只在不打断现役且新 dev 证明测得出足够效果时启动，先定重复数和强基线。短截止发现没有稳定 fidelity/交付优势就保留理论与同抽样结果。不为复现旧表再开卡。

复跑命令集中在 [G4 总报告 §4](FOLLOWUP_REPORT.md#4-执行矩阵与复跑)、[同预算复算](INTEGRATED_EMPIRICAL_20261204.md#reproduction)、[整数保底与功效/尺度](INTEGRATED_PLAN_20261204.md#已实做的证据更新)。复算输入为原校验 ZIP 和两半计数，未要求重新下载模型或重新生成历史样本。
