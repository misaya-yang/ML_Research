# G4-CALM CPU 结果（2026-12-04 EST；会话 a1-calm-g4 仅用 CPU，25 worker，nice 19）

## 结论
1. **X1 精确性：PASS。** 推广到 α=1.5/2.25/2.75/3.5 的简单两钟 FIFO 联合门是联合精确的。128 个全联合 χ² p 值的 KS 均匀性检验 p=0.851；最小 p=0.0075，高于 Bonferroni 阈值 7.8e-5；每个 α×候选组合的 KS p 在 0.11–0.60 之间。M=16 的逐位边际最小 p=0.0015（256 次检验），成对检验最小 p=0.028。负对照（按完成顺序输出）：S1 中 16 格有 15 格 p<1e-14，D@3.5 只有 p=0.0014；补测 4×10^6 次后 D@3.5 p=6e-86，D@2.75 p≈0，全部被拒绝。
2. **X2 Qwen 面板成本（288 语境，256 holdout）：α≥2.25 KILL，α=1.5 在 M≤128 时 INCONCLUSIVE，在 M≥256 时 PASS-practical；所有 α、所有 M 都没有打破下界。**
   - k≥2 时，候选阶段（每个候选是一次 q_k 精确抽样）不能共享，光这部分就已接近 M×Mendo。M=32、cftp 候选、S2 宽网格的结果：
     - α=2.25：联合/min(M×Mendo, M×wald_il) = 1.155 [1.148, 1.162]；
     - α=2.75：3.069 [3.046, 3.092]（对 wald_il）；
     - α=3.5：2.705 [2.677, 2.733]。
     - 三个 α 都有 0/256 个语境低于 floor_sup，联合/floor_sup 分别为 3.37×、12.1×、14.6×。
   - α=1.5 时，联合/M×Mendo 的结果如下：
     - M=32：0.930 [0.786, 1.097]；
     - M=64：0.857 [0.736, 1.004]；
     - M=128：0.916 [0.787, 1.076]；
     - M=256：0.742 [0.636, 0.854]，S4 新种子复现为 0.732 [0.632, 0.845]；
     - M=512：0.807 [0.665, 1.007]；
     - M=1024：0.712 [0.620, 0.815]。
     - 对 M×wald_il 在所有 M 下都是 0.41–0.59×。
   - α=1.5 的联合/floor_sup 在所有 M 下都 >1：M=32 为 1.59 [1.46, 1.75]，M=256 为 1.25 [1.19, 1.33]，M=1024 为 1.22 [1.17, 1.28]。低于下界的语境比例在 4%–40% 之间。**在 Qwen 全词表面板上，CALM 回放中“0.605× 下界”的结论没有复现。**
   - S3 预注册的“比值随 M 单调下降”判定为 KILL（不单调）。S3 中 α=2.25 的大 M 网格不含 B/M=1，结果 1.83× 是网格造成的，以 S2 为准。
3. **X3 Dots 1.96×：** joint_finite_panel 的 8 格是 0.734、0.919、0.998、1.147、1.257、1.090、1.417、1.961。中位数 1.118，几何均值 1.144，算术均值 1.190，其中 3/8 格 <1。这些都是均匀分布、无蒙特卡洛的上界计算。Qwen 面板上 α=2.75 的实测比值见第 2 条：联合法比独立重复更贵（3.07×）。
4. **X4 下界收紧：KILL。** KL 倾斜加数据处理的下界（M·sup KL(q‖q′)/KL(p‖p′)）在 CALM 上的平均值只有 597，比 Part A 的 12,745 低约 20 倍，96 个半谱没有一个超过 Part A。合并后仍是 12,745，与简单法 39,334 的差距仍为 3.09 倍。原因：Part A 的大头来自整数性（⌈αm⌉）项，即罕见标签的 0.5/p 项，而 KL 局部族抓不到这一项。

## 口径
- 联合法总抽数 = E[候选数]·c_k + E[门抽数]（Wald 恒等式）。主终点中 c_k 取 cftp(q_k) 实测（R=8192），同时报 naive 黑盒候选。k=1 时 c=1。
- jsim2 在 CALM 的 96 个半谱上复现 Dots 配置：39,334 抽，Dots 为 39,281。
- 下界 floor_simple = M(⌈α⌉−α)Z_{α−1}/Z_α，floor_sup = M·E_q max((⌈α⌉−α+αq_Y)/p_Y, max_i αq_i/p_i)。效率=1，因为是全词表真 p。
- α≥2.25 的基线来自 RB-18 E0（R=4096，同一 holdout）；α=1.5 的基线是本次 s2base（R=8192）。α=1.5 尾部很重：逐语境 SE/均值的中位数约 16%，CI 已包含这部分噪声。

文件：PREREG.md（S1 + 附录 S2/S3/S4/S5/X4）、PROGRESS.md、x1_summary.json、s1_summary.json（窄网格）、s2_summary.json（主）、s3_summary.json、s4_summary.json、x3/、x4/、code/、sync/*.tgz（原始分片）。

## 追加结果（13:52 EST 同步）
5. **S5，α∈(1,2) 的其它点（holdout 256 语境；基线 R=4096）：**
   - α=1.75：PASS-practical。联合/M×Mendo 在 M=32 为 0.821 [0.792, 0.852]，在 M=256 为 0.705 [0.681, 0.727]；86%/93% 的语境比 Mendo 省。联合/floor_sup 为 3.05×/2.62×，没有任何语境低于下界。
   - α=1.25：INCONCLUSIVE。尾部极重：Mendo 单样本 SE/均值≈0.8，方差可能无穷。M=32 时 vs Mendo 0.80 [0.52, 1.27]，vs floor_sup 1.00 [0.89, 1.13]，74% 的语境低于下界；M=256 时 vs floor_sup 1.10 [1.01, 1.21]。这些均值本身不可信，只能当作方向性信号。
6. **S6，整数 α=2 对照（独立基线为 cftp(q_2)，每输出约 19.5 抽）：** 从两侧逼近 α=2 时，联合门的单输出成本是 c_2 的 1.80–2.48 倍；所有 α×M 组合下都是 0/256 个语境更省。随 M 的变化：
   - α=2.01：M=8/32/128 依次为 1.80/1.80/2.13；
   - α=1.9：依次为 2.14/2.01/1.90；
   - α=1.99：依次为 2.48/2.42/2.35。
   - 按预注册：“CI 下端 ≥0.95”成立；“M=128 与 M=8 之差 <5%”不成立，因为 α=2.01 上升了 18%，α=1.9 下降了 11%。所以按字面判 INCONCLUSIVE。
   - 实质结论：整数点附近批量没有任何增益，与张量化一致。独立 c_2 与 α=2 的 Part A 整数下界（2·max q/p）之比为 3.15 [3.08, 3.21]，是常数倍。
7. **六臂 holdout 口径（核查）：** 物理 cap 为 131,072 行加 4 s。主结算是事后按 65,536 付费抽数 AND 4 s 截断（analyze_calm_native_groups.py:34-35），与档案 82.68% 同口径。holdout 已于 13:51:59 EST 结束，状态文件给出的主交付次数：simple 37、weighted 31、ml 29、vector_mendo_c 22、weighted_serial 20、vector_mendo 19（分母约 192），有主交付的语境只有 14 个。
8. **N1 原生参考直方图：未启动。** 六臂结束后，Dots 在 13:52 立即接上了 H2 marked pilot（PID 80105），GPU 不空闲。脚本和预注册都已就绪。
9. **A1 档案 CALM 的 M 规模（box，R=256，L=1 不调参）：** simple/F̂ 随 M 单调下降。B=32M 时 M=8/32/128 依次为 1.067 [1.03, 1.11]、0.606 [0.569, 0.649]、0.319 [0.294, 0.348]；B=1024 时依次为 1.30、0.606、0.456。低于下界的语境比例从 17% 升到 68% 再到 81%。M=32 的 0.606 复现了审计的 0.605。档案的 Good–Turing 未见质量均值为 0.357，v̄=0.599。
10. **A2 截断对照：REJECTED。** “档案上 <1 是经验截断伪影”这个假设不成立。64 个 Qwen 语境从真 p 抽 2^15 次后（未见质量 0.017），M=32 的比值是 3.19 [3.09, 3.30]；抽 2^20 次是 2.81；真 p 同语境（已调参）是 1.65 [1.45, 1.92]。Qwen 与 CALM 的差别来自分布形状：CALM 词级分布平坦、支撑大，Qwen 下一 token 分布尖。N1 在真 CALM 上仍然是决定性实验。

# Round 2 (14:04–, EST)

## 11. SA: honest six-arm native holdout settlement (sixarm/settlement_ours.json, sixarm/dots_settlement.json)
Primary truncation is 65,536 draws + 4 s (the physical cap is 131,072). Timeouts count as abstention. Each arm has 192 requests (48 contexts × 4).
Delivery: weighted_prefix 81 (0.422); ml_prefix 77 (0.401); simple_prefix 73 (0.380 [0.286, 0.479]); vector_mendo 46 (0.240); weighted_serial 43 (0.224); vector_mendo_c 40 (0.208).
Contexts with any delivery: simple 34/48, weighted 37, ml 32, the Mendo and serial arms 17. Almost every miss hits the draw cap; only 1–3 per arm hit the 4 s timeout.
Paired results for simple vs each arm (delivery difference; capped-cost ratio):
- vs vector_mendo_c: +0.172 [0.099, 0.240]; 0.888 [0.837, 0.934]
- vs weighted_prefix: −0.042 [−0.115, 0.031]; 1.024 [0.970, 1.080]
Our settlement matches Dots' analyzer exactly. Dots' label is NATIVE_HOLDOUT_UNVERIFIED_PROTOCOL_LOCK; its bounded LB vs all controls is −0.169.
Verdict: simple delivers only 38%, below the 50% usability bar, so this is delivery evidence only. Simple beats the independent arms by 14–17 pp but does not beat the prefix controls.

## 12. SC: exact q_k sharing across slots via a chained gate (chain/)
Exactness PASS. 62 finite joint χ² values give KS p=0.155, min p=0.009. Two NaN cells are degenerate zero-variance (A, α=2.25, G=2). All 4 negative controls are rejected (p = 0, 0, 0, 1.8e-174).
Cost KILL. At α=2.25, M=32 with dev lock (G,L,B/M)=(2,2,1), over 64 holdout contexts, the ratio vs min(cftp-Mendo, wald_il) is 3.38 [3.21, 3.56]; 0/64 contexts are cheaper. The α=2.75 run errored (jsim3 gave empty output) and was not rerun after the KILL.

## 13. B: regime map, S7 synthetic + S8 out-of-family + Qwen + CALM archive
y = joint simple cost / floor_sup; "beat" means y < 1. Scalar G = (M/λ + W_M)/(M·R), the main theorem's ratio. Files: s7_analysis.json, s7_analysis_rules_peralpha.json, s8_scored.json, s7_rule_final.json.
Beat fraction by α:
- synthetic: 1.25 → 74%; 1.5 → 36%; 1.75 → 0%; 2.25 → 0%
- S8: 1.25 → 96%; 1.5 → 74%; 1.75 → 0%
- Qwen: 1.25 → 67%; 1.5 → 20%; 1.75 → 0%; 2.25 → 0%
- CALM archive (α=1.5): 59%
Correlation of logG with log y at α ≤ 1.5: 0.92 on synthetic, 0.94–0.96 on S8, 0.95 on CALM, only 0.26 on Qwen.
Preregistered single global threshold (logG ≤ −1.154): train 0.839, test_syn 0.786, Qwen 0.833 (no better than trivial 0.833), CALM 0.889, S8 0.589. This FAILS the ≥85%-on-all bar.
Per-α logG rule fitted on the S7 train fold (α=1.25 → G ≤ 0.643; α=1.5 → G ≤ 0.463; α ≥ 1.75 → never), accuracy vs trivial "never beat":
- test_syn 0.947 (trivial 0.688)
- CALM 0.944 (0.410)
- S8 (frozen, out-of-family) 0.928 (0.435)
- Qwen 0.833 (0.833)
On Qwen it fails at α=1.25 (0.33). Among Qwen 1.25 cells with relative SE < 0.2, 99% beat the floor while G predicts they do not; trimming the q-tail does not help.
Post-hoc HYBRID rule (α ≤ 1.25 always beats; α=1.5 uses G ≤ 0.463; α ≥ 1.75 never): test_syn 0.947, Qwen 0.869, CALM 0.944, S8 0.948.
Crisp statement: the joint gate can beat the independent floor only when frac(α) ≤ ~0.5. At α=1.5 the theorem ratio G is the predictor (beats iff G ≲ 0.46). At frac(α) ≥ 0.75 it never beats, in any family. The confirmatory test is S9 (preregistered 14:31).

## 14. S9: confirmatory regime-rule test (s9_scored.json, s9_continuous_rule.json)
840 cells over 40 new distributions × 7 α × 3 M; 105 floors recomputed after p-underflow. Confirmatory set is α ∈ {1.25, 1.5, 1.75}, 360 cells.
Frozen HYBRID and per-α logG rules: both 0.886 vs trivial 0.600 (+28.6 pp) → PASS (≥ 85% and ≥ 10 pp lift).
- By α: 1.25 → 0.783 (weak); 1.5 → 0.875; 1.75 → 1.000.
- By family: Dirichlet 0.954, Zipf-cutoff 0.877, step 0.833, geometric 0.806.
α boundary map, beat fraction (best G threshold):
- 1.1: 94% (0.99)
- 1.25: 78% (0.88)
- 1.375: 66% (0.58)
- 1.5: 42% (0.41)
- 1.625: 19% (0.23)
- 1.75: 0%
- 1.9: 0%; the minimum y at 1.75 / 1.9 is 1.51 / 2.17.
Exploratory continuous rule, fitted on S9: for 1 < α < 2, beat iff G ≤ 1.35·(0.8 − frac α); for α ≥ 2, never.
- Accuracy: S9 0.932 (in-sample), S7 0.943, S8 0.926, CALM 0.931.
- Qwen 0.833 = trivial, i.e. no lift; see §15.

## 15. Coverage diagnostic: Qwen "beats" are not measurable at R = 8192 (qwen_coverage.json, syn_coverage.json)
Sort labels by p. The "uncovered tail" is the low-p labels whose cumulative q-mass is < 5/(R·M).
- Qwen: median share of floor_sup in the uncovered tail is 70.1% (α = 1.25), 41.7% (1.5), 9.1% (1.75). Against the covered-only floor, joint beats in 0.2% / 0.1% / 0% of cells, vs 66.8% / 20.3% / 0% against the full floor.
- Synthetics (R = 512) are mostly covered: median uncovered share 0.7–4% (S7/S8), 3–18% (S9). Beats mostly survive the covered floor: S7 α = 1.25 0.74 → 0.67, S8 0.96 → 0.87, S9 α = 1.5 0.46 → 0.38.
Interpretation: any per-context "joint < floor" on Qwen at R = 8192 comes from the analytic floor counting tail labels that the simulation never visits. This also explains why G fails on Qwen. The large-R test is S10 (prereg 14:44, running).
Consequence for round-1 Qwen ratios vs M×Mendo (0.74 at α = 1.5, M = 256): both sides are coverage-limited sims. Treat them as "on the sampled region" until S10 settles.

## 16. N1: native CALM-L reference histograms, 64 fresh contexts (16 dev + 48 holdout, the six-arm panel)
GPU 14:26–14:55 EST. Each context has 2^20 raw draws; mean v = 0.596; Good–Turing unseen mass 0.128; split-half F̂_32 median relative difference 0.46%. The replay uses jsim2 on p̂ with R = 1024, taking the better of B = 1024 and B = 32M (nhist/run64/nhist_analysis.json, nhist_extra.json).

simple / F̂ (F̂ = floor_simple, raw units, context-bootstrap):
- M = 8: 1.417 [1.371, 1.468]; 0/64 contexts below floor.
- M = 32: 1.079 [1.035, 1.133]; 11/64 below.
- M = 128: 0.698 [0.657, 0.749]; with B = 32M, 44/64 below.

The ratio falls monotonically with M. By the prereg (M = 32 primary) the verdict is **KILL** at M = 32, since the CI lower bound is 1.035 > 1. Descriptively, simple is below the floor at M = 128.

simple / exact cftp-Mendo (M·(1+Ẑ_.5)/Ẑ_1.5/v):
- M = 8: 0.705 [0.682, 0.733]
- M = 32: 0.537 [0.514, 0.565]
- M = 128: 0.348 [0.327, 0.372]

Coverage on p̂ is adequate: the median uncovered-tail share is 5.8% / 1.5% / 0.4%. Caveat: p̂ is a 2^20-draw empirical law, and the true tail (GT unseen mass 12.8%) is not represented.

## 17. S10: large-R Qwen coverage test (s10_analysis.json, mendo_exact_vs_joint.json)
α = 1.5, M = 32, R = 2^22, 32 contexts:
- Aggregate joint / floor_sup = 1.695 [1.653, 1.743]; 0/32 contexts below floor.
- The same contexts at R = 8192 (S2): 2/32 below, median y 1.41 → 1.66 at large R.
- → H_art confirmed: the R = 8192 Qwen "beats" at α = 1.5 were coverage artifacts.

Exact Mendo at α = 1.5, M = 32:
- joint (R = 2^22) / exact Mendo = 0.843 [0.823, 0.867]; 29/32 contexts cheaper.
- Exact Mendo / floor_sup = 2.01.
- The R = 8192 Mendo sims run at a median 0.52× of exact.

α = 1.25: in progress; see the final report.

## 18. CALM archive (A1 data; 96 half-spectra of about 2^15 draws) vs exact Mendo
simple / exact cftp-Mendo: M = 8: 0.525 [0.506, 0.546]; M = 32: 0.300 [0.282, 0.321]; M = 128: 0.151 [0.140, 0.163]. Coverage is fine (median uncovered share ≤ 1.8%).
This is far more favourable than native N1 at 2^20 draws (0.705 / 0.537 / 0.348), the same truncation direction as A2. Small-sample p̂ hides the tail. Do not cite archive numbers as native CALM performance.

## 19. S10 final (done 16:55; s10_analysis.json, mendo_exact_vs_joint.json)
Qwen, M = 32, 32 holdout contexts.
- α = 1.5 (R = 2^22): joint/floor_sup = 1.695 [1.653, 1.743]; 0/32 contexts below the floor.
- α = 1.25 (R = 2^20): joint/floor_sup = 1.255 [1.204, 1.315]; 1/32 below. At R = 2^16 it was 9/32 below; on the same contexts in S5 at R = 8192, 56% were below.
- → Prereg verdict ARTIFACT: the Qwen "joint < floor" cells at M = 32 are MC coverage artifacts at both α.
- Joint vs exact cftp-Mendo: α = 1.5 0.843 [0.823, 0.867] (29/32 contexts cheaper); α = 1.25 0.941 [0.904, 0.987] (25/32).
- Implication for the "beats ANY independent algorithm" framing: on Qwen at M = 32 this is FALSE against floor_sup. Joint beats exact Mendo by only 6–16%. Whether it beats floor_sup at large M is S11's question.

## 20. Delivery diagnosis (delivery_model.json)
Six-arm simple, M = 32, L = 1, B = 1024. Observed under the physical cap of 131,072: 104/192 delivered, 88 draw_cutoff, 0 timeouts; median 40.4k raw/s.
A model built on N1 p̂ of the same 48 holdout contexts predicts 44.3% delivery at the 65,536 cap (observed 38.0%) and 61.9% at 131,072 (observed 54.2%). Mean raw cost is 231.6k, median 82.0k.
Under a draw cap, throughput is irrelevant: delivery is identical from 40k raw/s to 1e9 raw/s. With a 4 s time-only cap, delivery is 67% at 40k/s, 81% at 80k/s, 91% at 160k/s and 97% at 320k/s.
→ The 38% comes from sampling efficiency against the 65,536 draw cap, not from throughput. A GPU-batched sampler helps only if the protocol's cap is wall-clock. Then 4× throughput (160k raw/s) gives about 91%.

## 21. N1 M-scaling and the "any independent algorithm" floor (nhist/run64/fsup_8_128.json, mscale.json)
simple / floor_sup on native CALM-L p̂, 64 contexts:

| M | ratio [95% CI] |
|---|---|
| 8 | 1.414 [1.369, 1.465] |
| 32 | 1.078 [1.033, 1.131] |
| 128 | 0.697 [0.658, 0.746] |
| 256 | 0.528 [0.493, 0.573] |
| 512 | 0.383 [0.353, 0.422] |
| 1024 | 0.275 [0.251, 0.305] |

floor_sup ≈ floor_simple on these flat p̂. Against exact Mendo the ratios at M = 256 / 512 / 1024 are 0.263 / 0.191 / 0.137.
The crossover lies between M = 32 and M = 128. The log-log slope over 32–1024 is about −0.39.

## 22. S11 final (Qwen, joint-simple at large R; finished 18:26 EST, 7184/7184 tasks; s11_analysis.json)
Aggregate ratio [95% context-bootstrap CI]; frac = fraction of contexts below floor_sup.
| α, M | n ctx | R | joint/floor_sup | frac | joint/floor_simple | joint/exact Mendo |
|---|---|---|---|---|---|---|
| 1.5, 8 | 32 | 2^23 | 1.802 [1.730, 1.921] | 0 | 1.852 | 0.897 [0.860, 0.952] |
| 1.5, 32 (S10) | 32 | 2^22 | 1.695 [1.653, 1.743] | 0 | – | 0.843 [0.823, 0.867] |
| 1.5, 128 | 32 | 2^20 | 1.586 [1.554, 1.623] | 0 | 1.630 | 0.789 [0.773, 0.808] |
| 1.5, 256 | 32 | 2^19 | 1.424 [1.364, 1.501] | 0 | 1.463 | 0.709 [0.679, 0.747] |
| 1.75, 32 | 32 | 2^22 | 3.120 [3.050, 3.208] | 0 | 4.244 | 0.827 [0.811, 0.849] |
| 1.75, 256 | 32 | 2^19 | 2.636 [2.602, 2.671] | 0 | 3.586 | 0.698 [0.687, 0.712] |
| 1.25, 256 | 16 | 2^16 | 1.152 [1.059, 1.264] | 3/16 | 1.152 | 0.864 [0.795, 0.946] |
- On real Qwen next-token laws (heavy tail), joint-simple never beats the any-independent floor at α ≥ 1.5 for any M ≤ 256 (0/32 contexts in every cell). The ratio does fall with M: the log-log slope between M = 8 and 256 is about −0.068, and extrapolating that slope reaches 1 only near M ≈ 4.6·10^4. Joint-simple does beat the actual exact cftp-Mendo algorithm in every cell, and the gap grows with M (0.90 → 0.71 at α = 1.5).
- The α = 1.25 cell has only R = 2^16 and per S10 is coverage-limited (artifact-prone). Its 3/16 contexts below the floor are not claimed.
- Contrast with native CALM-L p̂ (N1: 0.697 at M = 128): Qwen's tail makes the floor much harder to beat. The phase-transition claim is therefore tied to the target law's tail, which is consistent with the S7–S9 G-scalar rule.

## 23. N3 + N4: CALM-XL generality (prereg N3/N4; analysis on the G4 CPU 18:27–18:52 EST; g4ana_out/nhist{3,4}_final.json)
Pipeline frozen per N2-C: M ≤ 128 uses R = 1024 and the per-context min of B ∈ {1024, 32M}; M = 512 uses B = 32M and R = 256. Aggregate ratio [95% context bootstrap].
| set | n | M=8 | M=32 | M=128 (PRIMARY) | M=512 | slope (log-log) |
|---|---|---|---|---|---|---|
| N3 XL fresh[256:320] simple/F̂ | 64 | 1.310 [1.277, 1.347] | 0.993 [0.966, 1.029] | **0.604 [0.582, 0.633] → PASS** | 0.323 [0.309, 0.343] → PASS | −0.339 [−0.347, −0.328] → PASS |
| N4 XL fresh[320:387] simple/F̂ | 67 | 1.304 [1.259, 1.347] | 0.999 [0.969, 1.032] | **0.617 [0.594, 0.643] → PASS** | 0.328 [0.312, 0.347] | −0.334 [−0.344, −0.323] |
| N3 simple/floor_sup | | 1.309 | 0.992 | 0.603 [0.581, 0.632] | 0.323 | |
| N4 simple/floor_sup | | 1.302 | 0.998 | 0.616 [0.594, 0.642] | 0.328 | |
| N3 / N4 simple/exact Mendo | | 0.652 / 0.649 | 0.494 / 0.497 | 0.300 / 0.307 | 0.161 / 0.163 | |
- Contexts below floor_sup at M = 128: N3 78.1%, N4 76.1%. Below exact Mendo at M = 128: 100% in both.
- Replication criterion: the N4 point estimate 0.617 lies inside the N3 CI [0.582, 0.633] → **REPLICATED**.
- XL crosses the floor at M ≈ 32 (ratio about 0.99–1.00). CALM-L N1 was 1.078 at M = 32, so XL crosses slightly earlier, and XL's slope (−0.34) is slightly steeper than L's (−0.31).
- Coverage caveat: XL Good-Turing unseen mass is 12.6% (mean v = 0.60). The median uncovered-tail share is 0.9% at M = 32, but the per-context maximum reaches 0.56–0.77. N5 (2^22 depth) tests tail sensitivity.

## 24. N2-C confirmatory: final hard verdict (156 fresh CALM-L contexts, fresh[64:256] minus seen36; finished 19:08 EST; nhist2/conf/n2c_final.json)
Pipeline frozen at 16:39: M ≤ 128 uses analyze_nhist (R = 1024) plus nhist_extra (min of B). M = 512 uses mscale (B = 32M, R = 256; run on the G4 CPU 18:47–18:51). 2000× paired context bootstrap.
| | M=8 | M=32 | **M=128 (PRIMARY)** | M=512 (SEC a) | slope (SEC b) |
|---|---|---|---|---|---|
| simple/F̂ (floor_simple) | 1.415 [1.386, 1.451] | 1.095 [1.064, 1.132] | **0.718 [0.689, 0.750] → PASS** | 0.406 [0.384, 0.431] → PASS | −0.301 [−0.311, −0.291] → PASS |
| simple/floor_sup (SEC c) | 1.413 | 1.093 [1.063, 1.130] | 0.716 [0.688, 0.748] | 0.405 [0.384, 0.430] | |
| simple/exact Mendo (SEC d) | 0.704 [0.690, 0.722] | 0.545 [0.530, 0.563] | 0.357 [0.343, 0.373] | 0.202 [0.191, 0.214] | |
- Contexts below floor_sup: 64.7% at M = 128 and 86.5% at M = 512. Below exact Mendo: 99.4% at M = 128 and 97.4% at M = 512.
- Diagnostics: mean v = 0.639; mean Good-Turing unseen = 0.118; the F32 split-half median relative difference is 0.48%. Uncovered-tail share, median (max): 7.5% (0.87) at M = 8, 1.9% (0.69) at M = 32, 0.47% (0.44) at M = 128.
- **Verdict: N2-C PRIMARY PASS, SEC (a) PASS, SEC (b) PASS.** M = 32 is above 1 (1.095), matching N1 (1.078): the crossover is at M ≈ 40–64 for CALM-L.
- Consistent with N1 exploratory (0.698 at M = 128), seen36 (0.683), and XL N3/N4 (0.604 / 0.617).
- Caveat: the target law is p̂ (2^20 draws). N5 (2^22) and N6 (2^24) test this.

## 25. A3: α-generality on native CALM-L p̂ (N1, 64 contexts; exploratory; G4 CPU 19:06–19:14 EST; logs on G4 at ana/a3_125.log and a3_175.log)
B = 32M, L = 1, R = 256. Aggregate ratio [95% CI], with the fraction of contexts below in parentheses.
| α | M=32 | M=128 | M=512 |
|---|---|---|---|
| 1.25 simple/floor_sup | 0.633 [0.605, 0.666] (92%) | 0.323 [0.303, 0.348] (100%) | 0.137 [0.127, 0.151] (100%) |
| 1.5 simple/floor_sup (N1, §N1) | 1.078 | 0.697 | 0.383 |
| 1.75 simple/floor_sup | 2.685 [2.575, 2.835] (0%) | 2.212 [2.101, 2.367] (0%) | 1.736 [1.639, 1.870] (0%) |
| 1.25 / 1.75 simple/exact Mendo | 0.475 / 0.640 | 0.243 / 0.527 | 0.103 / 0.414 |
- Both prereg predictions hold. At α = 1.75 the ratio is > 1 at every M, with no context below the floor, though it falls with M (slope about −0.20). At α = 1.25 the ratio is below α = 1.5's at every M.
- The phase boundary moves to larger M as frac(α) grows, matching the S7–S9 rule (frac α ≥ 0.75 never beats at M ≤ 256 on Qwen).
- Even at α = 1.75, joint-simple beats the exact cftp-Mendo algorithm (0.64 → 0.41).

## 26. N5 interim (24 of 32 contexts, 2^22-draw p̂ vs the same contexts' 2^20 p̂; frozen N2-C pipeline; 19:38 EST; g4ana_out/n5a_compare.json)
| M | simple/F̂ on 2^22 p̂ | the same 24 on 2^20 p̂ | Q = ratio22/ratio20 [95% CI] |
|---|---|---|---|
| 8 | 1.557 [1.469, 1.639] | 1.429 | 1.089 [1.006, 1.164] |
| 32 | 1.346 [1.290, 1.418] | 1.111 | 1.212 [1.137, 1.273] |
| **128** | **1.004 [0.937, 1.096]** | 0.752 | **1.336 [1.278, 1.384]** |
- With 4× deeper histograms, the floor F̂ rises (median ×1.44: tail mass adds to Z_.5), and simple's cost rises faster still. The M = 128 advantage of 0.75 on 2^20 p̂ disappears (1.00) on 2^22 p̂.
- Label count ×3.0 (median); GT unseen 0.108 → 0.092. The tail has **not** converged at 2^20.
- **Interim verdict by the N5 prereg: FRAGILE** (Q lower bound 1.278 > 1.25). This is n = 24/32; the last 8 contexts were restarted after the 19:24 watchdog incident.
- Implication: the N1/N2-C/N3/N4 PASSes hold for p̂ as the target law, but they do not transfer to the true CALM next-word law at M = 128. The crossover moves to larger M as the resolution of p grows. N6 (2^24, M = 1024) tests whether a large-M beat survives.
- **Thinning control (exploratory, 19:40–19:44):** the 2^22 counts were binomial-thinned by 1/4 back to 2^20-equivalent depth (same 24 contexts, same pipeline).
  - M = 128: 0.745 [0.673, 0.844], vs the original 2^20 0.752 (thin/orig 0.991 [0.971, 1.014]).
  - M = 32: 1.132 (orig 1.111).
  - M = 8: 1.489 (orig 1.429).
  - So the rise to 1.004 at 2^22 is **entirely a depth (resolution of p) effect**, not seed or sampling noise. The batch advantage on p̂ grows as p̂ gets coarser; with finer p the crossover M moves up.

## 27. N6: deep 2^24 histograms (8 N1 CALM-L contexts spanning tail heaviness; M = 1024; mscale_a, B = 32M, R = 256; GPU 19:04–19:56 EST, analysis 19:57–20:1x)
| α | 2^20 (N1) | 2^23 (4 parts) | 2^24 (8 parts, PRIMARY) |
|---|---|---|---|
| 1.5 simple/F̂ | 0.278 [0.227, 0.384] (7/8 below) | 0.560 [0.486, 0.720] (7/8) | **0.730 [0.654, 0.876] (7/8)** |
| 1.25 simple/F̂ | 0.083 [0.067, 0.113] (8/8) | 0.163 [0.132, 0.225] (8/8) | **0.198 [0.161, 0.267] (8/8) → PRIMARY PASS** |
- Deep label counts (2^24): 0.36M–1.10M labels per context. Singletons/valid at 2^24 run from 0.022 for 00475 upward (see merge6.log in the G4 ana dir). The tail is still not converged.
- The ratio rises monotonically with depth. At α = 1.5, M = 1024 the beat survives at 2^24 (upper CI 0.876 < 1), but the trend points toward eventual loss as depth keeps growing.
- Exact Mendo at 2^24: α=1.25 0.148 [0.121, 0.200]; α=1.5 0.364 [0.326, 0.437]. **N6 PRIMARY PASS** (α=1.25 upper bound 0.267 < 1). The deep p̂ does not overturn the large-M beat, but the ratio grows about 2.4× (α=1.25) and 2.6× (α=1.5) from 2^20 to 2^24.

## 28. Reconciling 0.145/0.46 (other analysis) with 0.083/0.278 (ours, 2^20, M=1024) (20:17 EST)
- Both use essentially the same floor. floor_simple F̂ and floor_sup differ by < 1% here (N1 α=1.5 M=1024: F 0.275, Fsup 0.275). The difference is the **estimator across contexts**.
- Our numbers are the **ratio of sums**, Σ simple / Σ floor, over contexts (the frozen N1/N2-C aggregate). It weights contexts by floor size, so heavy-tail, low-v contexts with large floors count more.
- Mean of per-context ratios on the **same 8 N6 contexts at 2^20**:
  - α=1.25: 0.133 (median 0.087); per context [0.40, 0.059, 0.072, 0.086, 0.057, 0.16, 0.141, 0.089].
  - α=1.5: 0.451 (median 0.324); per context [1.226, 0.182, 0.275, 0.34, 0.221, 0.45, 0.605, 0.308].
  - These match 0.145 / 0.46 within context-set noise.
- On N1's 64 contexts at α=1.5, M=1024: ratio of sums 0.275, mean of ratios 0.437, median 0.332.
- The mean of ratios is dominated by light-tail contexts (00475, GT 0.031, ratio 1.23 at α=1.5), where the floor is small and simple is not ahead.
- Per-rep averaging does not explain the gap: both use R = 256 reps per context and the mean cost.
- Conclusion: **0.145/0.46 = mean over contexts of per-context simple/floor_sup; 0.083/0.278 = ratio of context-summed costs (simple/F̂, equal to floor_sup within 1%).** N7 reports both.

## 29. N5 final (all 32 contexts; 20:26 EST; g4ana_out/n5all_compare.json)
| M | simple/F̂ on 2^22 p̂ | the same 32 on 2^20 | Q [95% CI] |
|---|---|---|---|
| 8 | 1.539 [1.459, 1.615] | 1.437 | 1.071 [0.997, 1.137] |
| 32 | 1.351 [1.303, 1.408] | 1.121 | 1.205 [1.144, 1.258] |
| **128** | **1.004 [0.949, 1.072]** | 0.748 | **1.343 [1.293, 1.387]** |
- GT unseen goes 0.118 → 0.100, and the median label count rises ×3.02.
- **Final N5 verdict: FRAGILE** (Q lower bound 1.293 > 1.25). This confirms the 24-context interim.

## 30. N7 preliminary: depth curve from nested thinning of the N6 2^24 histograms (8 contexts, M = 1024, R = 256; G4 CPU 20:23–20:52 EST; g4ana_out/ana/n7fit_n6L24_*.json)
| depth | 2^20 | 2^21 | 2^22 | 2^23 | 2^24 |
|---|---|---|---|---|---|
| α=1.25 simple/floor_sup (ratio of sums) | 0.083 | 0.107 | 0.135 | 0.166 | 0.193 |
| α=1.25 mean of per-context ratios | 0.135 | 0.174 | 0.210 | 0.262 | 0.285 |
| α=1.5 ratio of sums | 0.280 | 0.357 | 0.457 | 0.581 | 0.720 |
| α=1.5 mean of ratios | 0.449 | 0.533 | 0.641 | 0.715 | 0.912 |
- Increments per depth doubling:
  - α=1.25: +0.023, +0.028, +0.031, +0.028, roughly constant (no deceleration).
  - α=1.5: +0.077, +0.099, +0.125, +0.138, **accelerating**.
- Pre-registered model a − b·N^(−c): the fit runs to the boundary (c → 0, a → upper bound). In 99–100% of bootstrap refits the fit is at the boundary.
- Per the prereg rule: **NO_CONVERGENCE → KILL (preliminary; depths ≤ 2^24 only)**. In plain terms, nothing in 2^20–2^24 indicates a finite asymptote below 1. The ratio keeps growing with depth, roughly linearly or faster in log depth.
- Naive linear-in-log2 extrapolation:
  - α=1.5, M=1024 would reach 1 at about 2^26. N7 L26 tests this directly.
  - α=1.25 would reach 1 only after about 29 more doublings, but its increments are not shrinking.
- The nested d24 value 0.193 agrees with N6 native 0.198, which validates the thinning.

## 31. N7 secondary: large M on 2^20 vs 2^24 p̂ (8 N6 contexts; simple/floor_sup ratio of sums; B=32M; R=64 at M=4096, R=16 at M=16384; G4 CPU 21:00–21:08 EST)
| α | M | 2^20 | 2^24 | ×(2^24/2^20) |
|---|---|---|---|---|
| 1.25 | 1024 | 0.083 | 0.198 | 2.4 |
| 1.25 | 4096 | 0.030 [0.024, 0.043] | 0.072 [0.057, 0.103] | 2.4 |
| 1.25 | 16384 | 0.012 [0.009, 0.017] | 0.025 [0.020, 0.038] | 2.1 |
| 1.5 | 1024 | 0.278 | 0.730 | 2.6 |
| 1.5 | 4096 | 0.135 [0.104, 0.198] | 0.389 [0.317, 0.552] (7/8 below) | 2.9 |
| 1.5 | 16384 | 0.072 [0.055, 0.110] | 0.176 [0.147, 0.245] (7/8 below) | 2.4 |
- The batch advantage still grows strongly with M at fixed depth. Going 4× in M lowers the ratio by about 0.4–0.5× at 2^24.
- Depth inflation is a factor of about 2–3 at every M from 2^20 to 2^24.
- The one context above the floor at α = 1.5 is 00475 (lightest tail).

## 32. N7 at 2^25 (8 N6 contexts, native merge of 2^24 + q16–31; M = 1024, R = 256; mscale_a, B = 32M; result 21:57 EST)
| α | 2^24 | **2^25** | PRED_N7_v3 point (2^25, sha 129375dd, written 21:16:52) | in range? |
|---|---|---|---|---|
| 1.25 simple/floor_sup | 0.193 (native 0.198) | **0.234 [0.192, 0.312]** (8/8 below) | 0.242 | yes |
| 1.5 simple/floor_sup | 0.720 (native 0.730) | **0.875 [0.800, 1.042]** (4/8 below) | 0.94 | yes (below the point by 0.065; inside the synthetic 2^25 CI) |
- α=1.5 at 2^25 is no longer clearly below the floor: the upper CI bound is 1.042 > 1.

## 33. N7 asymptote fit through 2^25 (pre-registered model ratio = a − b·N^(−c); nested-thinning curve of the 2^25 merge; 8 N6 contexts; M = 1024; fit 22:27 EST; g4ana_out/ana/n7fit_n6L25_*.json)
| α | ratio 2^20 → 2^25 (ratio of sums) | increment per doubling | fit | verdict |
|---|---|---|---|---|
| 1.25 (PRIMARY) | 0.083, 0.106, 0.131, 0.163, 0.195, 0.234 | +0.024, +0.025, +0.032, +0.032, +0.038 (growing) | no finite asymptote: a and b hit the upper bound, c = 0.004 (boundary) in 100% of 1000 bootstrap refits | **NO_CONVERGENCE → KILL (interim at 2^25)** |
| 1.5 (secondary) | 0.281, 0.362, 0.463, 0.590, 0.709, 0.875 | +0.080, +0.101, +0.127, +0.119, +0.166 | same, boundary | NO_CONVERGENCE (KILL) |
- The mean of per-context ratios at 2^25 is 0.347 (α = 1.25) and 1.083 (α = 1.5); the latter is above 1.
- The α = 1.25 per-doubling increment is not decaying (it slightly grows), so the data give no sign of a plateau below 1; the linear-in-log2 slope is +0.030 per doubling.
- Against PRED_N7_v3 (sha 129375dd): "N7 PRIMARY: no convergence ⇒ KILL (≈80%)" holds at 2^25. The point predictions for 2^25 (0.242 / 0.94) are matched by 0.234 / 0.875.
- UNFINISHED: the 2^26 checkpoint (PRED point 0.28 / 0.99) is still being generated (see PROGRESS).

## 34. N7 at 2^26 — partial (22:53 EST; α = 1.5 done, α = 1.25 still running = UNFINISHED)
- α = 1.5, M = 1024, 8 N6 contexts, 2^26 draws each: simple/floor_sup = **0.993 [0.889, 1.196]**, only 2/8 contexts below the floor. PRED_N7_v3 (sha 129375dd) predicted 0.99 (80% range 0.85–1.20): matched.
- Depth trajectory at α = 1.5: 0.281 (2^20), 0.362, 0.463, 0.590, 0.709, 0.875 (2^25), 0.993 (2^26). The α = 1.5 beat at M = 1024 is gone at 2^26 (CI contains 1).

## N7 final bootstrap fit (LMAX=26), run 2026-12-05 ~00:31 EST
Dir: /workspace/icml_audit/g4_calm/n7final/ (d20–d25 = L25 jsons from g4ana_out/sync2323/ana renamed to n6L26; d26 = L26 jsons). Fitter: code/n7fit.py, model ratio=A-b*N^-c, 1000x context bootstrap, 8 contexts.
| α | ratio (Σsimple/ΣFsup) d20..d26 | mean-of-ratios d26 | fit A,b,c | A 95% CI | boot boundary frac | verdict |
|---|---|---|---|---|---|---|
| 1.25 | 0.0825 0.106 0.1312 0.1631 0.1954 0.2336 0.2766 | 0.411 | 10.0, 9.93, 0.0047 | [9.999, 10.0] | 1.000 | NO_CONVERGENCE(KILL) |
| 1.5 | 0.2813 0.3615 0.4628 0.5897 0.709 0.8749 0.9931 | 1.168 | 10.0, 9.76, 0.0187 | [10.0, 10.0] | 1.000 | NO_CONVERGENCE(KILL) |
Increments per doubling still growing at α=1.25 (+0.0235 → +0.043). α=1.5 aggregate ratio reaches 0.993 at 2^26 (mean-of-ratios already >1 from 2^25). Floor-beat on CALM = truncation artifact. Outputs: n7final/n7fit_n6L26_{1.25,1.5}.json, fit_*.log.
# fair1024 result — 2026-12-05 00:35 EST (PREREG sha256 0adf998d…, written 00:33 EST before data opened)
Source: G4 /content/a1-calm-auto-df4936c8c18617f6/oral-calm-binary-alpha275-three-new32-v1 (32 ctx x 12 reps = 384 paired). Script fair1024_replay.py, output fair1024_result.json.
Reconciliation: pay-as-you-go physical<=192 reproduces 142 vs 44 exactly.

Shared-1024-prefetch delivery (logical rows read <= n), C=three-stage, S=serial scalar exact:
| n | C | S | Δ C−S [95% paired CI] |
|---|---|---|---|
| 160 | 0 | 7 | −1.8 pp [−3.7, −0.5] |
| 192 | 142 | 44 | +25.5 pp [13.5, 36.7] |
| 224 | 142 | 131 | +2.9 pp [−8.9, 13.8] |
| 256 | 337 | 234 | +26.8 pp [9.5, 42.9] |
| 320 | 337 | 367 | −7.8 pp [−17.7, 0.7] |
| 384 | 337 | 384 | −12.2 pp [−21.1, −5.0] |
| 512 | 341 | 384 | −11.2 pp [−19.5, −4.4] |
| 768/1024 | 384 | 384 | 0 |
Mean rows read: C 270.4 vs S 244.6, ratio 1.106 [0.982, 1.262]; paid (micro64-rounded): 274.5 vs 276.5.
Rows-read quantiles p95/max: C 572/688, S 318.7/364.
Pay-as-you-go wall (recorded, includes generation): p50 4.170 vs 4.165 ms; p95 9.32 vs 5.24 ms; mean 4.477 vs 4.465.
VERDICT (prereg rule): PASS-at-192 / FRAGILE-curve. Advantage exists only exactly at the algorithm's own checkpoints (192, 256); vanishes at 224, reverses at 384 and 512; serial reads fewer rows on average and has a much lighter tail.
Wall under prefetch (compute-only first/final p50/p95): UNFINISHED — not derivable from recorded wall_ns; GPU held by Dots (e5-shared-exact-native holdout) at check time.
