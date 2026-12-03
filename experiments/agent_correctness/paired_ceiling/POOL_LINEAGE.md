# 六个全错终选池，上游是否已经生成过正确补丁？

**逐题回查 CodeMonkeys 作者归档后，六个终选池的上游共有 52 份不同的已应用、已评分补丁，通过数为 0。** 即使允许选择器回到这批原生成结果，每题看完作者评分再选，也无法修回其中一题。六题是既见的 13 个 Astropy 任务中终选池全错的全部案例。这里的上游指作者第 06 阶段归档的完整补丁；同一生成过程中未归档的中间状态和其他系统的私有候选池仍未知。[纳入口径](pool-lineage/PROTOCOL.md) · [逐补丁散列、作者原件 URL 与评分回执](pool-lineage/receipt.json)

| 任务 | 原生成补丁通过 / 已评分 | 跨系统终选通过 / 候选 | 上游所有补丁共同失败的测试项数 |
|---|---:|---:|---:|
| 13033 | 0/10 | 0/4 | 1 |
| 13398 | 0/10 | 0/5 | 9 |
| 13977 | 0/10 | 0/4 | 0 |
| 14182 | 0/10 | 0/4 | 1 |
| 14365 | 0/2 | 0/5 | 1 |
| 14369 | 0/10 | 0/5 | 1 |

每题的两个候选池都能按原始补丁全文连上一份相同补丁，27 份终选补丁也全部未通过。14365 的作者记录只有两份不同上游补丁；生成尝试次数不能从这个数推出。各题的上游补丁在同一组测试上都有逐项结果。五题中至少有一项测试被该题所有原生成补丁同时漏掉；即便让选择器按测试项分别挑已有补丁，也无法覆盖这五题。[归档评分取值的作者实现](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/codemonkeys/trajectory_data/correctness.py#L4-L12)

**13977 区分了两种生成失败。** 十个上游补丁均未完整通过，但 45 个不同补丁对中有 15 对的失败集合互不相交，逐项择优可以覆盖 342/342 项。按全测试失败最少选，最佳补丁 `28dfbcc903` 已经进入终选池。它修回全部 20 个 FAIL_TO_PASS，另外 322 项通过 320 项，剩两项都是 `np.less`。这个结果说明不同补丁有互补行为，单一可安装的组合补丁是否可行尚未验证。[上游逐项原件](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13977/06_sample_evaluation.json)

**不能把这两条失败测试交给盲评 Agent。** 它们标作 PASS_TO_PASS，但两个具体参数例都属于作者在测试补丁中新加的 `TestUfuncReturnsNotImplemented`。该类在题时提交的测试文件中不存在。原题公开示例同时给 duck type 实现了 `unit` 和 `__array_ufunc__`，保留到终选的补丁却按有无 `unit` 和是否为 `Quantity` 决定分派。可检验的问题是，Agent 能否仅凭题时材料自行拆分“具有单位属性”和“实现实际运算协议”，再据此生成一份整体正确的补丁。这是开分后的机制线索。现有记录不能给出该修法的正确率，也不能确认两个异常具体在测试中的哪一行触发。[题时原始测试文件](https://github.com/astropy/astropy/blob/5250b2442501e6c671c6b380536f1edb352602d1/astropy/units/tests/test_quantity_ufuncs.py) · [题面和作者测试来源及散列](pool-lineage/receipt.json)

复算从本目录执行 `python3 -B pool-lineage/audit.py`。程序仅下载这六个旧 ID 的已发表记录并读取本机旧入组表，不执行候选补丁。回执 SHA-256 为 `79bff06cb24c272f2cfd7519a23772fd6827d9ba2ee90de2c8831df34bc952a5`。
