# X1 预注册：α∈(1,2) 的差距是算法问题还是问题本身代价（写于 2026-12-05 08:15 EST，计算开始前）

## 问题
S5/S6 全词表回放：α=1.5 时 Wald 比 CFTP+Mendo 贵（Qwen7B +6.70 [3.95,9.75]，Granite +4.36，Mistral +11.05 平均抽数）。
问：α∈(1,2) 的差距可修（算法问题）还是本质代价？

## 数据
S3 full_vocab_v2 银行（float64 完整 softmax），4 模型 × 256 语境：
granite33_8b cc04ccff…, qwen25_1p5b 5b78c174…, qwen25_7b d5e8cb08…, mistral7b_v03 808516ef…；下载后逐个校验 SHA-256，不符即停。

## 臂（全部拷贝仓库代码，不重写）
- W  = `calm_quality/collision_power.sample_collision(r=max(2,k))`：S5 头条 "wald" 臂。
- W* = `budget_hull/early_stopped_wald.interleaved_image_wald(r=max(2,k))`（k=1 时代码内部退化为 early_wald）：最强 Wald 变体（S5 "image_wald"/P4 "image"）。
- C  = `calm_quality/fractional_power.sample_old`：ICLR §8 CFTP+Mendo。
- P  = `fractional_power.sample_reject`：Pair+Mendo（staged/full_import.py 的映射）。注意 k=1（α<2）时代码上与 C 完全同一过程。
- O  = `hash_check/universal_one_log_reference.sample_group(M=1)`：仅非整数 α，次要参考。
源文件 sha：fractional_power 6152b5dd…, collision_power a718c931…, early_stopped_wald bb71e12c…（与 redo/staged/repo 一致）。

## 下界（不推导新界）
Lemma W（oral_review/THEOREMS.md 表 L1，状态 **full**；证明 PHASE_THEORY §E.2 + PASSIVE_THEOREM Lemma 6）：
对任意精确算法 E[T|Y] ≥ max_i (d_i + αM q_i)/p_i，c_i=⌈α m_i⌉, d_i=c_i−α m_i。
取 M=1：LW = Σ_y q_y · max( (d+α q_y)/p_y , max_j α q_j/p_j )，d=⌈α⌉−α，q=p^α/Z_α，在完整词表上精确求和。
事前已知的含义（DEPTH_THEORY D4，full）：C/LW → 1/d（α=1.5 时为 2）当 Z_b 大；所以 LW 可能太松，R1 在 α=1.5 很可能触发不了。
这一点事前写明，不在看到结果后改界。另报（描述性，不进判据）：A.3 单新鲜候选门类界 1/(d Z_b)（THEOREMS G3，draft）。

## 计算
α ∈ {1.1, 1.25, 1.5, 1.75, 2, 2.25, 2.75}，每臂每语境 E[T]：
- 有闭式就精确算（由 Mendo 期望翻币数 q^{β−1}、Wald 恒等式、生日积分 B=∫e^{-s}Π(1+p_i s)ds 推出，均为已知恒等式代入）；闭式先在小分布上与 MC 对齐（相对误差在 MC 95% CI 内）。
- 否则 MC，自适应加 reps 直到相对 95% CI 半宽 ≤2%（上限 2×10^5 reps；达不到的标出）。
- 每臂成本拆成 提议（proposal：候选/CFTP 的抽数）与 幂币门（gate：Mendo/Wald 翻币的抽数）。

## 精确性校验（用前）
小分布 p=[.5,.3,.15,.05] 与 p=[.4,.2,.1,.1,.1,.05,.05]，α∈{1.25,1.5,2.75}，每臂 20,000 个样本，χ² 拟合优度 p>0.001 视为通过；失败的臂不进主表。

## 判据（主判据在 α=1.5，四模型合并 1024 语境；各模型分别报告）
比值 r_arm = E[T_arm]/LW，逐语境；报告中位数、IQR、语境 bootstrap 95% CI（2000 次）。
- R1：median r_C ≤ 1.5 → **KILL（α<2 让出）**：论文转向相变图 + 批量定位。
- R2：median r_W ≥ 3 且 median r_C ≥ 3，且 W 相对 C 的超额（合并后 Σ(E[T_W]−E[T_C])）≥80% 来自同一部件（提议或幂币门）→ **PASS（开新采样器线）**。
- R3（独立判）：预言机路由增益 G = 1 − Σ_ctx min_arm E[T] / min_arm Σ_ctx E[T]，臂集 {W, W*, C, P}；点估计 ≥15% → 路由值得做（PASS-routing），否则 KILL-routing。参照 Dots 的 0.961 [0.822,1.134]。
- R4：R1、R2 都不成立 → **INCONCLUSIVE**：下界太松分不开，整理成给 GPT 的理论问题。
其余 α 只做描述（相图）。
