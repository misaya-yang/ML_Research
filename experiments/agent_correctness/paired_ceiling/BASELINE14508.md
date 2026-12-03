# 14508 的现有基线在开分前已经找到了什么

**通用主动 Pi 在第一次取证时就指出 C 写出小写指数，Astra 在自检终票里也单独点出了这个缺陷。** 因此，14508 可以解释历史 CodeMonkeys 为什么交错；它不能支持“新方法率先发现了强对照遗漏的证据”。

| 开分前的记录 | 证据和实际决定 |
|---|---|
| 主动 Pi，12:11:57 UTC 两臂封票 | 取证笔记列出了 C 的 `1.23456789e-10` 和其他补丁的大写形式，引用按字节对上旧探针输出的 134–153 行。终票再次指出 C 的小写问题，交 A。[笔记与终票](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-selector-20261202/astropy__astropy-14508/active/locked.json) |
| 自由 Pi，同一盲锁 | 终票指出候选的指数规范化有差别，主要理由是题面数值和 B 的精度，交 A。该臂第一步按协议只交证据摘录。[自由终票](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-selector-20261202/astropy__astropy-14508/free/locked.json) |
| Astra，12:12:56 UTC 初判、12:14:43 UTC 自检 | 初判交 A，提到应保留大写指数规范。复核同样交 A，明确记录五个退出码打平、C 留下小写指数。两次把握均为 0.79。[初判票](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-astra-20261202/direct.json) · [自检票](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-astra-20261202/self-check.json) |

总盲锁于 12:16:20 UTC 记录作者评分尚未取得，12:17:30 UTC 的评分回执引用该锁的 SHA-256。已沿评分回执、总盲锁、两臂盲锁及各张实际选票逐项复算散列。官方通过 A、B、D、E，历史交 C。后来运行冻结的严格写出语法加强了对 C 的归因；从现有记录无法得知拿掉这条证据后各读者是否会改票。[总盲锁](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-cohort-20261202/PRE_GRADE_LOCK.json) · [作者评分回执](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-cohort-20261202/official-score-receipt.json) · [可执行语法复核](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-agent-acceptable-sets-20261202/CASE14508.md)

研究继续以“池中有正确候选，强对照实际交错”作为可恢复错选。出现这种错选后，再查开分前是否找到适用证据、是否将其用于选择。旧四题在这一主量上仍是 0/4。[配对判据](README.md)
