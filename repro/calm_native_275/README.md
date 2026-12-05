# 冻结实机复现：CALM-L α=2.75

两项已完成的原生 G4 实验：三阶段整组精确交付（6i）、可修订首答加最终精确（6j）。这里保留源码、公开 BoolQ 的提示 ID/摘要、预计算表和摘要回执的依赖；没有真实逐次运行日志、原始提示文本、模型权重或在跑的调度器。

从此目录执行：

```sh
for f in colab_pipeline/*SHA256SUMS; do shasum -a 256 -c "$f" || exit 1; done
python3 -B -m unittest -q test_native_binary_275_three_wall_trial test_native_binary_275_hybrid_wall_trial
python3 -B native_binary_275_three_wall_trial.py --help
python3 -B native_binary_275_hybrid_wall_trial.py --help
```

前两项检查产物字节及 CPU 模拟流程，不生成任何 G4 结果。实机复跑需准备相同 CALM-L 版本和 CUDA 环境、按公开 BoolQ ID 重建带文字的面板并检查摘要、使用新输出目录。沿用已封存的抽样顺序与配对设计。带既有 owner 路径的 shell 脚本仅留作当时调用证据，不能在普通克隆直接运行；直接用上述 Python 入口。结果口径、硬件限制和区间出处见 [主线报告](../../mainline/EXPERIMENTS.md)。

源快照：`615c4a7dba87fc0d057475d84fd7cf102b734796`。四份 SHA-256 表覆盖当时的运行入口和配置，完整性检查在新克隆不需要该源分支。
