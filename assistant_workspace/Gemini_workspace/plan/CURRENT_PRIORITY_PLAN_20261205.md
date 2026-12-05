# Gemini 当前实验与理论推进计划（2026-12-05 午后更新）

> 本文件同步最新主线进度（截至 2026-12-05 12:15 EST），衔接仓库总纲 [mainline/FINDINGS.md](../../../mainline/FINDINGS.md)、[mainline/THEORY.md](../../../mainline/THEORY.md)、[mainline/EXPERIMENTS.md](../../../mainline/EXPERIMENTS.md) 与新 G4 队列，不重复做已杀项或他人正在跑的 GPU 任务。

---

## 1. 今日已完成定案（不再返工）

| 项 | 状态 | 核心结论（严守口径） |
|---|---|---|
| **P4 CALM-L M=1 & M=32（Codex 真机封存）** | `[实测]` **PASS** | `α=2.75`：M=1 快本地 ICLR §8 **3.69×**（中位 2.5×）；M=32（11:31 封存 512/512）快 **4.98×**、交付 **+13.28 pp**（100% vs 86.7%）、罚时墙钟快 **7.92×**、行数省 **5.14×**。 |
| **Theorem I（Gemini 证明 + 48 核 C++ 验证）** | `[证明]` `[数值证书]` **PASS** | 解决 `NEXT.md` §4 第 3 公开问题：`interleaved_image_wald(α, r=⌊α⌋)` 对**任意可数分布**普遍逐实例最优；`α=3.75` 上证出 `r=2` 退化（$N^{25/24}$）而 `r=3` 恢复 $\Theta(N)$（快 ICLR §8 **59.6×** 均匀 / **42.8×** 非均匀 spike+flat / **33–45%** 832 真实 LLM 谱）。 |
| **Theorem Z & Theorem S（Gemini 证明 + 审计）** | `[证明]` `[数值证书]` **PASS** | Zipf($\theta$) 硬预算极小极大 $\Theta(n^{-(\alpha-\theta)})$（含 $\rho=1$ 无 $\log$）+ 多输出单次拟合 de Finetti 墙 $\Omega(\min\{1, M/n\})$；修复 `DEPTH_THEORY.md` D7 ($o(M)\to\Theta(M)$) 与旧报告定理 1 同分位耦合 bug。 |
| **`hybrid_bound` H2/H3（E7 抢救定案）** | `[数值证书]` **KILL** | 6/6 格认证预算劣于纯 Wald（`3.36–>4.0×` vs `2.98–4.45×`）；纯 Wald + 截止回退胜出。 |
| **局部 Fisher vs 全局 KL 有限预算桥（CPU Gate 1）** | `[数值证书]` **PASS** | 无下溢精确 ROC（至 $10^{-936}$）+ 零 MC 整批 TV 证实：`(Fisher, KL)` 内所有通用精确法交付坍缩，全部 i.i.d. 近似卡死在 `5.4–9.8%`，非 i.i.d. `BinomTr` 压至 `0.30–0.51%`；三分类同步过关。 |
| **`RC-batch` X1 全 768 语境** | `[数值证书]` **主判据 NOT-PASS / 消融互补** | `α=1.50, M=1024, F=4` 为 `0.8493 [0.8434, 0.8554]`（未过 `≤0.50`）；但 `F=0`（post-dev 消融）在 `α=2.25` 胜过 ICLR §8 和 Image-Wald **19–25%**，在 `α=1.75` Qwen1.5B 省 **36.3%**。 |

---

## 2. 下一阶段高 ROI 推进排期（严控算力、拒绝空转）

### 顺位 1（新 G4 `a1-calm-g4-3ade0321` — 交由 Codex 排障与独占收口）
1. **先清障不撞车**：处理同卡 `p4_general.py timing`（PID 19096）与 `p5_gen.py`（PID 26889）双 GPU 冲突，并恢复已于 15:43 UTC 静默退出的 `g4-p4-xl-7b9ee600/resume.py`（PID 7744）守护进程。
2. **收口 P4 跨模型/跨指数闭环**：在独占计时下完成 `P4-general`（`α∈{1.5, 2.25, 3.5}`、微批 64/1024、`α=2` 安慰剂）、`CALM-XL` 剩余 128 格以及 `E1` 精确性审计。只要此步封存，`interleaved_image_wald` 即升级为“跨模型 × 跨指数 × 跨批量 + 通用逐实例最优定理（Theorem I）”的完整主头条。

### 顺位 2（零 GPU 理论与文档合入 — Gemini 主责，独立分支审核后合并）
1. **将 Theorem I + Theorem Z/S + D7′/T2/T5 修补正式合入 `mainline/THEORY.md` 候选分支**，同时解决两个“定理 A”重名问题并做一次外部视角逐行形式检查。
2. **将 11:31 封存的 M=32 confirm、E7 `hybrid_bound` KILL、以及 `RC-batch` X1 768 语境结果补录进 `mainline/EXPERIMENTS.md` 与 `mainline/FINDINGS.md`**（仅提交精简结果与 SHA-256，绝不提交大文件）。
3. **补 1 页 `Adapt-Image-Wald` 与 `RC-batch(F=0)` 互补策略说明**：明确按分数部分 $\beta$ 划分最优精确方案（$\alpha \in (1,2)$ 用 `CALM/Mendo + RC(F=0)` 批复用；$\alpha \ge 2, \beta \ge 0.5$ 或弥散源用 `Image-Wald(r=⌊α⌋)`；小 $\beta$ 集中批用 `RC(F=0)` / `Adapt-Image-Wald`）。

### 顺位 3（条件触发的新 G4 后续，严格过闸门才上卡）
1. **原生 `M=128` 整批保真（对应新 G4 队列顺位 1）**：先在 12 个新 DEV 前缀验真机吞吐与强非整数近似差距，不达显著分离就不盲开 32+ 留出。
2. **双阈值有限预算桥原生迁移（对应新 G4 队列顺位 2）**：CPU 第一关已 `PASS`（见 `../results/receipts/local_global_bridge_receipt.json`），下一步只在选定公开冻结二元/三元语义投影事件上验证原生 CALM 等概率词类，不混 hidden logits。
3. **不做的事（永久剪枝）**：不再跑泛校准/UQ benchmark（P0/P3 已 KILL）、不再追 `hybrid_bound` H2/H3（已 KILL）、不再追 CALM 截断击穿 floor（N7 已 KILL）、不再追单输出路由（X1 KILL）或有限尺寸 $U_N$ 顺序反转（KILL）。
