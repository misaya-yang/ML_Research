# 固定候选的 Pi 选择器

Pi 1.7.0 的源码固定到 `cf8c2dc0fd0e23303cdd435ab603a97f6edf2daf`。准备脚本从本地 Pi 仓库导出这个版本，在新目录中安装上游 lockfile 中 CLI 所需的生产依赖，并按该版本的 SHA-256 获取公开模型目录。运行使用专门的 Pi 配置目录、空会话和固定的阿里云新加坡兼容端点，模型为 `qwen3.8-flash`。调用进程需要继承 `ICML_AGENT_API_KEY`。

在研究仓库根目录执行以下命令。现有运行已备好 `runtime`，复现准备步骤时使用新的运行目录。

```sh
run=results/local_runs/shared-assumption-agent-harness-20261202
reader=results/local_runs/shared-assumption-agent-case-20261202/reader
pi_source=$HOME/misaya_project/Agent_projects/pi
sh experiments/shared_assumption/agent_runs/prepare_pi.sh "$pi_source" "$run/runtime"
```

每臂使用一个新输出目录。单次判读按相同顺序将公开包中的全部文件送入上下文，关闭工具、缓存预热、压缩与重试。

```sh
python3 -B experiments/shared_assumption/agent_runs/run_pi.py \
  "$run/runtime" "$reader" experiments/shared_assumption/agent_case/free.txt \
  "$run/free-inline" --mode inline --max-output-tokens 1024
python3 -B experiments/shared_assumption/agent_runs/run_pi.py \
  "$run/runtime" "$reader" experiments/shared_assumption/agent_case/directed.txt \
  "$run/directed-inline" --mode inline --max-output-tokens 1024
```

主动查阅模式使用 `--mode read --max-turns 8`。模型先收到题面指令和文件目录，唯一工具 `read_material` 调用 Pi 原生文件读取实现，可以读取整个文本或指定行段。适配器将已声明可见的普通文件复制到临时目录，拒绝目录外路径与符号链接越界。上限计入作最终选择的回复。若在末轮还要求使用工具，按未完成记录。

每个输出目录包含实际发送的用户输入 `prompt.txt`、文件哈希和模型参数 `input.json`、Pi 原始事件流 `events.jsonl`、诊断 `stderr.txt`，以及末轮原文、使用量、工具调用次数和停止原因 `result.json`。用 `tool_execution_start` 与 `tool_execution_end` 的 `toolCallId` 可核对每一次查阅。费用以服务商账单为准。
