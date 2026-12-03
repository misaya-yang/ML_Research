# CALM-L 词级延迟–误差曲线补测｜2026-12-03

判断论文能否从「赢过一个近似点」升为「同预算进一步提高保真」。使用一个已经确认空闲的同类型 A100；不能假设旧会话仍在线，不能打断 Neon，更不抢占仍在镜像的 stage3。只跑这一条，旧温度表、数学准确率和全 160 语境的旧实验不重跑。

## 启动
从 M4 的 `~/paper_project/ICML_2027/Claude_worksapce/A_STAR_Long/` 把 `NextCard/word_frontier.py` 加入现有 CALM-L 专用运行目录，保持同级 `calm_quality/` 后端与已锁权重。不覆盖旧 runner。已知专用 Python 为 `/content/icml_astar_newcard_py312/bin/python`（先验路径，本次先确认版本和新会话）。

```bash
cd /path/to/existing/A_STAR_Long
PY=/content/icml_astar_newcard_py312/bin/python
RUN=/content/a2_word_frontier_v1
"$PY" -u NextCard/word_frontier.py --stage dev --out "$RUN"
# dev 持久回读并冻结主对照之后才开：
"$PY" -u NextCard/word_frontier.py --stage holdout --out "$RUN"
```

## 科学口径
- 旧 4+24+160 LAMBADA 语境全排除。另锁 16 个开发与 48 个确认语境。开发每臂 24 次，确认 96 次；每一对同语境/同 seed 交错顺序，750ms 含预填充和失败。
- 同一个可见词条件分布的 2.75 次幂。Wald、CFTP+Mendo、256 词众数，对打普通经验幂与计数降偏的阶乘近似。两个近似均扫 256/384/448/512/576/640/768/1024 原始抽；闭词无效也计物理抽数。阶乘近似不是精确法，不上价值预设。
- 开发上冻结两种对照：①平均等待不多于 Wald 的最小 TV；② p95 不多于 Wald 的最小 TV。用开发固定臂别，确认报告这两个事前对照及全曲线，不在确认集事后挑软对手；若发表多个预算区间胜负则给同时置信带。
- 截尾 RMST、p95、交付、物理抽与无条件经验 TV 都来自同一批输出，p95 是按语境计算后取平均。分别看事先锁定 R1 top5 在 R2 上的概率误差。R1/R2 参考词计数分别落盘，确认每半 32,768 原始抽；实测 TV 是相对独立经验参考，并非总体 TV 的证书。若近似在同时间/交付下等价，诚实收窄；若平均赢但尾部输，就写出两个服务场景的转折点。
- 逐个语境的 gzip 原始返回、种子、原始 token patch 标记、R1/R2 计数、时间、未交付全部写入，同步每块与 SHA 到 M4，真实 read-back 后再记 VERIFIED。不要求挂 Drive。按固定预算的批次数/大小复算；不把共享随机种子叫作返回样本完全相同。
- 当前验收：M4 禁止联网访问 Colab，未触碰新旧卡。mock 回读和重启已跑通，CUDA canary 未跑，Gemini 得到明确空闲卡后，在 dev 第一块确认物理计费、0.75s 截尾与异机 SHA 回读。

## M4 先导已完成
24 张旧 A100 首 token 经验表作为假设总体，对每种预算做 512 组共同重抽，积分选择器本身的随机性。384/448/512/576/640 全部是 24/24 上阶乘权重的代理 TV 更低；512 抽中位从 .05070 到 .02771。只用于公平加固近似对手，不是模型真分布、自然词或实机时间的结论。复算入口 word_frontier_proxy.py，原始派生回执 word_frontier_proxy_receipt.json。

## 可复算的无参考分布检验
同一固定语境下，设无截止、同一 FIFO 流和同一词映射的 Wald 输出为 X，截止/原始抽数截尾均只把未交付替换成 ⊥。在 IID・无界采样严格正确、没有 fallback / fastest-finish / 丢弃已交付词的前提下，截断次分布满足 p_W(x)≤q(x)，因此 TV(p_W,q)=P_W(⊥)，目标在 ⊥ 的质量为 0。这是词加弃权的**无条件** TV。以交付为条件的 TV≤P_W(⊥)，不能宣称为 0。审计了 exp_live_same_output_wald.py、word_frontier.py 与 FIFO Oracle 的正常路径。采用闭词条件分布作为 q 的底层 p，真实每次原始抽仍计成本；忽略墙钟/抽数 cutoff 后选择与原采样器一致。模型随机生成需符合 IID oracle 假设；不以此替代数据有效性审查。契约不涵盖多步端到端条件分布。

对每个语境用独立 R1 冻结 top-5 词事件 S。从同批交付回执统计 L=P_W(S)−P_A(S)−P_W(⊥)；由 q(S)≥P_W(S)，有 TV(p_A,q)−TV(p_W,q)≥L。它不使用 R2 的词频，也不把稀疏经验 TV 当真实全分布偏差。只对开发期冻结的成本点和方向作为确认，报告名义一侧配对语境下端；多个主对照预分配 alpha，例如 0.025/对照。使用 frontier_event_bound.py --blocks <holdout 目录> --arm <事先冻结的臂> --alpha 0.025；原始文件 SHA 先验，不直接改已冻结的生成脚本。

旧 24 语境独立 R1 top-5 事后分析（frontier_event_old_receipt.json）：相对于普通 empirical-1024，平均真实 TV 优势下界估计 **10.90pp**，配对语境 bootstrap 名义一侧 95% 下端 **7.16pp**；Wald 弃权 2/3072。对词众数的下界点估计 1.66pp，一侧下端 −0.26pp，未站住。说明已测强近似点的优势不只是 R2 噪声，但不外推到 400–640 抽或阶乘近似。不得解释为 p95 占优。
