# A* 新卡长程包（不再重复旧卡实验）

> 实验更新：[A100 实测与结论边界](A100_RESULTS_20261203.md)。以下是原启动计划；其中关于运行前状态的描述是历史快照。

## 先看三个问题

1. **要达到给定误差，到底要抽多少次？** 双层已知形状下有硬预算紧界；三层即使谱公开，也有误差门槛迫使线性成本。见 [理论结论](PAPER_DECISION.md)。
2. **抽得更精确能不能多补对词？** CALM 新实验按 750 ms 正确交付评估，必须赢简单词频/经验幂对照；这不是旧卡的 chunk 计时。见 [CALM 实验](calm_quality/README.md)。
3. **昂贵模型什么时候值得叫？** ANLI 先看同成本下净救回，过开发门才跑留出集。见 [决策实验](decisions/README.md)。

这里已放好计划、证明和脚本；目前只有 CPU 验收，没有新卡实机结果。

这是第二张卡的独立任务。**旧的 A2 ZIP 不是本实验的启动包。** 本目录是 M4 Max 上 Claude 工作区的本地副本；不碰 \`a1-math\`、其 PoE/整数幂、Qwen 双视角或旧四臂。新卡只拿新证据：真实 CALM 补全和新的选择/升级任务。CPU 证明不吃 GPU。

## 拿到专用卡后

\`\`\`bash
cd ~/paper_project/ICML_2027/Claude_worksapce/A_STAR_Long
# GPU 会话由所有者创建 / 选择；以下命令不抢卡。
python3 launch_colab.py --session astar-newcard-a100-1203 --run-id astar-long-v1 --release-on-terminal
\`\`\`

实际运行时替换会话名（必须属于 \`astar-newcard-*\`）。Colab CLI 可以选 A100 或 G4；不要混用计时。入口会拒绝旧会话名、查有无活跃 GPU 进程、挂载私有 Drive、上传校验 ZIP、安装依赖和按本包锁定版本下载权重。驱动与模型初始化如失败即明确退出/转独立任务，不把故障记成超时。只在验证有本轮 Drive 终态汇总后才释放专用会话，不关旧卡。没有 idle 保活循环。断线后用同一个 run-id，且同样的卡型和依赖恢复；不同卡分别独立计时。不要从两台 VM 同时写同一 run-id 的同卡目录。

如果不用 CLI：把新 ZIP 放到已选择专用 GPU 的 Colab，挂载自己的 Drive。假设 ZIP 文件名如下：

\`\`\`python
from google.colab import drive
drive.mount('/content/drive')
\`\`\`
\`\`\`sh
!python -m zipfile -e /content/ICML_ASTAR_Long_20261203.zip /content/astar-long
!python -u /content/astar-long/bootstrap.py --out /content/drive/MyDrive/ICML_ASTAR_Long_20261203/astar-long-v1
\`\`\`

对接烟测可加 \`--through canary\`，只运行一种加 \`--lanes calm_quality\` 或 \`--lanes decisions\`。原生 CUDA 不行时才用隔离 Py3.12 环境验证 BF16，不假设 G4 更快。原始回执进私有 Drive，不往公有仓库传模型输出。计划时间是阶段上限，整条默认同时钟 11h45m，不保证 Colab 持有机器这么久。

## 先验收正题，不排满凑活

| 阶段 | 任务 | 产出与止损 |
| --- | --- | --- |
| 0–1h | 下载并烟测两个真正不同的作业 | 首个可恢复同硬件块；两条不共用模型或题库 |
| 1–4h | 独立 dev：CALM LAMBADA 局部词补全 + ANLI 强弱模型决策 | 前者冻结强语义成本对照与粒度对照；后者检验是否有足够真实的“升级能救/也可能改坏”的机会，再决定是否解封留出 |
| 4–9h | 新 holdout，先生成质量再决策对照，两条互不等候结果 | 报按时正确交付、无条件成功、GPU 生成量、所有失败、题级配对；决策只对 dev 过门的臂计算，失败就不用跑 R3 |
| 尾段 | 审计，留出时间处理可续跑的数据 | 冷启动、token 预算和新旧卡独立；不重跑 DST 或旧卡题型。如果同样结果只需更简单策略就保留阴性结论；只有 L 在应用与抽样器两关均达标且至少剩 2.5 小时，才追加 XL 的新词补全外推（不跑旧 XL 计时任务） |

这两条轨道测的是可见影响，不借它们冒充一个新的通用算法。理论的精确/近似分界和证据如何决定主稿见 [PAPER_DECISION.md](PAPER_DECISION.md)，证明核验在 \`core/\`、\`benchmark/\`。

## 验收

\`\`\`sh
python3 -B -m unittest test_long.py
python3 -B core/check_semantic.py
python3 -B core/check_frontier_independent.py
python3 -B long_run.py --mock --out /tmp/astar-mock
\`\`\`

CPU/mock 只验证数学、预算、任务框架、续跑和记录完整性；不是 GPU 实测或真实性增益。
