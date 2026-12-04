# 双卡实验流水线｜ICML 精确幂采样

主线是同样精确的算法，代价为什么不同；不是非得打赢近似法才投稿。最先封住全 k 整数、固定非整数的均值与矩结论，以及真实模型上的精确成本规律。硬时限应用表是加分项。不同实例寿命用阶段回执和分块解决。本入口不向 Colab 申请实例、不安装软件、不启动虚假负载。

## 实际执行顺序

| 执行位置 | 阶段 | 下一棒 |
|---|---|---|
| 已在跑的 G4 | 不抢占 Granite；原远端队列接 CALM 词级 smoke/dev，原生 patch 先于词级正式留出 | patch1024：3 个精确法，同抽数、同预取 1024/微批 128、同计时边界；2 smoke → 16 dev → 48 holdout，8 语境一块；公布 2s 与 32,768 逻辑抽两个独立口径、物理抽数、RMST、交付。 |
| 新可用的 G4 | 直接用本文入口 exact-first，不重复启动旧端点 | exact 锁住后，词级跑短时限开发；预先定义的可交付和审计条件通过才开 48 语境首块。 |
| A100 | 不动已有双温进程；独立 32 dev/256 holdout，同模型和 revision，完整概率只用于评估 | 先同步 dev 再同步 holdout。主表在 CPU 跑 α=2.25/2.75/3.5 精确反转、R 与成本、最强精确基线；近整数负对照不能删。 |
| A100 后续 GPU | 静态优先；32-token 自回归比较须先过修正小样 | 同样的初/续批调参机会，两个方法都看不到 logits；快通道精确审计用触发 pilot 后独立流。未过不扩旧小样。 |
| M4 / 已授权空闲 CPU | 精确成本和交叉公式；旧 32 面板只称探索；独立大面板按语境续跑 | Slack 是附加题。对比 Wald、Slack、硬封顶未决拒绝/接受/公平随机、同回退 JK，计完整预算。无收益不占 GPU。 |

## 从仓库部署

卡已分配并授权后，在卡现有 Python 环境、该试验的独立输出目录执行。代码由仓库同步，活跃的现有队列不要重复部署。显式输入冻结 panel/历史；不可在运行中重选。

```sh
P=experiments/a1_fractional/budget_hull/colab_pipeline/launch.py
python -Bu "$P" g4 --panel "$PATCH_PANEL" --history "$PANEL_HISTORY" --out "$CALM_RUN"
python -Bu "$P" a100 --panel "$QWEN_288_JSONL" --out "$QWEN_RUN" --micro 4
python -Bu "$P" cpu --npz "$QWEN_RUN/npz" --out "$CPU_RUN" --reps 128
```

- G4 的 CALM 缓存和兼容 overlay（若该机需要）沿用已验证环境；无缓存记阻塞，不偷偷换模型或装环境。
- G4 回传 readback/patch1024-holdout.00.zip 至 .05.zip 及总表；A100 回传 npz/manifest.json 与两个独立阶段回执。M4 本机当前输入见 PIPELINE_STATE_20261204.md，原始文本、模型、输出不提交。
- pipeline.jsonl 区分 started、verified、failed。再次传同版本/同输入自动跳过 SHA 已验阶段；保留部分 npz 和逐语境结果。更换运行时配置、面板或重复数需开新目录，不能混为同一实测。
- 现有 monitor 负责回传和同步，不新增重复定时任务。通知已验真机首批、阶段切换、决策相关结果。

## 论文取舍

1. 有理论、CALM 真机同合同、Qwen 独立真实谱，才写主结论。若 CALM 只在同抽数下赢，不写墙钟优势；若原差异在同预取下消失，照实拆开样本复杂度与 GPU 工程。
2. 不以卡小时数或胜过弱近似凑证据。p95 没赢时报告；在三头族上固定 p95 可能与近似同阶，不能拿均值分离推出 p95 加速。
3. Slack 的上线价值必须赢付清认证费用的硬封顶门和可部署 JK；原文建议的 3× 不是数学保证，不得冻结后挑 δ、SLA 或实例。
