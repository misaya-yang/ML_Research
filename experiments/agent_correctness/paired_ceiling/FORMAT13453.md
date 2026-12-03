# 十份不同的自测，看见了同一种行为

**在 Astropy 13453 的五个固定候选上，十份不同的 Agent 自测给出了完全相同的候选排名。** 每个候选都是九过一败。进一步看每项测试实际收到的 HTML 和 CSV，五份补丁的序列化输出也逐字相同。十条编辑轨迹都用同两个浮点数，都把同一个 `lambda x: f'{x:.2e}'` 当作格式参数。仓库还支持字符串形式。只在写表入口把它改为 `'{:.2e}'`，原编号 0、4 仍九过一败，其余三份在十次调用中全部抛出 `TypeError`。通过作者评测的恰为 0、4。[原十份测试](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/05_generated_test_execution.json) · [五份补丁的作者评分](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/09_solution_ensemble.json) · [本机运行原件](format-tests-13453/runs.json.gz)

作者的 05 阶段原本把这十测用在自身生成的十份终态补丁上。历史上的五候选终选另写了三次检查，每轮的五个退出码都相同，最后交了错误的 3。本次在原五项上交叉执行旧脚本，两个对照臂看到同样的代码、文档和候选。每一臂都是十份脚本。没有生成新补丁。[历史提交与评议理由](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/10_selection_state_machine_with_ensembled_solutions/0.json) · [执行前锁定的规则](format-tests-13453/PROTOCOL.md)

| 测试与投票方式 | 五项得票，按 0 至 4 排列 | 最高票中均匀提交的正确概率 | 按作者长度规则提交 |
|---|---|---:|---|
| 十份原测 | 9、9、9、9、9 | 2/5 | 0，对 |
| 十份等价字符串测 | 9、0、0、0、9 | 1 | 0，对 |
| 五份原样、五份换写，每份只投一次 | 全部 252 种分配的最高票均为 0、4 | 1 | 0，对 |
| 任取五份，各跑原样和换写 | 全部 252 种选法的最高票均为 0、4 | 1 | 0，对 |

最短补丁 0 本来就对。新证据把候选间的平票消除了三项，**相对最短基线的整题正确交付增益为零**。用原十个自产补丁的通过指纹给重复测试降权，或删去从未被自产补丁通过的一列，原五项仍平票。这是一个已见任务，252 是测试分配数。[计分回执](format-tests-13453/scores.json) · [作者的通过数与长度排序](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/codemonkeys/utils/majority_voting.py#L99-L132)

## 为什么继续自检会更容易选错

历史评议把 3 在其自测中没有产生 `MaskedConstant` 告警列为选择理由。对本次十份原测计数，0、2、4 各产生 15 条对应的 `FutureWarning`，1、3 各 6 条。具体到单个测试，前一组有九次比后一组多一条，只有编号 2 告警数相同。原封不动执行测试 0 时，补丁 0 在 Astropy 通用格式器第 104 行将 NumPy 的掩码哨兵传给 lambda，触发一条警告。测试表本身只有普通数值。补丁 3 直接调用传入对象，没有这条警告，一旦对象换成字符串便抛异常。未修版本和两阶段共有的补丁 2，其十次告警计数与作者原始日志逐项吻合。[题时委托格式化代码](https://github.com/astropy/astropy/blob/19cc80471739bcb67b7e8099246b391c355023ee/astropy/table/pprint.py#L85-L106) · [实际调用栈和归档对照](format-tests-13453/warning.json)

**有限面板上的精确结果。** 每轮从这十个编号均匀有放回抽一个，以独立概率 \(\alpha\) 运行字符串形式，其余运行原形式。每次在干净进程中执行。按累计通过票减去 \(\lambda>0\) 乘告警数打分，平票交最短补丁。这个打分模型检验历史评议中出现的一项偏好，历史模型的实际权重未知。

补丁 0 和 4 总是同分，补丁 2 的分数从不超过补丁 0，补丁 1 和 3 也总是同分。故看 0 相对 1 的逐轮净分即可。字符串形式除第 4 号之外都贡献 \(+1\)，原形式除第 2 号之外都贡献 \(-\lambda\)，其余贡献零。设 \(r\) 轮中前两种增量出现 \(N_+,N_-\) 次，则**选对当且仅当 \(N_+\ge\lambda N_-\)**，等号由补丁 0 的长度最短决定。该判据对每个测试顺序都成立，即使下一项依赖先前结果。在上述独立均匀抽样模型中，三种增量的概率依次为 \(0.9\alpha,\ 0.9(1-\alpha),\ 0.1\)。

- 只用原自测，选对概率恰为 \(10^{-r}\)。只有每次都抽到编号 2 才能靠平票交对。若不给告警扣分，五项一直平票，长度规则从第一轮起就交对。
- 加入字符串形式，平均净分为 \(0.9[\alpha-\lambda(1-\alpha)]\)。当 \(\alpha\) 大于或小于 \(\lambda/(1+\lambda)\)，大数律分别给出选对概率趋于 1 或 0。临界点上增量方差为正，中心极限定理给出极限 \(1/2\)，有限轮次包含平票。计分程序对五个候选的完整分数分布做了精确枚举，与多项分布公式逐项比对。[精确计算](format-tests-13453/score.py)

如果只扣“这一轮是否出现过告警”，原形式只有四项能把 1、3 排在正确项之前。因此单用原形式时选对概率为 \((6/10)^r\)，混合时临界点为 \(4\lambda/(9+4\lambda)\)。两种计法均已逐格枚举。概率描述的是这十份冻结脚本的重采样。实际新生成脚本的输入分布、告警策略或输出一旦改变，需重新检验阈值。

## 在不知道正确候选时如何提出查询

研究者给定题时的写表说明文档。一个可以独立运行的程序只接收这份文档和十段测试源码，枚举写表调用接收的字典参数、已用值类型，再匹配文档里的显式类型条件。唯一输出是第 148 行的 `formats`，旧脚本只用 callable，待查类型是字符串。程序对单参数、无转换标记、常数格式说明的单字段 f-string 抽出说明 `.2e`，得到 `'{:.2e}'`。两个普通数值的格式化结果逐次核对为 `1.24e-24`、`3.23e-15`。两臂都走到 CSV 的 23 对调用，其实际输出字节全部相同。这个选查询程序是在看过旧例后整理的，文档发现和跨题成功率尚待检验。[选查询程序](format-tests-13453/select_query.py) · [题时参数文档](https://github.com/astropy/astropy/blob/19cc80471739bcb67b7e8099246b391c355023ee/docs/io/ascii/write.rst#L148-L156) · [当时支持的三种字符串格式](https://github.com/astropy/astropy/blob/19cc80471739bcb67b7e8099246b391c355023ee/astropy/table/pprint.py#L34-L53) · [Python 格式字符串语义](https://docs.python.org/3.9/library/string.html#format-string-syntax)

**两种表示一致仍可能共同出错。** 未修的 HTML writer 完全忽略格式参数，十次都输出相同的 HTML，十次都没有把指定列转成目标文本。第 4 号自测则犯了相反的错误。它把两列的四个单元格同第一列的两个期望值比较，即使目标列完全正确也报失败。按列名检查真实单元格，再核对表示等价性，能同时识别这两种情况。[逐项文本与退出码](format-tests-13453/runs.json.gz) · [两种证据的基线反例](format-tests-13453/scores.json)

本例支持将“测试覆盖了多少种有契约依据的输入形式”与“有多少份测试文件”分开。按文档生成等价输入属于标准变形测试。它在此已经恢复了正确的候选集合，最短基线也已交对，因而此例支持机制分析，不能支持专用 Agent 优于最强现有对照的准确率主张。选题和已有两项正确编号在本轮之前已经公开。[变形测试原文](https://www.cse.ust.hk/faculty/scc/publ/CS98-01-metamorphictesting.pdf)

## 复算

在本目录执行。第一条仅需 Python 标准库。完整复算使用题时的 HTML writer 及四个格式化、分派源文件，加 Astropy 5.1 和 NumPy 1.22.4 的发行轮子。固定输入包括该题归档的十份原生终态测试和五份扩池补丁。M4 使用 CPython 3.9.6，pyerfa 2.0.0.3。两阶段共有补丁和空补丁的原始十维退出码均复现。运行原件 SHA-256 为 `e53b3d082d632e05f785478a4c0c8bc349c16ded53c9beaf0d9b308ab3c046d8`。原始输出含 Python 函数地址和临时文件名，可比对确定性的计分与告警回执。

~~~sh
python3 -B format-tests-13453/score.py format-tests-13453/runs.json.gz | diff -u format-tests-13453/scores.json -
scratch=$(mktemp -d)
uv venv --python /usr/bin/python3 "$scratch/venv"
uv pip install --python "$scratch/venv/bin/python" --only-binary :all: astropy==5.1 numpy==1.22.4 pyerfa==2.0.0.3 PyYAML==6.0.1 packaging==23.1
python3 -B format-tests-13453/replay.py --cache "$scratch" --python "$scratch/venv/bin/python" --output "$scratch/runs.json.gz"
python3 -B format-tests-13453/score.py "$scratch/runs.json.gz" | diff -u format-tests-13453/scores.json -
python3 -B format-tests-13453/warning_trace.py --cache "$scratch" --python "$scratch/venv/bin/python" --runs "$scratch/runs.json.gz" | diff -u format-tests-13453/warning.json -
~~~
