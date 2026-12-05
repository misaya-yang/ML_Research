# Codex 工作区 · ICML 2027

Codex 的实验代码、理论和计划固定放在这里。其它助手的工作区互不改写；跨组已确认的论文结论仍以主稿资料为准：[理论总表](../../mainline/THEORY.md) · [实验总表](../../mainline/EXPERIMENTS.md) · [核心发现](../../mainline/FINDINGS.md)。

| 放哪里 | 从哪里开始 |
|---|---|
| [script/](script/) 实验代码 | [CALM-XL 执行代码 v2](script/gpu/xl80-v2/) · [旧卡 CALM-L M128](script/gpu/m128-l-v1/) · [近二阶抽数模拟](script/near_two/) · [已知分布与强近似对照](script/cpu/README.md) · [联合 Poisson 开发试验](script/gpu/poisson-dev/README.md) |
| [theory/](theory/) 推导与分析 | [接近整数 2 的分离定理](theory/NEAR_TWO_PROOF_DRAFT.md) · [证明复核和首项系数的适用范围](theory/NEAR_TWO_COLD_AUDIT.md) |
| [result/](result/) 已核实的结果 | [已封存的正、负结果和原始回执的位置](result/README.md)；大文件和未完成记录不进 Git |
| [plan/](plan/) 计划与交接 | [GPU 计划、实验价值及取舍](plan/GPU_PLAN.md) · [录用标尺对应的证据](plan/READY80.md) · [活跃任务、固定运行与回执位置](plan/queue.json) |

**Air 上的 20 分钟巡检**（从仓库根目录执行）：

```sh
python3 assistant_workspace/codex_workspace/script/watch.py --remote
```

该命令只下载已登记任务的状态与日志；不领卡、不发 GPU 作业、不改远端。去掉 `--remote` 查看本机封存结果和最近观察，不能据此断言某台卡在线。两张卡的原始回执留在队列指定的位置；验收看逐文件 SHA，不把排队或超时算交付。**确认结果**用 [主读数](script/decide80.py)，预先固定的[次要读数](script/secondary_tail_shape.py)不替代主判据。

**当前研究分工**：新 G4 在 P4 之后接 CALM-XL 冒烟 1 → 开发 16 → 留出 64 → 规模 48 个前缀；旧 G4 独立验证 CALM-L 的 32 个留出前缀。CPU 补已知分布的真实误差和接近整数幂的抽样成本。结果各回答各的问题：同一时限的尾部事件保真不等于全联合分布 TV，有限分布模拟不等于模型真机提速。原生 GPU 仅做真实推理/计时，已在 CPU 未过开发门的方案不追加 GPU。

已部署的 v2 源文件和卡上运行目录保持不变。仓内的 [replace_queued.py](script/gpu/xl80-v2/replace_queued.py) 是本次固定 GPU、boot 和包哈希的历史切换工具，不是巡检入口或通用抢占器。新版本在此目录准备，更新队列一次，由既有 Codex 线程接手。
