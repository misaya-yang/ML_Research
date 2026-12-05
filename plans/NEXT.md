# NEXT — 后续实验与理论排期

本页依据 [12-05 11:02 EST 快照及勘误](../assistant_workspace/grok_workspace/results/box_20261205/README.md)整理。表中状态指打包时已留下的证据，不表示此刻卡在运行；当前未附结果不等于实验失败。原始计划和勘误分开保留。

12-04 遗留未完成：Joint90 对强自适应近似的原生验证（只有 [CPU 证书](../scripts/a1_fractional/budget_hull/adaptive_approx_275/README.md)）。

## 1. 归档时的研究排期与回执
| 线 | 内容 | 资源 | 状态 | 判据/目录 |
|---|---|---|---|---|
| RC 批量 X1 规模 | RC-batch（F=4，最小 \|E\| 优先）在 X1 4 模型×256 语境，M∈{1,16,128,1024}，α∈{1.25,1.5,1.75,2.25,2.75} | box CPU | 归档时在验证，未附完整 X1 结果 | [冻结判据与 11:00 补记](../assistant_workspace/grok_workspace/theory/box_20261205/theory_alpha12/upper/batch/PREREG.md)：主策略 F=4，用已知 UB 减去配对平均节省量；α=1.5、M=1024，跨语境中位每输出抽数/UB 的 95% 区间上端 ≤0.5。F=0 仅是看过开发集后的消融 |
| 均匀-K 对称化 LP + α→2 √n 线索 | 分拆状态对称 LP，单标签倾斜族，导出 HiGHS 对偶并独立复核；看 LP/K 与 c(α)∈[d,1] | box CPU | [对称探针](../assistant_workspace/grok_workspace/theory/box_20261205/theory_alpha12/lower/sym/probe.jsonl)：α=1.75 时 K=3 为 3.765（H=54）、K=4 为 4.185（H=40）；未核 H 收敛和独立对偶 | [预注册](../assistant_workspace/grok_workspace/theory/box_20261205/theory_alpha12/lower/sym/PREREG_SYM.md)；不是下一行的网格极小极大问题 |
| K=3 α=1.75 网格 LP | 极小极大版已出 1.519×LW（CFTP 2.112×）；均匀点 opt 未出 | box CPU | 均匀点的该次网格运行未完成 | [网格回执](../assistant_workspace/grok_workspace/theory/box_20261205/theory_alpha12/lower/out/k3_runs.jsonl) |
| hybrid TV 认证 | H2 设计 Proposition 1 → 真实谱上 P(C)+E[1_B U] 的可计算上界 | box CPU | 已有候选上界；快照中无真实谱数值认证 | [命题与预注册](../assistant_workspace/grok_workspace/theory/box_20261205/jointtv_equal/hybrid_bound/) |
| 校准 P2 | Qwen2.5-7B-Instruct，TriviaQA 1000 题，A/B/C 三臂语义熵 AUROC/ECE | **新 G4 a1-calm-g4-3ade0321** | PREREG 10:40 冻结；生成已完成（BS=4），NLI 阶段崩溃（DeBERTa fp16 dtype）后改 fp32 重跑（源注释写“11:10 EST”，但文件 mtime 为 10:59，时间待核）；快照未附指标 | [冻结 A/B/C、评价规则与运行注记](../assistant_workspace/grok_workspace/results/box_20261205/calib_uq_scan/p2/PREREG_P2.md)；P2 比较生成协议，不是 Image/Wald 的应用收益实测 |
| 校准 P3 | 小 n 语义熵估计 | box CPU | **已完成：KILL** | [判据和结果](../assistant_workspace/grok_workspace/results/box_20261205/calib_uq_scan/p3/) |
| P4 推广 | T1 新面板复现 → E1 精确性 → T2 α∈{1.5,2.25,3.5}、块 64/1024、α=2 安慰剂 → T3 CALM-XL → E2 | **新 G4 a1-calm-g4-3ade0321**（独占计时） | 10:40 冻结；快照中有计划，无推广结果 | [T1–T3 / E1–E2](../assistant_workspace/grok_workspace/results/box_20261205/p4_general/PREREG.md)；α<2 的 k=1 臂是 CALM/Mendo，不归为 ICLR §8。E1/E2 是实现的拟合检验，不是定理 |
| Codex P1 wall-dev → holdout | Codex 冻结包，自动接 holdout | **旧 G4 a1-calm-g4** | 原快照记录在跑；这里没有作业回执 | Air 侧 Codex 包 |
| L4 a1-calm-l4 | 原快照记 P0 封存 | L4 | 此处不判断实时空闲状态 | — |
| A40 | — | — | 快照时不可达 | — |

## 2. 下一步（按优先级）
1. P4 推广出数 → 决定 Image 是否作主卖点（H1/H2/H3/H4 判据已冻结）。
2. Image 一般输入成本：集中分布上门成本是直接 Mendo 门的 r 倍，需要 r 自适应或混合门的构造 + 证明。
3. RC 批量 X1 规模出数（需 multiset/超几何缓冲，Python 逐抽模拟不可行）。
4. hybrid TV 上界数值化，决定联合 TV 卖点能否写成"认证"。
5. 校准 P2：若按预设阈值 PASS，只说明生成协议对语义熵指标有影响，才值得进一步检验幂采样器；不把绝对差异当成方向性改善。KILL 则不追加该支线。
6. 正文修改四处（已并入 [THEORY.md §3](../theory/THEORY.md)），并把 α=1.75 下界换成 max(LW, μ_2)。

## 2b. 重构计划（12-04 晚稿，待更新）
历史备忘 `ORAL_PIVOT_PLAN_20261205.md` 不作为排期依赖。它提出的两个检查已有判定：在 N∈{64,256,1024}、M≤8192 的该组实现中，最小成本比为 1.50，[未观察到实测反转](../assistant_workspace/grok_workspace/results/box_20261205/g4_poe_orderrev/RESULTS.md)，不反驳均匀源渐近定理；[N7 已终判](../results/EXPERIMENTS.md)，不必重复。对 ICLR §8 的 Image 结果目前只在均匀输入上有阶匹配，不能写成一般源定理。

## 3. 后续候选：局部近似与全局精确

[理论线索与可复核的 CPU 计划](FOLLOWUP_LOCAL_GLOBAL.md)：渐近双阈值已有内部推导；下一步不是重复证明，而是用认证可行传输、两源 ROC 和方差修正近似，在相同有限预算上复算差距。多分类校准 / UQ 的应用收益尚未建立。

## 4. 已有开放理论问题（[来源](../assistant_workspace/grok_workspace/theory/box_20261205/theory_alpha12/lower/RESULTS.md)）
- 均匀 K→∞ / Z_b→∞ 族上，加入"每条路径各标签选中质量和为 1"约束后，最优精确代价常数是 d、1 还是之间？α=2 的 Θ(√K) 对 α<2 意味着什么？
- liminf E[T]·Z_α/Z_b ≥ 1 是否成立（x1_gap/RESULTS.md 末尾 R4 版问题）。
- 停时门在一般输入上的 instance optimality 能否证明，或给出反例族。
