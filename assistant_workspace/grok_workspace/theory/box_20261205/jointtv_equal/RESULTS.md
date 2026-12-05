# 同等联合 TV 曲线 + Wald+plugin 补齐基线（2026-12-05，EST 10:00–10:45）

## 判定：FRAGILE（按 PREREG 判，标准在跑数据前已写定）
- **纯 Wald 对 plugin 族**
  - ε=0.5%：6/6 格 PASS。点比值 ρ 为 3.3–5.5×，Hoeffding 认证比值 ρ_cert 为 1.6–3.1×，全部 >1。
  - ε=1%：点比值 1.7–2.8×，6 格都 ≥1.5；但认证只过了 4/6 格。Granite 两格 ρ_cert 为 0.91 和 0.99，没过。所以 PASS 条件不满足。
  - ε=2%：基本打平，点比值 0.88–1.42。
  - ε=5%：plugin 族反而少用抽数，点比值 0.37–0.59。
  - 不满足 KILL 条件：ε=1% 时 6 格的 ρ 都 ≥1.2。
- **适用区间**：卖点只在高精度区成立，即 M≥32 且 ε≤1%，严格说只有 ε≤0.5%。
  - 交叉点是 n*≈2.6–3.6×E[T_M]，和先前审查得到的 2–3.5× 一致。
  - 预算低于交叉点时，纯 Wald 因为弃权记账输给 plugin 族。
- **M=1 侧板**：没有可认证的优势。
  - ε=0.5% 时点比值 1.6–1.7×，ρ_cert 为 0.6–0.99。
  - ε=1% 时打平，ε≥2% 时近似法占优。
  - 近似法用的 top-1 二元投影偏弱，结果对 Wald 是保守的。
- **"4.3–7.2×" 不成立**：纯 Wald 在 ε=1% 只有 1.7–2.8×，ε=0.5% 为 3.3–5.5×。
- **CFTP+Mendo（ICLR §8）没有联合 TV 卖点**：ε=1% 时 n(近似)/n(CFTP)=0.96–1.50，只在 ε=0.5% 有 1.7–2.9×。优势主要来自 Wald 比 CFTP 省抽数。

## Wald + plugin 补齐（hybrid）
- **构造**：用预算 n 跑 Wald。
  - 完成 M 个输出，就原样输出（精确）。
  - 预算用完时，保留已完成的 m 个精确输出，剩下 M−m 个按"全部 n 次抽样的计数"构造 q̂（plugin）独立补齐。
  - jk 补齐作为次要变体，结果与 plugin 补齐几乎相同。
- **点估计**（双方都是同一 top-1 计数投影下界，同口径）：
  - M=32/128 时，hybrid 在 n≥0.5·E[T] 的每个网格点都 ≤ 最佳近似法。只有在 n≲0.2·E[T]、两者 TV 都在 20–60% 时，hybrid 才略差。
  - 同等 TV 下，n(最佳近似)/n(hybrid) 为：ε=0.5% 7.1–9.3×，1% 4.3–5.4×，2% 2.6–3.4×，5% 1.45–1.9×。
  - 和纯 Wald 比，hybrid 少用 1.7–4.0×，这部分就是弃权记账的代价。
  - hybrid 达到 ε=1% 只需 1.37–1.52×E[T]。
- **未认证**：hybrid 的 TV 只有投影下界（点估计），可证的上界只有 P(T>n)，也就是纯 Wald 的 TV。
  - 所以"hybrid 比近似法省 4–5×"这条在 0–1 个网格点之外无法用 Hoeffding 认证。
  - 玩具核验（toy_projection_check.json；p=[.6,.3,.1]，M=4，每格 40 万次）：hybrid 输出随机置换（免费）后，top-1 投影占计数向量全 TV 的 93–99%；plugin 为 90%。说明投影对两边的紧度相当，但这不是证明。
- **M=1**：hybrid 在 n≤1.3·E[T] 时比 plugin 差，原因是补齐时的条件选择偏差：失败事件和抽样相关。n 更大后 hybrid 占优。

## 主表、交叉点、逐前缀、M128 n4096 行
见 tables.md（同一份表，由 code/make_tables.py 从 equal_tv_results.json 生成）。

## 统计
- **重复次数**
  - Wald/CFTP：每前缀每 M 做 16,000 次不截断运行。
  - 近似族：每前缀每 n，R1=2,000（定符号集），R2=18,000（无偏见证）。
  - hybrid：R1=2,000，R2=10,000。
- **Hoeffding**：族内 99%，Bonferroni K=2,607，单侧半宽：
  - Wald 0.247%
  - 近似族 0.233%
  - hybrid 0.312%（hybrid 不进主判定）
  - 主判定格子的精度都达到了预注册的 ≤0.25% 目标。
- **分离能否认证**：近似族只有下界，所以"近似法更好"不可认证。ε≥2% 的格子只能判为点估计占优，没有认证。
- **与先前审查对齐**：
  - E[T] 与 budget_eps 一致，例如 Qwen/32 为 392.5。
  - Qwen/32 ε=1% 时 Wald 需要 1164，与先前完全相同。
  - jk 在全网格内插值的结果是 3075/1738/3812，先前按 a/n 外推是 2913/1646/3559。
  - M128 n4096 行与 Gemini 删掉的那一行一致：Qwen 的 Wald 2.60% 对 jk 2.84%，Mistral 的 Wald 7.20% 对 jk 3.43%。
- **逐前缀**：面板均值由最重的几条前缀主导。
  - 逐前缀比值的中位数明显更高：ε=1% 时 1.8–5.6×。
  - 但 Granite 的下四分位只有 0.10–0.15。这些尖峰前缀上 plugin 几乎精确，Wald 反而贵很多倍。

## 对论文的建议
1. 卖点改写成"高精度区（ε≤1%）的同等 TV 抽数"。主图用同 TV 曲线并标出交叉点 2.6–3.6×E[T]。纯 Wald 的可认证数字写 ε=0.5% 时 1.6–3.1×，点估计写 3.3–5.5×。不要写 4.3–7.2×。
2. 真正强的形态是 hybrid（anytime 精确，失败时补齐）：点估计在所有 ε 上都优于 plugin 族 1.45–9.3×，且 n≥0.5E[T] 后没有交叉。
   - 但要写进论文，必须给 hybrid 的 TV 上界。可以用理论界 TV ≤ P(T>n)·TV(补齐 | 失败)，或者用全支撑见证在小词表上核验。目前只有投影下界。
3. ICLR 的 CFTP+Mendo 在 ε=1% 没有联合 TV 优势。这一点可以作为"我们的 Wald 才有这个性质"的对比，但必须同口径报告。

## 路径（/workspace/icml_audit/jointtv_equal/）
- PREREG.md（含 Amendment 1：网格向下扩到 n=8，只影响 M=1 侧板）
- RESULTS.md（本文件）、tables.md
- equal_tv_results.json、hybrid_compare.json、toy_projection_check.json
- data/：stageA_T.npz（不截断 T 样本）、stageB_approx.json（sha 6674b274…）、stageC_hybrid.json（sha 79b93555…）、hgrid.json
- code/：jtv_ext.cpp（#include 一份未改动的 Gemini wald_zipf_tv.cpp 副本，sha 29132de7…，只新增 hybrid 函数）、lib.py、stageA_T.py、stageB_approx.py、stageC_hybrid.py、analyze.py、hybrid_compare.py、make_tables.py、toy_projection_check.py
- 日志：logs_stageA.txt（box）、logs_g4_run.txt（G4 CPU，24 个 worker，nice 19，CUDA_VISIBLE_DEVICES=''，10:13–10:29 EST）
- G4 副本：/content/jointtv_equal/。谱由 G4 原 full_vocab.npy 按 picked 抽取，全文件 sha 和 sub64 sha 都已和 box 版核对一致。Air 镜像：~/agent-tools/jointtv_equal/
