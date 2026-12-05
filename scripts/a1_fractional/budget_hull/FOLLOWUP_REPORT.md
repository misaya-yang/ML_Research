# A1 有限预算幂采样 · G4 CPU 复核

**裁决。保留临界碰撞前沿、有限预算最优证书和样本复杂度的理论主线。CALM 保留同池回退候选，本轮未启动新 GPU。** 640 次物理抽样上限下，G4 独立复算把旧 CALM 语境的跨半 top16+尾 TV 从 .06815 降至 .05923，差 −.00892，按语境配对 95% CI [−.01352, −.00335]，平均 345.0 抽。短截止下的有效交付及真实目标的保真度仍待验证。 [G4 复算](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/wald640_reconcile_receipt/result.json)

## 1. 理论和可认证前沿

- 在 \(p_{\max}=O(1/N)\)、\(N^{r-1}Z_r\to z_r\) 和硬预算 \(n\sim cN^{1-1/r}\) 下，仅输出已观察标签的置换等变规则，其可达律在 \(o(1)\) TV 内是 \(q_1,\ldots,q_r\) 的混合，且 \(w_r\le 1-e^{-c^rz_r/r!}\)。给定相等关系及其余簇的标签，大小为 \(k\) 的簇服从受排除集合限制的 \(q_k\)。排除质量界处理碰撞门、并列和停止的条件化。可达性对固定输入谱序列逐点成立。同一碰撞门在不同谱上诱导不同权重。 [证明](FOLLOWUP_THEORY.md)
- 三类谱、\(r=2,3,4\)、四个 \(N\)、四个碰撞强度构成 144 格，每格 3,072 次。\(N=128\to8192\) 时，近均匀与几何分层的泊松平均绝对误差分别从 .05058 降至 .02189、从 .06678 降至 .02263。厚头在 \(N=8192\) 的单一泊松误差仍是 .18820，单列头部计数后为 .00584。厚头还受头标签可见性约束。等均值的随机预算和硬预算也给出不同边界。 [逐格碰撞率与 Wilson 区间](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/critical_collision/result.json)
- 双种子、独立参数区间共 7,200 格。32 个近等质量标签，65 抽保证三碰撞，目标相对单抽却只变 .00875。同样为零的无约束 \(q_2/q_3\) 凸包距离，在 1 抽下可对应 .01748 与 .17838 的不可避免 TV。原始头质量同为 .30，尾部形状变化即可让升幂后的头质量从 .99676 变成 .51162。头尾质量比为 \(N^{1/3}\)、\(\alpha=3+1/\log N\) 时，到 \(q_3\) 的 TV 恒为 .08257。 [反例谱与搜索](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/long_tail/result.json)

终点 LP 有 24 格，最大上下界差 \(2.01\times10^{-8}\)。模式流 LP 有 40 格，最大差 \(6.70\times10^{-11}\)。原始策略和对偶权重投回有理单纯形，目标用四次根夹逼。\(n\le4\) 核过带标签的完整序列，终点与硬上限早停的 10 个重合格相符。 [终点 LP](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/terminal_lp/result.json) · [早停 LP](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/flow_lp/result.json) · [重合复核](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/verify_frontiers/result.json)

| 隐藏标签数 | 8 抽未知谱 minimax TV | 8 抽已知谱但标签隐藏的最坏 TV | 32 抽未知谱 TV 上界 | 硬上限 6 抽最优 TV | 硬上限 6、期望上限 3.5 时 TV |
|---:|---:|---:|---:|---:|---:|
| 3 | .082842 | .082842 | \(6.53\times10^{-10}\) | .09909 | .12691 |
| 4 | .089429 | .089429 | \(1.07\times10^{-8}\) | .10773 | .14140 |
| 5 | .088794 | .088794 | \(2.01\times10^{-8}\) | — | — |

范围为回执中列明的有限谱族。期望上限 .5 时，允许弃权的两个 6 抽格均交付 .5，TV 分别 .61072 和 .62344。可见标签 oracle 另由观察集到标签的最大流给出。投稿主线可沿用同权限整数及固定非整数复杂度对照。 [理论整合](INTEGRATED_THEORY_20261204.md) · [最强基线审计](INTEGRATED_PRIOR_ART_20261204.md)

## 2. CALM 词级回放

输入是 CALM-L 的 16 个旧开发和 48 个旧留出语境。每语境两份独立半池分别含 8,192 或 32,768 个原始抽样。开发集定路由，评估交换两半。无效样本占预算，弃权纳入 TV。下表每格为**估计平均输出律的 TV / 同为 96 次输出的经验 TV**，都相对另一半的经验升幂参考。前者对廉价臂平均条件律、对 Wald 成功路径平均实现输出，后者统一输出数。 [半池原件校验](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_source_receipt.json) · [逐语境结果及区间](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_tv/result.compact.json.gz)

| \(\alpha\) | 原始上限 | 经验幂 | 原 factorial | 固定 2/3 混合 | 计数类前缀 | 头尾 | Wald 同池回退 | Wald 平均抽数 / 语境平均 p95 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.75 | 128 | .45453/.48283 | .21596/.24189 | .19342/.21983 | .55944/.57154 | .38781/.42095 | .20894/.23603 | 117.75/122.67 |
| 2.75 | 256 | .32518/.36671 | .14059/.18064 | .11508/.15660 | .76043/.77134 | .20222/.23973 | .13108/.16387 | 201.95/237.33 |
| 2.75 | 640 | .17557/.21881 | .08142/.12617 | .07052/.11654 | .91209/.92549 | .07894/.12738 | .07989/.11103 | 345.09/534.67 |
| 2.75 | 1024 | .12288/.17063 | .06505/.11430 | .06152/.11282 | .95503/.96754 | .06403/.11183 | .07540/.09898 | 415.95/760.00 |
| 2.50 | 128 | .47421/.50954 | .19256/.22931 | .17988/.21586 | .52698/.54438 | .38364/.42844 | .18470/.22173 | 117.43/122.67 |
| 2.50 | 256 | .35464/.40595 | .12494/.17777 | .11187/.16537 | .72827/.74407 | .19933/.24977 | .11713/.15696 | 199.43/237.33 |
| 2.50 | 640 | .20609/.25974 | .07683/.13617 | .07540/.13427 | .89200/.91004 | .07925/.14172 | .08038/.11292 | 329.70/519.33 |
| 2.50 | 1024 | .14813/.20859 | .06406/.12383 | .06786/.12892 | .94045/.95838 | .06522/.12535 | .08183/.10823 | 388.08/742.67 |

- **失败归因。** 主预算下 99.76% 的序列已有三碰撞，保守前缀门只在 5.09% 选择三阶。头 16 的目标概率中，平均 .88710 落在计数超过三的类，被只选恰好三次的规则排除。观测标签运输 oracle 在 top64+尾的缺口约零。阶 1–2 理想混合误差 .17542，加阶 3 后 .03934，再限制实际碰撞可用性为 .03945。头尾法比固定混合的 TV96 高 .01085 [.00041, .02379]，自适应路由高 .00014 [−.00007, .00049]。 [oracle 拆账](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/projection_oracle/result.json)
- **同池回退。** 直接 96 输出的回退相对固定混合是 −.00551 [−.01038, +.00002]。弃权版交付 76.45%，无条件 TV .27373。回退版模拟交付 100%。高重复复核用两组各 1,024 条同源轨迹，以 \(q_A+\mathbb E[1_{T>640}(F-\delta_{Y_\infty})]\) 复用经验源的已知边际，另一半作外部参考。复核的直接 top16+尾差 −.00722 [−.01173, −.00183]，带校正差 −.00892，与原独立复算 −.00810 [−.01287, −.00274] 一致。全词表带校正差 −.00687 [−.01149, −.00135]，带符号估计平均负质量 .00135。运行时只用已抽出的数据，离线续跑用于估计失败路径。独立整数保底在相同 cap 下的回放差为 +.02670 [+.00913, +.04854]。 [同轨迹复核](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/wald640_reconcile_receipt/result.json) · [原独立复算](../../../results/local_runs/a1-integrated-empirical-audit-20261204/failed_paths_result.json) · [独立整数保底](../../../results/local_runs/a1-integrated-exact-batch-20261204/result.json)
- **风险与压力。** 用未限时精确输出 \(Y\) 耦合回退后输出 \(Y'\)，真实 TV 为 \(\tfrac12\sum_i|\Pr(F,Y=i)-\Pr(F,Y'=i)|\le\Pr(F)\)。均匀四标签、三阶、12 抽时失败率 .77248，factorial 回退的精确 TV 为零。二元 \(p=(2/3,1/3)\) 的首次重复给重标签 \(20/27\)，目标为 \(4/5\)。150 个合成压力格中 .01 证书通过 46 格，有限输出的观察 TV 通过 22 格。末 128 个样本置无效后，mix 的 TV96 增 .00772 [.00116, .01390]，Wald 回退增 .00652 [.00146, .01201]。乱序后固定规则不变，Wald 的单次配对变化不支持 IID 下的分布收益。 [风险枚举](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/finite_risk/result.json) · [乱序与截断](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/prefix_stress_fixed/result.json)
- **参考分辨率。** 发现半池固定类别，验证半池用同时二项区间和未见标签幂质量界。12 个合成校准格的最小覆盖 .99479。对「经验分数幂 vs 经验 2/3 混合」的单折 95% 区间，96 个旧评估折在 512、2,048、8,192、32,768 原始参考抽数每半的中位半宽约 .01984、.01984、.01984、.01983。0/96 可证超过 .01 或 .03，10/96 排除超过 .01，88/96 排除超过 .03。按当前频率外推，在最多约 210 万有效参考抽内，77/96 折预计能达到 .01 半宽，96/96 能达到 .03。新方法对的精度须在新 dev 重估。 [逐折区间及外推](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/reference_intervals/result.json)

[碰撞概率、最优值与回放图](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/figures/frontier_curves.png) · [风险与抽数尾部图](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/figures/fallback_pressure.png)

## 3. 真机放行和首发协议

### 词级 640 抽

- **短截止从新 dev 冻结。** `.75 s` 只用于宽松保真度评估。旧纯 Wald / factorial640 的全请求 pooled p95 为 **155.24 / 61.22 ms**，语境平均 p95 为 **121.12 / 61.38 ms**。50 ms 的交付率为 **60.55% / 0%**，75 ms 则为 **77.76% / 99.98%**。旧记录重切只把迟到统计为弃权，现场回退由新协议实测。新 dev 在预设 50、75、100 ms 网格中按较慢廉价臂的 pooled p95 冻结最短可行档。网格届不到 dev p95 时会标记。三臂在短档都只使用实际已抽的前缀，预留返回时间，迟到仍计弃权。交付、prefill、pooled p95、语境平均 p95、RMST 和实际物理抽数分别落盘。 [原计时](../../../results/local_runs/a1-integrated-empirical-audit-20261204/word_recut_result.json) · [入口](calm_confirmation.py)
- **跨实验去重已通过。** G4 CPU 生成的 2 冒烟、16 开发、48 候选留出语境与旧 word frontier 开发 / 留出及 Stage3 的 252 个归档语境 ID，以及 Stage2 的 30 个归档 prompt SHA 核对，交集 **0**。清单 SHA-256 为 `07687ba5e3dea15cdfa11129ede420c3f26f950da447e4eb532fd36f7a2718df`。48 个留出、每个 96 次是候选实施规模，确认规模仍须先用新 dev 的配对精度锁定。 [历史清单](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_confirmation_history.json) · [去重回执](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_confirmation_ready/panel_dedup.json)
- 三臂为 Wald 同池回退、dev 调参的 factorial 和实际 2/3 混合，共用 640 次物理上限。短档廉价臂可在 dev 的网格内选较小目标批数。独立参考与试验随机流分开。旧评估提供的改善估计小于 .01，同一模型上仍需按新 dev 校准确认精度。 [集成放行条件](INTEGRATED_PLAN_20261204.md)

### 四 token 同预取修复

Stage2 公平性修复沿用 CALM-L/α2.75 的 2 冒烟、4 开发和 24 留出旧提示及其 tokenizer SHA。双方使用 1024 预取、128 microbatch 和同一 2 秒服务截止，计入 prefill。旧 CFTP 128 档用于诊断。在 32,768 **逻辑**原始抽数的已完成切片，Wald / CFTP 在 L2.75 为 94 / 16 次交付，各 192 次，增 +40.6 pp [28.1, 53.1]。L2.50、L2.25、XL2.75 分别增 +31.3、+9.9、+34.9 pp，四组均无不确定的截尾。三个配置的旧开发 CFTP 四档均 0/8，旧规则选 128；1024 在同 2 秒可产生约 40–43% 更多样本。同预取墙钟仍待实测。 [归档抽数](../../../results/local_runs/a1-integrated-empirical-audit-20261204/cap_recut_result.json) · [原 Stage2a 清单核对](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_confirmation_patch_ready/patch_panel.json)

09:29 UTC 在 G4 实机确认 GPU PID `260597` 是 `granite8b-math500-depth` 的 vLLM 引擎，父进程 `260427`。三次采样均为 100% GPU 利用率，占用 92,554 MiB 显存。新作业已有 708 个非空压缩分片，事件日志更新至 09:29:53 UTC。旧 `granite8b-t0.7-hard-b0` 已在 07:44 UTC 正常退出，远端保有 100 个分片。原心跳的 100 片计数来自旧目录。A100 的 09:28 UTC 心跳报告 Qwen PID `8486` 和 505 个有效分片。两项 CALM 的真实冒烟、GPU 墙钟和新短档冻结均待实测。 [G4 进程与利用率](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_g4_launch_preflight.jsonl) · [两条 G4 流水线分片](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_g4_shard_inventory.json) · [A100 回执](../../../results/local_runs/a1-a10080-guarded-20261204-xjt5hd7j/health.jsonl)

## 4. 执行矩阵与复跑

| 任务 | 状态与证据 |
|---|---|
| 1 临界碰撞 | 已证，144 格 G4 压力检验及厚头修正式。 |
| 2 同预算算法 | 前缀、头尾和回退均与强近似比较，保留同池臂。 |
| 3 独立半池 | 16/48 旧语境交叉参考、四预算、双指数齐。新语境已去重。 |
| 4 数学正确率 | 按更正取消。更正前启动的旧 CPU 进程核查时已结束，结果保留原处。 |
| 5 风险 | 48 个精确格、150 个压力格和逐标签风险回执齐。 |
| 6 最小反例 | 条件化、早停、厚头、近整数和预算反例已证。 |
| 7 机理与主张 | 保留理论和四 token 同抽数优势，词级实时待确认。 |
| 8 可达证书 | 24 个终点格、40 个流格及 10 个交叉复核格齐。 |
| 9 长尾搜索 | 7,200 个参数格和独立复算谱齐。 |
| 10 参考分辨率 | 480 个折/参考规模数据行和 12 个覆盖率格齐。 |
| 11 跨来源盲路由 | CALM 内路由与压力齐。现有 Stage2/Stage3 缺同目标独立 IID 分半池，跨来源未确认。 |
| 12 方法对 oracle | 可观察运输、阶数权重和实际输出形状已拆账。 |
| 13 裁决 | 投稿主张、同权限基线与复跑入口已落盘。 |

G4 CPU 以 `nice=15`、单线程 BLAS 运行。终点 LP `275281`、流 LP `276327`、参考区间 `277801`、CALM 回放 `276915`、同池复算 `284836` 分别耗时 3.249、.990、6.251、105.315、47.173 秒。两次复算启动曾因常量导入和普通字典缺失键退出，错误日志仍可读。修正后的第三次完整输出 SHA-256 为 `1132560fbf2e1e12073fdd76e586baa7de7f9cc8c90d253a3908910dc6681679`。乱序的首稿因类别插入顺序错误被替代。 [逐任务 PID、CPU、命令和 UTC](../../../results/local_runs/a1-critical-frontier-20261204-y4ag2myo/runs.jsonl)

从仓库根目录回读已有小回执。

```sh
RUN="$PWD/results/local_runs/a1-critical-frontier-20261204-y4ag2myo"
COLAB_PY="$HOME/.local/share/uv/tools/google-colab-cli/bin/python"
"$COLAB_PY" -B "$RUN/follow_control.py" collect g4 \
  terminal_lp flow_lp verify_frontiers critical_collision finite_risk long_tail \
  reference_intervals projection_oracle prefix_stress_fixed wald640_reconcile_receipt
```

在 G4 同父目录复跑，使用独立输出目录和相同输入 SHA。

```sh
CPU_ROOT=/content/a1-critical-frontier-20261204-y4ag2myo
RECHECK=$(mktemp -d "$CPU_ROOT/recheck-XXXXXX")
cd "$RECHECK" && \
  env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  nice -n 15 python3 -B "$CPU_ROOT/src/wald640_reconcile_receipt.py"
```

放行后，在既有兼容卡上选一项对应的真实冒烟。合格后单独运行 `--stage dev`，确认判据和规模后再跑 `--stage holdout`。词级留出用 `--confirm-reps` 传入从 dev 冻结的每语境重复数，必要时用 `--ref-draws` 传入冻结的独立参考规模。这两个数字将在首个留出样本前落盘。入口和固定源码与校验后的清单一起放在私有目录。

```sh
"$CALM_PY" -B "$ENTRY" --source "$PINNED_WORKTREE" \
  --out "$WORD_RUN" --history "$WORD_HISTORY" --profile word640 --stage smoke

"$CALM_PY" -B "$ENTRY" --source "$PINNED_WORKTREE" \
  --out "$PATCH_RUN" --profile patch1024 --stage smoke
```

`WORD_RUN` 预置 `fresh_panel.json` 与 `panel_dedup.json`，`PATCH_RUN` 预置 `patch_panel.json`。用原 `contexts.json` 和 `stage2a_calm_l_a275.zip` 重建后者时，调用同一入口的 `--profile patch1024 --stage panel --patch-contexts` 和 `--patch-archive`。已有验证限于 CPU 合成接口和真实归档清单。
