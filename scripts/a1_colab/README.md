# A1 Colab 实验入口

真实 A100 已完成固定 2 题 × 2 次的模型生成与原评分器联通检查，后续按固定 **24 道开发题 × 每题 64 个样本** 分片。云端新采 Mistral‑7B‑Instruct‑v0.3 BF16，检验不同模型家族的自由推理是否能补足既有 Qwen 答案分布。原 M4 的 Qwen2.5‑1.5B 及 Qwen2.5‑7B‑Instruct‑4bit 只读复用。第二项独立实验直接计时三种单源精确锐化算法。首个全长 4 题分片已完成，256 条均自然结束；原操作者已接续第 1 号后续分片。[首分片回执](../../results/local_runs/a1-colab-ready-goal-20261202/completed-first-pilot.json)[公开包](../../results/local_runs/a1-colab-prep-20261202/a1-colab.zip) · [CPU 验收](../../results/local_runs/a1-colab-prep-20261202/cpu-qa.json) · [三法 CPU 验收](../../results/local_runs/a1-colab-prep-20261202/live-cpu-qa.json)

## 申请 GPU 会话

两条入口的启动命令、轮转顺序、日志和耗时见 [Colab GPU 申请脚本](GPU_CLAIM.md)。

## 已分配 GPU 的统一入口

从仓库根目录运行以下命令。默认会话为 `a1-math`；另一个已经分配的研究会话可用 `--session NAME` 指定。`status` 仅查分配，输出硬件和忙闲标记。生成前检查唯一匹配的空闲 GPU，识别到忙会话时会退出。GPU 按实际 BF16 运算、可用显存和固定权重预算验收，可使用兼容的 A100、H100、G4 或 L4。首次 L4 smoke 的系统 venv 初始化失败已在新入口修复；真实 A100 已完成模型加载和生成。[实际运行回执](../../results/local_runs/a1-colab-ready-goal-20261202/actual-smoke-and-pilot.json)

```sh
python3 -B experiments/a1_colab/ready.py status
python3 -B experiments/a1_colab/ready.py pilot --shard 1 --dry-run
```

若第 0 分片已有操作者，等它完成并按研究决议选择接续范围。获准运行第 1 个后续分片时，去掉 `--dry-run`。启动、恢复和下载都用同一命令；结果写到 `results/local_runs/a1-colab-ready-goal-20261202/runs/`。完整 raw 可以用 `--import-raw PATH --output NEW_PATH` 本地验证并导入，已经完成的真实 smoke 已如此入库。一次调用最多四道题，`--count` 显式增加分片数。评分和分析使用下文同一套 `score_pool.py`、`analyze.py` 和 `cost.py`，分析必须传入与生成相同的 `--shard` 和 `--count`。

每个完成块立即按 SHA-256 镜像回工作站。挂载 Drive 可额外保存一份；未挂载时直接在 VM 工作，恢复至新 VM 只传本地已确认的块哈希。服务器返回码和末尾完成标志都通过后才交付整个分片。新入口使用 uv 构建独立环境，能复用当前 A100 上已经核验版本的环境。无需在别人正在执行的会话旁再启动 smoke。[恢复、环境和三种批宽的 CPU 对照](../../results/local_runs/a1-colab-ready-goal-20261202/cpu-check.json)

同卡、同提交批宽的实际计时命令为 `python3 -B experiments/a1_colab/ready.py live-smoke --width 4`。每种方法分别向同一个 vLLM 一次提交 4 条独立提议；最后一批尚未使用的完整生成同样计费。方法使用同题、同提议序号的种子；每个提交批次记录宽度、耗时、实际生成的 token 数以及消费/剩余数。这里测单次目标输出的等待时间。每次提交 B 条；逐解码步的设备活跃数取决于调度和提前结束。通用字段 `calls/generated_tokens` 均按真实整批计费，`logical_draws` 单列已消费数。并行服务多个独立请求时的吞吐需另外测量。可选提交宽度为 1、4、8，宽度 1 为串行。live-smoke 在每种方法的原始上限 12 次上向上取整到整批；B=4 最多 36 次正式生成 + 4 次 1-token 热身，B=8 最多 48 + 8。live-pilot 每种方法每题每重复的上限 32，三题三重复、三种方法最多 864 次正式生成 + 3B 次热身。单独报告未返回和所有消耗。

## 首版安装和兼容入口

Google 官方稳定版 0.8.0 已装到 `~/.local/bin/colab`。新登录 zsh 实测 `colab version` 和 `colab --help` 成功。官方安装命令是 `uv tool install google-colab-cli`，重现本次版本用 `uv tool install google-colab-cli==0.8.0`。首版安装时本机尚未授权；后续已用默认 OAuth 成功读取真实 A100 分配。如新机器未授权，首次运行 `colab sessions`，在终端给出的 Google 页面选择准备用于 Colab 的账号，将授权码粘回自己的终端。它显示账号的活动会话。Drive 挂载会单独要求授权。`colab auth` 用于 VM 访问 GCP 服务。[Google 发布说明](https://developers.googleblog.com/en/introducing-the-google-colab-cli/) · [官方 v0.8.0](https://pypi.org/project/google-colab-cli/0.8.0/) · [安装及登录状态回执](../../results/local_runs/a1-colab-prep-20261202/cli.json)

在仓库根目录运行。第一段是纯本地计划，可以随时复核。

```sh
app=experiments/a1_colab
prep=results/local_runs/a1-colab-prep-20261202
run=results/local_runs/a1-colab-first-rental
python3 -B "$app/cloud.py" smoke --session a1-math --bundle "$prep/a1-colab.zip" --output "$run/smoke.raw.jsonl" --dry-run
```

租机后，把 `a1-math` 换成自己的已租会话名。如果从本机新租，显式分配命令为 `colab new -s a1-math --gpu A100`。挂载 Drive 后，一条命令完成公开包上传、临时依赖安装、BF16 显存检查、smoke 生成、结果下载及 ID/样本数校验。所有 `colab exec` 均关闭默认 30 秒空闲输出超时。

```sh
colab drivemount -s a1-math /content/drive
python3 -B "$app/cloud.py" smoke --session a1-math --bundle "$prep/a1-colab.zip" --output "$run/smoke.raw.jsonl"
"$HOME/psw_m4/.venv/bin/python" -B "$HOME/a1_pools/scripts/score_pool.py" "$run/smoke.raw.jsonl" "$HOME/a1_pools/data/math500.json"
```

smoke 每样本最多 128 个生成 token，检查传输、原始字段及评分器；数学质量使用完整的 4,096 token 预算。每个正式题单元包含完整 64 抽。若决定运行开发层，以下命令生成固定的 24 个 ID、用 M4 原评分器评分、读取准确率和成本。第一个分片可用 `--count 1` 完成 4 题，随后 `--count 6` 会复用已完成块。每个本地下载/分析指定新输出名。

```sh
python3 -B "$app/cloud.py" pilot --count 6 --session a1-math --bundle "$prep/a1-colab.zip" --output "$run/pilot.raw.jsonl"
"$HOME/psw_m4/.venv/bin/python" -B "$HOME/a1_pools/scripts/score_pool.py" "$run/pilot.raw.jsonl" "$HOME/a1_pools/data/math500.json"
py="$HOME/miniconda3/envs/aidemo/bin/python"
"$py" -B "$app/analyze.py" --stage pilot --count 6 --reference "$HOME/a1_pools/pools/qwen2.5-1.5b-instruct/math500.scored.jsonl" --new "$run/pilot.raw.scored.jsonl" --output "$run/pilot-accuracy"
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "$py" -B "$app/cost.py" "$run/pilot-accuracy/law_counts.json" "$run/pilot-cost"
```

有完整、已评分的 M4 7B 池时，把 `--reference` 指向该池，并使用新的分析目录；两源必须恰好覆盖指定每题的 `0..63`。入口拒绝缺题、重复与额外索引。成本程序复用原完整 collision-map CFTP 和原前缀留出积分，只在本机 CPU 上运行。完成所选实验、确认下载后运行 `colab stop -s a1-math` 释放租用实例。

## 可选的真实时间对照

```sh
python3 -B "$app/cloud.py" live-smoke --session a1-math --bundle "$prep/a1-colab.zip" --output "$run/live-smoke.json"
```

一题，$k=8$。每个方法直接调用同一个 Mistral 模型逐条生成，有效答案按原 scorer 的 `last_boxed` 抽取。早停拒绝、连续碰撞映射 CFTP、调用原 `sample_power_attempt` 的逐前缀 dyadic 方法共享逐次原生种子，独立抽样器种子另记。各法最多 12 次完整生成，加一次独立的 1-token 热身，总上限 37 次。可选 `live-pilot` 固定前三题、每题三重复，方法顺序循环轮换；每个方法和重复最多 32 次，含三次热身最多 867 次。初始化、热身、返回/截尾、生成次数、生成 token、耗时及可核对输出哈希分别记录。无 boxed 的生成照常计费。只把完成率和有限预算成本作为截尾读出；若很多方法用尽预算，不能把上限当作平均完成时间。Drive 保留每次独立试验目录和逐法回执，断开的计时试验单列。

## 选择与验收

- **切分。** 全部 500 道公开题的问题和答案已与本机旧数据逐项匹配。成本开发 48 题、旧短提示 12 题和两位数面板 128 题有重叠，去重 171 题均在开发侧。按固定题号哈希补足 250 道开发，另 250 道列入 reserve。24 题 pilot 取自开发侧剩余 79 题。此前完整 Qwen 1.5B 池的汇总已公开，reserve 的前瞻性限于新 Mistral 结果和新比较；正式确认须先冻结方法、预算及精度。AIME60 保留作后续单独的 256 抽/题实验。[固定 ID](panel.json) · [公开数据版本](https://huggingface.co/datasets/HuggingFaceH4/MATH-500/tree/6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be)
- **采样与恢复。** GPU 运行配置为 vLLM 0.12.0、Transformers 4.57.3、该包要求的 Torch 2.9.0。固定模型修订、原 M4 用户指令后缀、各模型原生 chat 模板、温度 1、top-p 1、关闭 top-k 和重复惩罚。候选 ID 顺序和每个样本的种子在调度前确定；完整收齐后计分。推理按同题八条并行并复用提示缓存。Drive 的 `MyDrive/a1-colab-mistral-v1` 中每个完成块以内容哈希和 UUID 独立保存；恢复时同内容去重，不同结果报冲突并同时保留。多机分配互斥分片。重新连接或重新租机后，重新挂载同一 Drive，使用相同软件包和原 ID 范围即可继续。显存预检使用官方权重体积 14,496,047,104 字节及 vLLM 的 90% 预留，真实 KV 容量在 smoke 检查。[模型修订](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71) · [vLLM 批量 generate 与逐请求参数](https://docs.vllm.ai/en/v0.12.0/api/vllm/entrypoints/llm/)
- **价值。** 原始末个非空 boxed 字符串决定标签，原 math-verify 0.9.0 决定数学对错。无共同答案全题计零，单列覆盖。主要读出 `pq_minus_best_degree_two` 是两源乘积与全题较强 $p^2,q^2$ 的差，`paired_same_degree95` 是题级配对区间。更严的 `pq_minus_best_fixed_single` 对比两源全部 $k=2,4,6,8$ 的最强固定单源，重抽时重新选胜者。另报原始单抽、64 抽众数、同样 4 次调用的单源/2+2 投票、配对返回和正确交付。任何 64 抽经验支持都可能遗漏真实模型的低概率答案。预定价值门槛 +2 个百分点。
- **成本与扩跑。** 固定 $k=8$，对相同新源的非空经验答案分布，比较逐题较低的完整 CFTP / 早停拒绝与前缀算法，每题 2,304 次 CFTP、每个有限积分层 3,072 次。报告原始空返回成本敏感性、截尾界及题级配对重抽。每题数值相对半宽超 3% 或有未定义 oracle 时标为未达精度。开发门槛是中位成本改善至少 1.5 倍。先用开发题估计 $D_i$ 的配对方差，按目标半宽 $h$ 计算建议样本量 $(1.96s_D/h)^2$，并用配对重抽检验 250 题是否足以区分价值门槛。样本不足时保留不确定性，再决定扩跑开发还是修改确认设计。墙钟、原始生成数和经验 oracle 次数分别汇报。

重新打包的本地命令为 `python3 -B experiments/a1_colab/prepare.py results/local_runs/a1-colab-prep-20261202/math500.public.jsonl /tmp/a1-colab-rebuilt.zip`，目标路径须未占用。上传包只含已列出的运行脚本、纯算法、依赖清单、ID 设置及公开题面。评分、答案、旧轨迹和凭据留在本机。
