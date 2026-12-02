# 固定候选的共享错误解释

**四个在开分前锁定的新候选池中，自由查证、通用主动查证、强模型直接判读和机械规则均选对 2/4，已达到池内上限；主动查证的净翻转为 0/4。** 历史 Agent 错了三题，其中两题的候选全错，唯一有正确候选的一题由所有现代对照修回。20 个完整补丁的评分已按全文独立连接。现有证据支持具体错因，尚未测出超越强选择器的正确率收益。[前瞻入组与原件](../../results/local_runs/agent-prospective-cohort-20261202/REPORT.md)（仅本机） · [独立盲选](../../results/shared_assumption/paired_scores.json) · [下一实验的样本框与判据](../../results/local_runs/icml-goal-20261202/NEXT_AGENT.md)（仅本机）

在此前两条已定位的错选轨迹中，执行题时仓库条件修回 2/2，自由 pi 看到相同观测表修回 1/2，普通版本空间过滤也修回 2/2。这两个条件由研究者在定位失败后找到。可继续研究的问题是机器怎样在未知答案时，自行找到并执行适用的条件。单独增加“质疑共享假设”的提示未改善选择。[历史轨迹](failures/REPORT.md) · [逐补丁计分](../../results/shared_assumption/pi_scores.json)

| 同一组真实补丁，按原作者评测计分 | Astropy 13236 | Astropy 13453 | 合计 |
|---|---|---|---:|
| 历史 CodeMonkeys 多轮自测后提交 | 错 | 错 | 0/2 |
| pi + Qwen3.8-Flash 自由查证 / 质疑共享假设 / 通用主动验证提示 | 三臂都错 | 三臂都错 | 各 0/2 |
| 两次推理，自由提取引文 / 候选盲提取原件，再选择 | 两臂都错 | 两臂都错 | 各 0/2 |
| 自由 pi 读取已算出的公开观测表 | C，错 | C，对 | 1/2 |
| 机械执行对应条件，普通版本空间过滤 | A，对 | C、E 存活，按预定顺序交付 C，对 | 2/2 |

**13236 决定于发布阶段。** 旧测试要求过渡期告警，淘汰了唯一通过 benchmark 的补丁。冻结提交的发布索引指向 5.2，而原题要求在 5.2 删除旧转换。两位独立 Astra Max 读者拿到相同材料后都从原编号 0 改选 1（表中重新编号为 A）。Qwen 即使看到完整观测表仍服从旧探针。反事实地将索引换成 5.1 后，约束留下四项，无法确定唯一答案。[冻结发布索引](https://github.com/astropy/astropy/blob/6ed769d58d89380ebaa1ef52b300691eefda8928/docs/whatsnew/index.rst#L14) · [同表 pi 回执](../../results/local_runs/shared-assumption-root-20261202/pi_witness_13236/agent_locked.json)（仅本机） · [反事实与存活集合](../../results/local_runs/shared-assumption-root-20261202/pi_release_control_13236/locked.json)（仅本机）

**13453 决定于格式参数的输入类型。** 历史自测只传入 callable，基线仓库的文档和测试还接受字符串。五个补丁执行原 HTML 写出路径，用轻量适配层观察标量单元格。传入合法的 \(\texttt{'%02d'}\) 后，A、B、D 将字符串当函数调用，C、E 都写出 01、02。改用等价函数时五项都通过。该检查只排除三项。自由 pi 看到同一张实测表也选对；只接收正确引文时仍选错 B。[题时文档](https://github.com/astropy/astropy/blob/19cc80471739bcb67b7e8099246b391c355023ee/docs/io/ascii/write.rst#L148) · [逐补丁 CPU 回执与适配边界](../../results/local_runs/shared-assumption-root-20261202/public_formats_13453/receipt.json)（仅本机） · [同表自由 pi](../../results/local_runs/shared-assumption-root-20261202/pi_witness_13453_free/locked.json)（仅本机）

**生成覆盖率。** 前两题来自按字典序查看的前八个 Astropy 池，三个全对、三个全错、两个混合。随后先锁定下一目录 14182，再拿四个原补丁运行两步对照。两臂都选 B，封存后查作者评分，四个候选全部失败。它没有可恢复的选择错误。TestGRAD 四候选的公开表给出 500 题中池内有解 435、已选对 421，79 道错题里 65 道缺解，14 道才有重选空间。[筛选记录](../../results/local_runs/shared-assumption-failures-20261202/screen.json)（仅本机） · [新开发题封存包](../../results/local_runs/shared-assumption-root-20261202/pi_next_dev/reader-manifest.json)（仅本机） · [TestGRAD 表 3](https://arxiv.org/html/2610.10242v1#Sx5.T3)

**数学交付。** 固定两个候选，已知自检方向的前两阶矩。只知外源平均正确率、允许其任意跟随自检时，联合最坏准确率精确等于较好的单源。当外源在不同自检共识强度下保持同样可靠时，给出了严格改善的充要参数区间与达界选择器。一个精确例子的最坏正确率从 13/16 升到 7/8。另一个构造让外源复制自检，外源平均仍对 75%，联合决策最多也只对 75%。独立线性规划从原始观测核对了 12 组参数。这些是数学值，三道任务不足以估计真实 Agent 的校准矩。[定理、证明和预测](THEOREM.md) · [独立验算](theory_branch/EXTERNAL_CHECK.md) · [数值回执](../../results/shared_assumption/moment_lp.json)

对部署时可见的任务分层，若各来源只有层内可靠度区间和整体均值，仍可解出查询前选源的紧保证。两个来源对应四个显式规则，三个来源时随机单选与固定分层单选可以严格分离。真实四题尚不足以估计这些可靠度。[分层定理、程序与先例](../../results/shared_assumption/strata/AGENT_STRATA.md)

**研究决定。** 撤下相对经典主动验证的普遍优势。保留条件定理和可复核案例。下一阶段应检验机器自己提出的契约条件，在固定池里产生的净正确翻转能否超过同材料的通用主动验证和直接契约判读。研究者指定两个谓词的 2/2 仅用于判明瓶颈。阶段 C 的候选协议、反向错例和功效口径已写入简报。[研究简报](STUDY.md) · [近邻原论文与实现](prior/PRIOR.md) · [复现入口](REPRODUCE.md)
