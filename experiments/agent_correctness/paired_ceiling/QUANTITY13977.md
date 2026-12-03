# Astropy 13977：复现两条失败断言后，又发现了可见的单位换算错误

**候选 `28dfbcc903` 在本机复现的两条失败断言中都抛出了允许的异常类型，失败在消息文本。同时，它把相同的长度写成 1 mm 或 0.001 m 后，竟对同一道大小判断给出两个答案。** 因此放宽异常消息仍会留下一份能算错物理量的补丁。两层结论分别有独立的输入和回执。[作者断言复现](quantity-dispatch-13977/receipt.json) · [单位控制回执](quantity-dispatch-13977/unit-control.json)

**原断言怎样失败。** 官方归档中这份补丁通过 340/342 项，遗漏的两项均为 `np.less`，左侧分别是标量和数组 Quantity，右侧 duck 对象提供 `unit` 属性，却没有实现 `__array_ufunc__`。在题时 `astropy.units` 源码上执行作者的字面断言，候选在 12 个基本组合中均抛出了作者允许的 TypeError 或 ValueError；其中只有这两项未匹配作者列举的消息。实得 TypeError 文本为 `'<' not supported between instances of 'float' and 'DuckQuantity2'`。基线和作者参考补丁在两处均抛出匹配正则的 ValueError。题面的三个可分派 duck 加法示例中，候选和作者参考都给出预期数值；原基线在米加毫米的反向运算上抛出 ValueError。[本次事先写下的复现口径](quantity-dispatch-13977/PROTOCOL.md) · [原始上游评分及来源](pool-lineage/receipt.json)

**可从题面和基线构造的区分输入。** 一个普通对象有 `unit`、`value` 和可用的 `__array__`。它可以转换成数值数组。以这个对象表示同一长度，记录下列结果。换成原生 Quantity 右操作数时，三个版本均通过控制。[追加控制的口径](quantity-dispatch-13977/UNIT_CONTROL.md)

| 输入 | 题时基线 / 作者参考 | 候选 `28dfbcc903` |
|---|---|---|
| 1 m 加上表示为 1 mm 的对象 | 1.001 m | 2.0，丢失单位 |
| 1 m 加上表示为 0.001 m 的对象 | 1.001 m | 1.001，丢失单位 |
| 0.5 m 小于同一右量，依次写作 1 mm、0.001 m | False、False | True、False |

候选在发现“有 `unit`、非 Quantity”时把转换器置为 `False` 并把返回单位置为 `None`。题时代码对这个假值直接使用裸 `value`，随后将普通数组结果返回。它修复了题面中的分派失败，也使原先可用的数值转换失效。此输入没有用到作者新增断言的正则或隐藏期望值，但研究者在选输入前已看到作者评分。它可以用于诊断，也应公平提供给通用变形测试基线。[调用方的原代码](https://github.com/astropy/astropy/blob/5250b2442501e6c671c6b380536f1edb352602d1/astropy/units/quantity.py#L665-L680) · [原候选补丁与作者评估](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13977/06_sample_evaluation.json)

**固定候选能否靠这项证据选对。** 同题十份上游补丁、四份跨系统补丁合并去重为十三份。它们都成功应用并在同一环境运行。三个原题示例保留 5/13，加上这项单位控制后还保留 4/13；四份的官方结果全部失败。只看四份终选补丁，保留数从 3/4 减到 2/4，也都失败。这个操作能排除一份有真实缺陷的补丁，但不能据此把任一剩余项当成正确答案，也没有提升此题的官方交付正确率。[逐候选结果与原池归属](quantity-dispatch-13977/fixed-pool.json)

**复现边界。** 本机为 arm64 macOS、Python 3.9.6、NumPy 1.25.2、pytest 7.4.0。此次加载的 39 个 `astropy.units` 模块均来自题时提交 `5250b2442501e6c671c6b380536f1edb352602d1` 并按实验臂应用原补丁，其他 Astropy 模块及二进制来自 5.1.1 轮子。作者归档指向 x86_64 容器，没有附这两项独立的 pytest traceback。官方 340/342 与本机两个字面断言的失败一致；消息级归因来自本机复现。[公开 harness 安装规格](https://github.com/SWE-bench/SWE-bench/blob/v2.0.7/swebench/harness/constants.py#L492-L528) · [复现程序](quantity-dispatch-13977/replay.py)

在本目录运行以下命令。资产缓存在临时目录，三份结果写到标准输出。后两条控制均不应用作者的测试补丁。

```sh
scratch=$(mktemp -d)
uv venv --python 3.9 "$scratch/venv"
py="$scratch/venv/bin/python"
uv pip install --python "$py" --only-binary :all: astropy==5.1.1 numpy==1.25.2 pyerfa==2.0.0.3 packaging==23.1 PyYAML==6.0.1 pytest==7.4.0
python3 -B quantity-dispatch-13977/replay.py --python "$py" --assets "$scratch/sources"
python3 -B quantity-dispatch-13977/replay.py --python "$py" --assets "$scratch/sources" --unit-control
python3 -B quantity-dispatch-13977/replay.py --python "$py" --assets "$scratch/sources" --all-patches
```
