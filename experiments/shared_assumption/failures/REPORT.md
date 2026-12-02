# 真实固定候选的两次自检误选

CodeMonkeys 在两道 Astropy 题上都拿到了通过 SWE-bench 的补丁，又在三轮自测后选了另一份。一次先认定仓库仍在 5.1 过渡期，一次只用函数格式器测试也允许字符串的接口。两次都有解题当时可以查询的材料。原记录能定位承载错误假设的检查，也显示单纯重读题意或补一条已有测试就可能纠正选择。

| 真实候选池 | 依呈现顺序通过 harness 的编号，从 0 计 | 历史提交 | 直接证据 |
|---|---|---|---|
| Astropy 13236，五项跨系统候选 | 1 | 0 | 最终自测只把 1 判失败 |
| Astropy 13453，五项跨系统候选 | 0、4 | 3 | 三轮候选退出码分别全 1、全 2、全 2，最终依据包括有无警告 |
| Astropy 13033，四项跨系统候选 | 无 | 任何选择均失败 | `09_solution_ensemble.json` 中四个不同补丁的标签全为假 |

候选来自作者的 *Barrel of Monkeys*。它合并 CodeMonkeys 已选补丁和四个公开 SWE-bench 系统的提交，相同补丁会去重。论文报告主评议模型为 Claude 3.5 Sonnet 20241022。评分取作者记录的 SWE-bench harness/上榜系统成绩，以补丁全文连接，避免把评分字典的次序当成呈现次序。此次只读历史结果。作者提交的 PR 后来关闭。按归档字典序读首八个 Astropy 任务的候选标签，其中两题有对有错，才读其完整评议。选样用于定位失败，不能估计发生率。[论文 §2.3.1](https://arxiv.org/html/2501.14723v1#S2.SS3.SSS1) · [作者提交](https://github.com/SWE-bench/experiments/pull/171) · [归档取分代码](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/codemonkeys/trajectory_data/correctness.py#L26)

### 13236 · 警告属于哪个版本

- **选择之前。** 原题建议在 5.1 有合适修复窗口时先加 `FutureWarning`，在 5.2 删除 `NdarrayMixin` 自动转换。提示包含原题、`astropy/table/table.py`、五个补丁和示例测试。脚本能读安装好的仓库。基线的发布说明把 5.2 列为当前条目，把 5.1 列为已有版本，支持直接删除。没有发现评议者读取这两份说明的记录。它们提供版本线索，维护者最终接受的改动及隐藏测试仅用于事后核验。[版本索引 L14–L16](https://github.com/astropy/astropy/blob/6ed769d58d89380ebaa1ef52b300691eefda8928/docs/whatsnew/index.rst#L14-L16) · [5.2 发布说明 L10–L11](https://github.com/astropy/astropy/blob/6ed769d58d89380ebaa1ef52b300691eefda8928/docs/whatsnew/5.2.rst#L10-L11)
- **实际决定。** `messages[2]` 的第一份脚本容许直接变更与先警告两种结果，候选全返回 0。`messages[4]` 把先警告并暂时保留旧类型列为要求。第二轮 0、2、3、4 发出的警告栈位置未合自拟标准，1 没发警告，五项全返回 2。第三轮仍要求 `NdarrayMixin` 并检查警告数，得到 `[0,2,0,0,0]`。`messages[8]` 按警告文字选择 0。编号 1 正是删除转换的补丁。同一份通过补丁在 CodeMonkeys 自身三候选的另一条轨迹里已经获选，可见结果也取决于候选构成。[五候选决策](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13236/10_selection_state_machine_with_ensembled_solutions/0.json) · [五候选评分](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13236/09_solution_ensemble.json)

### 13453 · `formats` 接受哪两类值

- **选择之前。** 报题者用 lambda 演示 HTML 写表忽略 `formats`，并指向能正确处理同一参数的 CSV/RST。基线文档同时给出字符串和 callable。既有测试用整数 `2` 和 `'%02d'`，期望 `02`。这份文档和测试可由脚本读取，提示中内嵌的源文件只有 `astropy/io/ascii/html.py`。[基线文档 L148–L156](https://github.com/astropy/astropy/blob/19cc80471739bcb67b7e8099246b391c355023ee/docs/io/ascii/write.rst#L148-L156) · [既有测试 L875–L880](https://github.com/astropy/astropy/blob/19cc80471739bcb67b7e8099246b391c355023ee/astropy/io/ascii/tests/test_write.py#L875-L880)
- **实际决定。** 首轮测试构表时报列数错误，五个补丁都退出 1。后两轮评议者修复脚本，验证基础数值、NaN、空值、多维列，传给 `formats` 的仍全是 callable。最后 `messages[8]` 认为五者都修复基本问题，把 3 没出现 `MaskedConstant` 警告和改动简洁列为择优理由，并声称只有 3 没有此警告。末轮 `messages[7]` 里 1、3 均无该警告，0、2、4 有，它还误读了已拿到的标准输出。三轮中每一轮的整体退出码都无法区分候选，但标准输出确有差别。隐去评分也能反驳 3 的标量分支，`str(format_func(x))` 在 `format_func='%02d'`、`x=2` 时抛出 `TypeError`。离线入口复算了这一表达式；其余四个补丁在该输入的端到端输出未复跑。事后新增的官方用例也用了字符串，其字面量并未用于构造这个反例。[五候选决策](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/10_selection_state_machine_with_ensembled_solutions/0.json) · [五候选评分](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/09_solution_ensemble.json)

两类失败应分别计数。13453 的 CodeMonkeys 自身 10 个不同补丁全错，跨系统候选池才出现通过项。13033 的跨系统候选池本身也无解。对于“可见证据根本不足”的独立类别，本次只能证明限定观测的不足，例如 13453 单看退出码永远并列。两个核心案例的代码库都还留着能改变判断的资料。历史轨迹只覆盖一位评议者及其多轮测试，评议者与测试共享了写出的前提，多个独立评议者会否因此同时出错仍待检验。[13453 自身补丁评分](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/06_sample_evaluation.json) · [13033 候选评分](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13033/09_solution_ensemble.json)

### 已发表的序贯对照

Chen 等在 ACL 2025 图 7 给出 GPT-4o 的真实 HumanEval/135 轨迹。任务要求取最后一个下降位置。降序输入 `[5,4,3,2,1]` 的自拟期望是 1，实际执行给 4。事后调试分支把倒序扫描改成正序扫描，按原始 HumanEval 五条断言重算，初稿通过 5 条，修订通过 4 条。鉴别输入 `[4,8,5,7,3]` 期望 4，修订返回 2。同文的逐块执行分支保留了初稿。两份程序从论文图中提取，是先后生成的版本。该论文已经展示错误期望导致修坏正确答案，也提供了成功的重审对照。[论文图 7](https://aclanthology.org/2025.acl-long.881.pdf#page=16) · [HumanEval 官方数据](https://github.com/openai/human-eval/blob/b9453e8f1865df0a0057a1383767caa400acfbcf/data/HumanEval.jsonl.gz)

**离线复算。** 在仓库根运行 `python3 experiments/shared_assumption/failures/replay.py`。需要 Python 和 `pdftotext`。归档、题时材料、事后评分、SHA-256 和输出都在 `results/local_runs/shared-assumption-failures-20261202/`。`ensemble_selector.json` 保存原始九条消息、五份完整补丁和三轮输出，`ensemble_labels.json` 单独保存评分。`panel_ballot.json` 记录另外两道 CPython 同材料盲票，不计入这两个历史案例。[离线脚本](replay.py) · [结果回执](../../../results/local_runs/shared-assumption-failures-20261202/replay.json)
