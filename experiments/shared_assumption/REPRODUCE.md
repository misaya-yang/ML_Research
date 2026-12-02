# 复现与检查点

从仓库根目录运行。前三项只用 Python 标准库，不加载模型。

~~~sh
python3 -B experiments/shared_assumption/counterexample.py
python3 -B experiments/shared_assumption/panel/compare.py results/local_runs/shared-assumption-root-20261202/panel_bank.json
python3 -B experiments/shared_assumption/check_receipts.py
~~~

第一项精确枚举两个最坏总体、单条记录、配对记录及外源复制自检的反例。第二项在同一真实观测表上运行配对、两步主动贝叶斯与版本空间基线。第三项从论文原始表格重算选择天花板，从上游测试、独立读者票和算法输出重算小面板。对应的原始输出分别是 [数学反例](../../results/local_runs/shared-assumption-root-20261202/counterexample.json)、[规则输出](../../results/local_runs/shared-assumption-root-20261202/panel_comparison.json)、[计数检查点](../../results/local_runs/shared-assumption-root-20261202/summary.json)。

在给定校准矩下运行实际决策，例如当前共识均值为 +0.2，查得证据支持负候选。程序返回应交付正候选的概率，部署时据此抽一次签。

~~~sh
python3 -B experiments/shared_assumption/selector.py --a 0.5 --b 0.4 --c 0.5 --margin 0.2 --witness -1
~~~

穷举验算独立于该选择器的实现。自检界用有理数网格，联合界用 SciPy 在原始观测空间求线性规划。精确性由证明给出，网格计算检查分支和极值构造。

~~~sh
python3 -B experiments/shared_assumption/prior/moment_grid_check.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B experiments/shared_assumption/theory_branch/check_moment_game.py
~~~

可重新获取的上游原件包括 [TestGRAD v1 表 3](https://arxiv.org/html/2610.10242v1#Sx5.T3)、[CPython 3.10.0 sentinel 测试](https://github.com/python/cpython/blob/b494f5935c92951e75597bfe1c8b1f3112fec270/Lib/unittest/test/testmock/testsentinel.py) 和 [CPython 3.14.0 itertools 测试](https://github.com/python/cpython/blob/ebf955df7a89ed0c7968f79faec1de49f61ed7cb/Lib/test/test_itertools.py)。原件与匿名运行时记录冻结在 [本轮原始数据](../../results/local_runs/shared-assumption-root-20261202/)；重采对象记录命令在 [面板协议](panel/README.md)。公开 Agent 案例的仓库版本、轨迹、评分口径和回放命令见 [失败分析](failures/)。

本轮检查点只覆盖开发题、已公开轨迹和数学构造。没有冻结留出集或总体提升门槛。A1 的工作树以及 Claude 的 duet 分支内容均独立于此目录。

真实 pi 的版本、配置和只读入口见 [harness 说明](agent_runs/README.md)。固定包、检索与最终裁决预算的修订记录见 [pi 实验协议](panel/PI_STUDY.md)。无需模型即可复算已封存的所有 pi 得分与同表哈希。

~~~sh
python3 -B experiments/shared_assumption/audit_pi.py
~~~

输出与 [pi 完整计分](../../results/local_runs/shared-assumption-root-20261202/pi_scores.json) 对应，包括在追加开发题先封存两臂选择、再下载的原作者评分。生成这一评分表时按补丁全文逐项连接。

源码、主要输入和锁定运行的摘要在 [检查点校验和](../../results/local_runs/shared-assumption-root-20261202/CHECKPOINT.sha256)。从仓库根目录用 `shasum -a 256 -c results/local_runs/shared-assumption-root-20261202/CHECKPOINT.sha256` 校验。
