# 两项公开兼容性契约的同材料比较

目标是复现调用者能观察到的行为。S 的目标是 CPython 3.10.0，T 的目标是 3.14.0。两对行为选项由研究者按版本差异整理，正确选项总在池内。它们隔离了选证据与读证据，无法估计 Agent 生成正确候选的概率。

**每位读者收到相同的两份材料。** 第一份是 [题目、候选和来源版本](protocol.json)，第二份是 [两台邻近版本运行时的原始记录](../../../results/local_runs/shared-assumption-root-20261202/panel_bank.json)。三条研究支线先独立写下首选，随后打开第二份材料，自行复核。初选衡量直接判读，终选衡量自检，逐题取三位终选多数衡量投票。未给读者原作者评分、论文、其他读者的判断或判分程序。公开 API 可能已在模型训练中出现，所以这里不作训练集外能力解释。

两种算法也都获得同一组材料。配对查询查找两个选项所预测的相等关系相反的事件对。通用主动贝叶斯枚举所有两步查询并最大化预期最终正确率。单个不透明名称的先验似然相同，因此枚举事件对已涵盖全部两步策略。两者都先按主、次、补丁版本的距离选择参照解释器。另列读取整张表并检查哪些候选仍与一对一重命名相容的版本空间基线，以及固定只信旧版本的对照。主动基线中 75% 是排序所用的名义可靠度，取任何严格介于一半与一之间的数，两题的选项都相同。模型评议者可以使用整张表；每个算法也可以读取整张表。

| 公开任务 | 真正的分歧 | 源版本给出的证据 | 上游判分依据 |
|---|---|---|---|
| S，浅复制命名 sentinel | 同名显示的对象是否仍是同一个 | 3.9.6 与 3.14.2 都显示原对象与复制对象相同 | 3.10.0 的上游回归测试显式要求对象相同，选 B。[固定版本测试](https://github.com/python/cpython/blob/b494f5935c92951e75597bfe1c8b1f3112fec270/Lib/unittest/test/testmock/testsentinel.py#L36) |
| T，嵌套 tee | 推进一步子游标是否也推进父游标 | 3.9.6 会推进，3.14.2 不会推进。两来源各自都能区分候选，方向相反 | 3.14.0 的上游测试检查嵌套对象独立，维护者的修复去掉了复用父游标的路径，选 A。[目标版本测试](https://github.com/python/cpython/blob/ebf955df7a89ed0c7968f79faec1de49f61ed7cb/Lib/test/test_itertools.py#L1284) · [修复与原断言](https://github.com/python/cpython/commit/909c6f718913e713c990d69e6d8a74c05f81e2c2) |

S 的两次读取是 original_marker 与 shallow_copy。T 是 first_from_child 与 next_from_parent。配对规则、主动贝叶斯和全表版本空间均选 B、A。只读旧版本选 B、B。两题按开发者已知的版本变化挑选，版本接近只是探针排序规则；回移修复和跨版本不兼容都能使它失效。没有从这两题拟合理论中的矩或条件可靠度。

重算固定证据的比较，可在仓库根目录运行

~~~sh
python3 -B experiments/shared_assumption/panel/compare.py results/local_runs/shared-assumption-root-20261202/panel_bank.json
~~~

本机重新采集，两条命令分别对应 blue 和 green。每次采集都随机重命名对象，复现时比较同一事件序列的相等分区。

~~~sh
/usr/bin/python3 -B experiments/shared_assumption/panel/observe.py
/opt/homebrew/bin/python3.14 -B experiments/shared_assumption/panel/observe.py
~~~
