# 冻结实机复现：CALM-L α=2.75

两项已完成的原生 G4 实验：三阶段整组精确交付（6i）、可修订首答加最终精确（6j）。这里保留源码、公开 BoolQ 的提示 ID/摘要、预计算表和摘要回执的依赖；没有真实逐次运行日志、原始提示文本、模型权重或在跑的调度器。

从此目录执行：

```sh
python3 -B run_frozen.py check
python3 -B -m unittest -q test_native_binary_275_three_wall_trial test_native_binary_275_hybrid_wall_trial
python3 -B run_frozen.py three --help
python3 -B run_frozen.py hybrid --help
```

`run_frozen.py` 把签定源码原样放进临时的历史目录布局，并复制仓库内 CALM 后端；不改动四份签定表。第一条核对表、导入实际后端、检查两个运行入口用的实现，不加载模型、不调用 GPU。相对路径从调用目录解释，输出不会随临时源码目录清理。

历史 GPU 入口还严格绑定已登记的 owner、模型和 runtime receipt；**新机器不能拿历史回执直接复跑。** 同配置在新 GPU 做独立复验，需要重新登记对应的上游原生回执和无评分预飞，另写新输出，不能用旧回执冒充新环境。公开 BoolQ 面板需按提示 ID 重建并检查摘要。带原 owner 路径的 shell 脚本仅作当时调用证据。结果口径见 [主线报告](../../mainline/EXPERIMENTS.md)。

源快照：`615c4a7dba87fc0d057475d84fd7cf102b734796`。四份 SHA-256 表覆盖当时的运行入口和配置，完整性检查在新克隆不需要该源分支。
