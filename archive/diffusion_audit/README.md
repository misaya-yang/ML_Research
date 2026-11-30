# 扩散采样审计归档（2026-11-27）
**已收口，不延续为投稿主线。** 在冻结扩散模型和固定前向预算下，多找到稀有模式不等于可靠估计其概率质量。以下是已完成的实验，不是启动新任务的指令。

| 决策 | 已验证的证据 |
|---|---|
| 停止纯无参 MDG | [E6](../../results/diffusion_audit/e6_summary.json)：128 个配对单元，同缓存 TV 0.058 对 0.056。没测出引导增益。 |
| 定位而不夸大中程交互 | [交叉反事实](../../results/diffusion_audit/crossed_mid.json)：96 个交叉组，带符号高频像素存在显著状态×中段噪声的交互；测试的廉价预测器没把它转成比例收益。未拆开 UNet 与中间裁剪。 |
| 区分覆盖和质量 | [TEST2](../../results/diffusion_audit/test2_hard_summary.json)：GH TV 0.277，IID 0.429；仍有 13/32 组命中 B 却估不到参考比例一半。[分母反事实](../../results/diffusion_audit/normalizer_oracle.json)反而使 B RMSE 0.250→0.285。 |
| 停止单步分层和专攻混合 | [已知质量单步分层](../../results/diffusion_audit/direct_mode_mass.json)封住校正因子，但未覆盖终点尾部；[A/B 专攻混合](../../results/diffusion_audit/mode_specialists.json)没实质改善比例和 TV。 |
| 最终收口 | [硬 TEST2 回放](../../results/diffusion_audit/test2_decoupled.json)：冷启动 TV 0.319，高于 GH 的 0.277；按 32 单元摊销同一份预览库，TV 0.243、A/B RMSE 0.250/0.211，但平均漏 B 8.49/32，对照 4/32。 |

[冻结协议](TEST2_PROTOCOL.md)说明预算与验证口径。最终回放用了相同归档噪声池上的 400 次重新选择，不是新独立样本或实测墙钟。已知分层占比给出无偏的**未归一化质量**，不保证该质量与总量之比无偏。结果不支持「唯一解」或通用下界。完整运行目录、原始图像、模型权重和其他线的产物没有收入归档。

## 复现最终表格
需要 Python 与 NumPy，不需要模型、GPU、torch 或 M4 原始运行目录。从仓库根目录执行：

```sh
shasum -a 256 -c results/diffusion_audit/SHA256SUMS
python3 experiments/diffusion_audit/replay_test2.py
```

便携凭据 `test2_feature_receipt.npz` 只保留公开基准生成物相应的 8 维预览/终点特征、参考池特征、路径终点类别和原 GH 的对数权重。它支持复算各对照臂的统计表和预算口径，不重新证明生成轨迹本身。M4 若保留原本地运行数据，可用 `extract_local_receipt.py` 从冻结分析入口提取凭据；此步骤需要原研究 Python 依赖和原运行档案。其他历史实验保留 JSON 汇总而非可脱离原始数据重跑的完整收据。
