# P1. 回执实际跑的算法：精确定义、与定理算法的关系

来源（只读拷贝，sha256 已记录在 numeric/）：`wald_zipf_tv.cpp`（sha256 29132de7…）的 `image_wald_one_draw`，由 `hidden_logit_joint_tv_audit.py` 调用：
- Module 2（Zipf，V=100000）：α=1.5 用 (k=1, β=1/2, r=1)；α=2.75 用 (k=2, β=3/4, r=2)。
- Module 3（LLM 全词表）：α=2.75，(k=2, β=3/4, r=2)；对照臂 `cftp_mendo_one_draw`。
- 回执里的 "Wald TV" = 未在 n 次抽样内完成的比例 = P(T>n)（截断后弃权按全额计 TV）。

## 1. 记号
α=k+β，k=⌊α⌋≥1，β∈(0,1)。J_r = 首次有某标签计数达到 r 的抽样数，μ_r = E J_r。
Mendo 门：对 j=1,2,…：掷一枚硬币，正面则接受；反面则以概率 β/j 结束本轮（拒绝），否则 j←j+1。若硬币正面概率为 w，则接受概率为 w^β（Mendo 2019；生成函数 Σ_j (1−w)^j (β/j) Π_{l<j}(1−β/l) = 1 − w^β）。π_m := Π_{l=1}^m (1−β/l) = Γ(m+1−β)/(Γ(1−β)Γ(m+1)) ≤ (m+1)^{−β}，且 π_m ~ m^{−β}/Γ(1−β)。

## 2. 回执算法 A_R(k,r)
**k=1（代码 118–130 行）**：每轮先抽一个标签 x（1 次抽样）；每枚硬币 = `stop_gate_one(x, rank, r)`。r=1 时硬币就是“下一次抽样 == x”，耗 1 次抽样，正面概率 p_x。
**k≥2（代码 131–197 行）**：惰性 CFTP 像集 + 停止的 r-碰撞硬币交错执行：
1. 先做 CFTP 第一块（首次 k-碰撞），得到 def 与例外表 exc、像集 image；
2. 每枚硬币：随机 rank∈{1..r}；不断抽 gate 样本，若某标签 y∈image 的 gate 计数达到 rank，则 y 进 possible_accept，此时继续往过去追加 CFTP 块，把 possible_accept 与新像集求交，直到例外表为空（此时像集={def}，接受 def）或 possible_accept 被清空（继续抽 gate）；gate 中某标签计数达到 r 即“关闭”，硬币为反面；
3. 反面后按 Mendo 规则以 β/j 结束本轮，否则下一枚硬币（同一个尚未完全解析的 x）。结束本轮后从头开一轮新的 CFTP。

**硬币偏置（我独立推导）**：给定真实提议 x，硬币正面 ⇔ x 在 gate 关闭时刻 J_r 的计数 ≥ rank。rank 均匀且计数 ≤ r，所以
  w_x = E[count_x(J_r)]/r = p_x μ_r / r（Wald 恒等式，E J_r<∞）。
与 Gemini 定理中“偏置 w_i=(μ/k)p_i 的 k-碰撞停时币”在 r=k 时完全相同。每轮接受概率
  A_acc = Σ_i q_k(i) w_i^β = (μ_r/r)^β Z_α/Z_k，接受标签 ∝ p_i^k·p_i^β = p_i^α，故精确。

## 3. 引理 R1（k=1：三者是同一个算法）
k=1、r=1 时：(a) 回执 A_R(1,1)；(b) ICLR §8 的 CFTP+Mendo（`cftp_exact(k=1)` 就是一次原始抽样，硬币“下一次抽样==x”）；(c) Theorem Z/T2 的算法（k=1 时提议成本 K≡1，1-碰撞时间 J_1≡1，μ_1=1，w_i=p_i）。三者每轮的抽样序列与决策规则逐字相同，所以 T 同分布。
数值核对：numeric/k1lib.py 按这个规则写出 P(T>n) 的精确生成函数；与回执 C++ 的蒙特卡洛逐格一致（numeric/receipt_module2_vs_exact.txt，及本目录 MC：θ=0.8，n=256/1024/4096，R=4×10^5）。

## 4. 引理 R2（k≥2：惰性版本被“急切版本”逐路径支配）
急切版本 A_E：每轮先把同一串 CFTP 块跑到完全合并得到 x，再用同一串 gate 样本、同一私有随机数（rank、Mendo 币）跑同样的硬币。
把每轮的 CFTP 块流、gate 抽样流、私有随机流分开（所有抽样 i.i.d.，交错次序不改变联合律）。则逐路径：
- 两版本每枚硬币的结果相同（都等于“x 的 gate 计数在关闭前达到 rank”），因而每轮接受/拒绝、输出标签都相同；
- gate 抽样完全相同（惰性版本在 possible_accept 非空时只追加 CFTP 块，不额外抽 gate；确认接受的时刻正是 x 计数达到 rank 的时刻）；
- 惰性版本用到的 CFTP 块是急切版本 CFTP 块序列的前缀。
所以 T_lazy ≤ T_eager，且 T_lazy ≥ G := 全部 gate 抽样数。
数值核对（numeric/cftp_lazy_check.py，Zipf θ=0.8，V=2000，α=2.75，r=2，两组种子共 10^5 次耦合）：输出标签相同 100%，T_lazy ≤ T_eager 100%；均值 28.92/28.90 对 31.62/31.50；回执 C++ 同律均值 28.839±0.036；回执 C++ 2×10^6 次输出 χ² p=0.865。

## 5. 引理 R3（CFTP 提议成本有一致的指数尾）
设 λ=max_i p_i，Z_k=Σ p_i^k。CFTP（`cftp_exact`）每块是独立的首次 k-碰撞。
(a) **每块合并概率 ≥ Z_k**：若某块的 k 次抽样全是同一标签 ℓ，则该块看到的标签集合={ℓ}；无论 ℓ 是否在 exc 中，映射后只剩一个值，next_exc=∅。这个事件概率 Σ_ℓ p_ℓ^k=Z_k，与历史无关。故块数 N_b ⪯ Geom(Z_k)。
(b) **块长**：P(J_k > j b_0) ≤ 2^{−j}，b_0=⌈2μ_k⌉（已累计的计数只会让碰撞更早，所以每段 b_0 次抽样后的条件失败概率 ≤ P(J_k>b_0) ≤ 1/2）。
(c) 于是 K = Σ_{b≤N_b} J^{(b)} 满足 P(K>t) ≤ P(N_b>m) + P(Σ_{b≤m}J^{(b)}>t) ≤ (1−Z_k)^m + e^{−c t}，取 m=εt 得 P(K>t) ≤ C e^{−c t}，常数只依赖 k、Z_k、μ_k。
在类 P_{θ,A} 上：λ ≥ 1/(2R)（见 P2 引理 Z1），Z_k ≥ λ^k，μ_k ≤ k/λ（T2 补丁 2，我手算核过），所以 C、c 只依赖 (k,θ,A)。数值：同一律上急切 CFTP 平均块数 2.59，最大 14，几何上界 1/Z_2=11.9。
这一条取代 Gemini 证明中“T1 倍增批采样器 ‖K‖_s ≤ C_{k,s}μ”的用途（P2 只需要提议成本的尾比 t^{−ρ} 轻）。

## 6. 结论
- k=1（α∈(1,2)，回执的 α=1.5 格）：定理里证的算法就是回执跑的算法，也就是 CFTP+Mendo；"Wald 对 CFTP+Mendo" 在 k=1 是同一个东西。
- k≥2（回执的 α=2.75 格）：回执用惰性 CFTP 提议而非 T1 倍增批；但 G ≤ T_lazy ≤ T_eager，T_eager − G 是若干轮 CFTP 成本之和、指数轻尾，所以 P2/P3 的上界与精确渐近对回执算法照样成立。

## 7. 定理 E（interleaved_image_wald 的精确性与期望成本；P4 头条臂，α=2.75，k=2，β=3/4，r=2）
P4 用的 Python `early_stopped_wald.py::interleaved_image_wald`（sha256 bb71e12c…，redo/staged）与回执 C++ `image_wald_one_draw` 逐行同逻辑（像集更新 `image={default,*exc.values()}` 与 C++ 的 image.insert(next_def)+mapped 相同；rank、关闭、Mendo 币次序相同）。ICLR 臂 `sample_old` = 同一 `cftp` + 单抽硬币 Mendo。

**(E1) 精确性。** 假设 `cftp(oracle,k)` 输出精确服从 q_k（ICLR §8 的定理；本文未重证，见"缺口 H1"）。则 interleaved_image_wald 的输出精确服从 q_α。
证明：(i) 流分离：每次 oracle 抽样都与此前一切独立，抽样分配给"CFTP 块流"还是"gate 流"只依赖过去，所以两条子流各自是 i.i.d. 序列且相互独立、并独立于私有随机数（对抽样次数归纳）。(ii) 每轮的 CFTP 块流（无限序列）确定 x=cftp 的输出，x~q_k；惰性代码只是按需读这条流的前缀，对 x 的判断（possible_accept 与像集求交、exc 为空时返回 default）在每一步都与"已知完整 x"时相同，因为真 x 恒在像集内、像集单调缩小并最终 = {x}。(iii) 因此每枚硬币结果 = 1{x 的 gate 计数在关闭前达到 rank}，给定 x=i 时独立同分布、正面概率 w_i=p_iμ_r/r（P1§2），Mendo 规则使本轮接受概率 = w_i^β。(iv) 本轮 (接受, 输出=i) 的概率 = q_k(i) w_i^β ∝ p_i^k·p_i^β；各轮 i.i.d.，第一次接受的轮输出 q_α。∎
数值：P4 独立核验 15 个分布 χ² 全未拒（/workspace/icml_audit/p4_verify/VERIFY_REPORT.md）；本目录回执 C++ 2×10^6 输出 χ² p=0.865。

**(E2) 期望成本（精确恒等式 + 上界）。** 记 K=一次完整 cftp 的抽样数，Z_t=Σp_i^t。
- ICLR 臂（精确）：E[T_old] = E[K]·Z_k/Z_α + Z_{α−1}/Z_α。
- Image 臂（上界）：E[T_img] ≤ E[K]·(r/μ_r)^β·Z_k/Z_α + r·Z_{α−1}/Z_α。
证明：给定提议 i，Mendo 的硬币数 N 满足 P(N≥m+1)=(1−w)^mπ_m，Σ_m π_m x^m=(1−x)^{β−1}，故 E[N|i]=w_i^{β−1}。ICLR 臂每枚硬币 1 抽、w_i=p_i；Image 臂每枚硬币 ≤ J_r 抽（期望 ≤ μ_r，硬币 i.i.d.，用 Wald 恒等式）、w_i=μ_r p_i/r；惰性 CFTP 成本 ≤ K（引理 R2）。轮数期望 1/A_acc，A_acc=(w 的 β 次幂对 q_k 的平均)。代入 Σ_i q_k(i) w_i^{β−1}/A_acc 得 r Z_{α−1}/Z_α（Image）与 Z_{α−1}/Z_α（ICLR）。∎
- 推论（Image 严格优于 ICLR 的充分条件）：E[K]·(Z_k/Z_α)·(1−(r/μ_r)^β) > (r−1)·Z_{α−1}/Z_α。直观：Image 把 CFTP 那一项压了 (μ_r/r)^β 倍，代价是 gate 那一项最多乘 r。
- 数值（numeric/image_cost_check.json，回执 C++，R=2×10^5）：ICLR 恒等式 vs MC：56.32 vs 56.27±0.11（Zipf θ=0.8, V=2000）；10.18 vs 10.16±0.02（Zipf θ=0.5, V=1e5）；18.13/14.38/33.13 vs 18.12±0.03/14.39±0.03/33.07±0.07（Qwen7B 三个全词表语境）。Image 上界 vs MC：33.26≥28.71，9.83≥8.87，16.56≥14.81，13.19≥11.87，25.49≥22.13（松 9–16%）。五个律上充分条件都成立，Image 的实测均值比 ICLR 低 13–49%。

**缺口 H1（最小）**：`cftp` 本身对 q_k 的精确性我们没有独立重证，依赖 ICLR §8 与仓库测试；P4 核验里 sample_old 与 interleaved 的 χ² 都通过，属于数值支持而非证明。
