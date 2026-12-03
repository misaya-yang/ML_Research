# A1 开发题串行采集入口

**执行方现在可以给任意已批准的 development ID 清单采集同一条 32 抽回答带。** 每道题逐一提交固定索引 0–31，每次只有一个原始请求。随后四种策略在本机共用这些输出、token 和时钟。准备工作只运行了合成生成器，实际 A100 端到端运行、题数和预算仍待阶段批准。[执行入口](serial.py) · [合成验收](synthetic_acceptance/qa.json)

## 生成清单和公开包

在本目录运行下列命令。第一行仅重建上次建议的候选清单。原公开面板每片四题，10–15 号片对应 development 的 Python 切片 `[40:64]`。这 24 个 ID 与旧 Mistral pilot、reserve 的交集均为零。也可以把批准的任意数量、任意顺序的 development ID 写成 JSON 字符串数组，传给 `pack --ids`。入口拒绝空表、重复、未知或 reserve ID。包中只有选中题目的公开题面、采样配置和代码。[示例清单](example/development-shards-10-15.json) · [已打好的示例包](example/a1-65b81658a657aebea78e66fff595f61f041c85756d515ab0868e6f004f548068.zip) · [离线计划回执](example/offline-plan.json)

```sh
python3 -B serial.py select --shard 10 --count 6 --out example/development-shards-10-15.json
bundle=$(python3 -B serial.py pack --ids example/development-shards-10-15.json --out example)
python3 -B serial.py plan --bundle "$bundle"
```

原公开包 SHA-256 为 `72b4f15325381d22e23d5d3096e58f2aa1f7dae12da90554825c7985431fb797`。入口逐字节复用其中的 `pool.make_generator`、`pool.seed_for`、`boxed.last_boxed` 及回放算法。模型是 Mistral-7B-Instruct-v0.3，权重提交 `c170c708c41dac9275d15a8fff4eca08d52bab71`，BF16、温度 1、top-p 1、最多 4,096 个新 token，沿用原生 chat template 与 boxed 后缀。采集使用实际执行版的研究命名空间 `timing/{pid}/0`、热身命名空间 `warm/{pid}` 和原种子函数。研究调用的采样设置、索引和种子固定；vLLM 与设备的实际输出以本次内容哈希为准。[原采样器](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/pool.py) · [原计时工作进程](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/ready_worker.py)

## 批准后交给已分配的 A100

先固定 ID、预算和工作站状态目录。以下示例沿用已分配会话名 `a1-math`。执行方从原 checkout 的已校验 `ready.py` 调用现有分配查询和原 VM 环境启动代码，再用官方 `colab upload`、`colab exec`、`colab download`。只有 `run` 发起远端工作，`fetch` 只取回已发布文件。每完整一题下载并校验 SHA，所有请求也逐条同步写入当前 VM 的日志。程序不负责新租 VM 或结束租期。[原 Colab 入口](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/a1_colab/ready.py) · [新工作进程](serial_tape.py)

```sh
# 以下命令留待用户批准后，由执行方在同一 shell 运行。
state="$PWD/approved-serial-run"
python3 -B serial.py run --session a1-math --state "$state" --bundle "$bundle"
python3 -B serial.py replay --state "$state" --bundle "$bundle" --out "$state/unscored"
```

全程一次完成时，N 题需 32N 次研究请求、N 次单 token 热身、一次模型初始化。24 题示例是 **768 次研究请求，加 24 次热身**。按旧串行记录每次约 13.19 秒估计，研究请求约 2.81 A100 小时，另计环境准备、初始化、热身、I/O 与租用开销。程序分别记录请求数、token 和纳秒时钟；实付 CU 或货币以执行方账单为准。题数依据前一阶段的题级变异和约定功效决定，本工具没有设定最小题数。[上阶段方案与预算依据](../a1-timing-handoff-20261202/NEXT.md)

**续传沿用同一个工作站目录和同一台 VM。** 连接中断时，先运行 `python3 -B serial.py fetch --session a1-math --state "$state" --bundle "$bundle"`。如最终回执尚未完成且原 VM 可用，再使用同一条 `run` 命令。每个请求先持久记录意图，返回后再同步写入完整回执。两个记录之间崩溃时，该请求可能已经计费，入口报告具体 ID/索引并停止自动重试。成功写完的索引可以续传，已下载的整题会在再次初始化模型前对照远端日志。恢复后的新初始化与额外热身单独记账。同一份完整本机结果再执行 `run` 只做本机核验。VM 消失、日志扯裂或冲突时，保留已下载文件与最后一个可能计费的位置。整题下载前 VM 突然消失，工作站可能只能确定最后完整题，无法补证该题的零散请求。新状态目录代表独立的新采集。

## 本机回放与判分

`serial.raw.jsonl` 保留每条原始生成、最后一个 boxed 标签、EOS 处理后的生成 token 数、停止原因、输入 token 数、提示文本与原生 token ID 的 SHA-256、种子、生成文本 SHA-256、UTC Unix 纳秒起止、单调时钟起止和耗时。空 boxed、无 boxed 和长度截止都计一次真实调用；交付算法只接收有效非空标签。热身与初始化分别在镜像和回放汇总中列账。

`replay.json` 为每题给出单个持续前缀、逐倍重启前缀、原早停拒绝和原完整碰撞 CFTP 的条件交付概率、返回标签、按原始位置的停止质量、含截止未交付的期望研究调用数、生成 token 数及累计请求耗时。两个前缀用有理数积分私有随机性。单次会话还给出从第一条请求开始到停止的实测经过时间，其中包含请求间日志间隔；跨会话该字段记为 null。四法使用同一次物理采集，所得时间支持共用带上的停止位置比较。完整的 32 行也可直接交给独立的递归一致对照，新增对照无需再次生成。独立部署的四法端到端测速还须另行实测。[回放实现](replay.py)

需要正确交付率时，使用原工作站环境及只含获批 ID 真值的本地 JSON（对象字段为 `id`、`answer`）。先在新输出目录导出已经校验的原始带，然后用原来的评分器，再带入第二次回放。评分输入必须恰好覆盖每题的 32 个索引，标签、token 数及完成原因与原始带逐行绑定；同一道题同一标签的判分须一致。尚未评分时正确交付率留空。[原评分入口](/Users/misaya.yanghejazfs.com.au/a1_pools/scripts/score_pool.py)

```sh
# approved_gold 指向这批获批 ID 的本地真值 JSON。
"$HOME/psw_m4/.venv/bin/python" -B "$HOME/a1_pools/scripts/score_pool.py" \
  "$state/unscored/serial.raw.jsonl" "$approved_gold"
python3 -B serial.py replay --state "$state" --bundle "$bundle" \
  --scored "$state/unscored/serial.raw.scored.jsonl" --out "$state/scored"
```

## 已验证的范围

三道合成题产生 96 条不同研究索引，含无 boxed、空 boxed 与长度截止。一次模拟中断恢复后有两次初始化、四次热身，全部研究索引只调用一次。另一项模拟在第六个研究请求失去回执，第二次执行新增请求为零。192 个条件停止概率逐项与先前的独立回放函数一致；忘记一份本机题级镜像后，可以由模拟 CLI 单独取回。合成时长只验证起止与顺序。当前准备阶段实际模型调用、云连接和评分均为零，未打开 21 题的新比分或 reserve 结果。[验收原件](synthetic_acceptance/qa.json) · [原始合成带](synthetic_acceptance/synthetic_replay/serial.raw.jsonl) · [未决请求示例](synthetic_acceptance/unresolved-intent.jsonl) · [可复跑验收](test_serial.py)

```sh
python3 -B test_serial.py --out /tmp/a1-serial-qa-new
```
