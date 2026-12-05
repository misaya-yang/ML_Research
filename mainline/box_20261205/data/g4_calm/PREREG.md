# G4-CALM CPU 预注册（2026-12-04，写于任何 G4 结果之前；会话 a1-calm-g4，仅 CPU）

约束：CUDA_VISIBLE_DEVICES=''，nice -n 19，总 worker ≤25，内存远低于一半 RAM。不碰 GPU。

## X1 简单两钟 FIFO 联合门推广到 α∈{1.5, 2.25, 2.75, 3.5} 的精确性
- 实现 code/jsim2.cpp（门逻辑逐字取自审计时验证过的 joint_sim.cpp；α=k+b，候选 = 一次精确 q_k 抽样）。候选两种：naive（字面黑盒：抽 i 再抽 k−1 次须全等，全部计费）与 oracle（直接从精确 q_k 抽标签、只计个数，成本事后按 Wald 恒等式加上）。
- 4 个小分布 A(1/2,1/3,1/6) B(.6,.3,.1) C(.5,.25,.15,.07,.03) D(.9,.09,.01) × 4 α × M∈{2,3} × B∈{M,4M} × 2 种候选，每格 10^6 次：全联合表 χ²、逐位边际、成对独立；另 M=16（B=2M，2×10^5 次）边际/成对；负对照（按完成顺序输出，2×10^5 次）。
- PASS：128 个联合 p 值的 KS 均匀性 p>0.01，Bonferroni 后无联合 p<0.01/128；所有负对照联合 p<1e-6。否则 KILL（某 α 不精确则该 α 后续结果作废）。

## X2 288 语境 Qwen 面板成本（32 dev / 256 holdout）
- dev：每 (α,M∈{8,16,32}) 在 L∈{.25,.5,1,2,4} × B/M∈{1,1.5,2,3,4} 上按 dev 平均总抽数（naive 候选）选一个配置并锁定（out/dev-lock.json），holdout R=1024。
- 联合法总抽数 = E[候选数]·c_k + E[门抽数]；c_k 三档：naive 解析值；cftp(q_k) 实测均值（R=512，base15 阶段）；k=1 时 c=1。
- 对照：(a) 独立逐样本下界 floor_simple = M·(⌈α⌉−α)·Z_{α−1}/Z_α（α=1.5 即 0.5·M·Z_.5/Z_1.5，效率=1），以及更强的 floor_sup = M·E_q max((⌈α⌉−α+αq_Y)/p_Y, max_i αq_i/p_i)；(b) M× 单样本 Mendo(sample_old) 与 M× wald_il（α∈{2.25,2.75,3.5} 用 RB-18 E0 holdout R=4096 均值；α=1.5 用本次 base15 R=512）。
- 报：panel 平均比值（联合/对照），2000 次语境 bootstrap 95% CI，逐语境低于下界比例。
- 每个 α 判定（以 M=32、cftp 候选为主终点；8/16 为次要）：
  - PASS-floor：联合/floor_sup 比值 CI 上端 <1（打破任意独立重复的下界）。
  - PASS-practical：联合/min(M×Mendo, M×wald_il) CI 上端 <1。
  - KILL：联合/min(M×Mendo, M×wald_il) CI 下端 >1（比最好的独立重复更贵）。
  - 否则 INCONCLUSIVE。
- 预期（事前）：α=1.5 复现 CALM 上的优势；k≥2 时候选阶段（q_k）不共享，优势可能消失。

## X3 Dots 1.96×（α=2.75）全格重算
- 用审计导出的 joint_finite_panel.py 在 box 上跑，报 8 格全部比值、中位数、几何均值，以及 certificate 脚本口径。不选最优格。

## X4（有余力）全联合下界 12,750 vs ~39k 的数值收紧：仅在 X1/X2 完成后做，另写预注册。

## 附录 S2（13:01 EST 写定；此时只看过 S1 的 dev 锁定与 S1 holdout 汇总，S2 数据未产生）
S1 发现：dev 网格 B/M≤4 太窄——Dots 在 CALM 上用的是 M=32、B=1024（B/M=32）；α=1.5 的锁定落在网格边界。我的 jsim2 在 CALM 96 个半谱上用 Dots 配置（L=1,B=1024,R=128，无封顶）复现 39,334 抽（Dots 39,281），实现一致。
- S2 网格：L∈{1/16,…,8}（8 档）× B/M∈{1,1.5,2,4,8,16,32,64}；dev R=512；锁定改用 cftp 候选成本（主终点口径），holdout R=8192。
- α=1.5 基线（Mendo、wald_il）与 cftp_k2/k3 候选成本重跑 R=8192（S1 只有 512，尾部重，CI 宽）。
- 判定与 S1 相同（M=32、cftp 候选为主终点）；另因 min(·) 对噪声有向下偏，主对照改报 vs Mendo 和 vs wald_il 各自的比值，best=min 仅作次要。
- 负对照补测：D@3.5 4×10^6、D@2.75 2×10^6（S1 中 D@3.5 只有 p=0.0014，未达 <1e-6）。
- S1 结果保留不删，作为窄网格版本如实报告。

## X4 全联合下界数值收紧（13:03 EST 写定，计算前）
- 对象：CALM 48×2 半谱、α=1.5、M=32（与 Dots batch_lower.json 12,750 同口径，按有效率换算成原始抽数）。
- 方法：数据处理 + Wald 恒等式：任意（可自适应、可联合）对所有 p 精确的算法，E_p[V]·KL(p‖p′) ≥ KL(q^{⊗M}‖q′^{⊗M}) = M·KL(q‖q′)，故 E_p V ≥ M·sup_{p′} KL(q‖q′)/KL(p‖p′)（只需 E V<∞）。p′ 取指数倾斜族 p′∝p·e^{t h}：h = 按 p 排序前/后 m 原子集合指示、按 log p 分 64 箱的分段常数函数（局部极限=广义特征值 α²Var_q(h)/Var_p(h)）；t 网格 ±{1e-3…20}。
- 逐谱取 max(Part A 的 exact_lower_raw, 本界)，报 panel 平均及相对 39,334（我复现的简单法）的差距倍数。
- PASS（收紧有效）：panel 平均新下界 ≥1.2×12,750；否则 KILL（该方法族收不紧），如实报告。

## S3 M 扩展（13:06 EST 写定，S2 holdout 结果未看）
- α∈{1.5, 2.25}，M∈{64,128,256}；dev 网格 L∈{.25,.5,1,2} × B/M∈{4,8,16,32,64}，R=256，按 cftp 候选总抽数锁定；holdout R=2048。
- 报：联合/floor_sup、联合/(M×Mendo)、逐语境低于下界比例，看优势是否随 M 增长（比值随 M 单调下降则记 "scaling PASS"，否则 KILL）。

## S4 α=1.5 大 M（13:11 EST 写定，计算前）
- 动机：S3 中 α=1.5 M=256 首次对 M×Mendo 给出 CI 上端 <1（0.742 [0.636,0.854]），但仍高于 floor_sup（1.27×）。S4 用新种子独立重做 M=256，并扩到 M=512、1024。
- dev 网格 L∈{1/8,1/4,1/2,1} × B/M∈{4,8,16}，R=128；holdout R=1024；基线 M×Mendo 用 s2base（R=8192）。
- PASS-practical（M=256 复现）：新种子下 vs M×Mendo CI 上端 <1。PASS-floor：任一 M 下 vs floor_sup CI 上端 <1。否则如实报 KILL/INCONCLUSIVE。

## S5 α∈(1,2) 的其它点（13:16 EST 写定，计算前）
- k=1 时候选就是一次原始抽样，联合门最自然。α∈{1.25, 1.75}，M∈{32, 256}；dev 网格 L∈{1/8,…,2} × B/M∈{2,4,8,16}，R=256；holdout R=2048。
- 基线 M×Mendo、M×wald_il：holdout R=4096（新跑）。
- 判定同 S4：PASS-practical = vs M×Mendo CI 上端 <1；PASS-floor = vs floor_sup CI 上端 <1（floor 用 ⌈α⌉−α=0.75/0.25）。

## S6 整数 α=2 对照（13:22 EST 写定，计算前）
- 目的（按评审 part 3）：整数 α 处批量不应带来超常数增益。α=2 的独立精确基线 = cftp(q_2)（s2base，R=8192，单输出成本 c_2）。联合门在 b=0 处退化，所以从两侧逼近：α∈{1.9, 1.99}（k=1）与 α∈{2.01, 2.1}（k=2，候选=cftp_k2），M∈{8,32,128}；dev 网格 L∈{.25,.5,1,2} × B/M∈{1,2,4,8}，R=256，按 dev 总抽数锁定；holdout R=1024。
- 报：单输出成本 联合/c_2（α→2±）；c_2 与 α=2 的批量下界 M·2·max_i q_i/p_i（Part A 在整数处只剩此项）之比随 M 的变化。
- 预期/判定：若 α=2.01 时联合/c_2 ≥0.95（CI 下端），且该比值不随 M 下降（M=128 对 M=8 的差 <5%），记 "integer control PASS"（批量在整数处无增益，与张量化一致）；否则如实报告。

## N1 原生参考直方图（GPU；13:36 EST 写定，任何数据前）
- 启动条件：六臂 holdout（PID 47635）结束或崩溃，且约 10 分钟内 Dots/Codex 没有排新 GPU 任务。绝不杀 Dots 进程。
- 实验：CALM-L，与六臂同一前缀、后端和 Oracle（calm_native_exact_groups.panel 的 16 dev + 48 holdout = 64 语境），种子 seed('native-ref-hist-v1', id)。每语境 2^20 物理 raw 行，只存 sha256(word)[:16]→计数、raw、valid。每语境一个原子文件，已存在就跳过；每 15 分钟同步一次。脚本 nhist/native_hist.py。
- 注：六臂实验用的是 CALM-L 而不是 Qwen，所以这里按六臂口径用 CALM-L。
- 分析（CPU）：插值估计 v̂、λ̂=Ẑ_{1.5}^{1/1.5}、Ŵ_M（M=8/32/128）、F̂=0.5·M·Ẑ_{.5}/Ẑ_{1.5}/v̂（附拆半估计与 Good–Turing 未见质量）。在 p̂ 上用 jsim2 回放 simple（α=1.5，L=1，B=1024，以及 B=32M），R=1024。
- PASS：M=32 时 simple/F̂ 的语境 bootstrap CI 上端 <1，且比值随 M（8→32→128）单调下降。KILL：M=32 时 CI 下端 >1。否则 INCONCLUSIVE。
- 风险说明：p̂ 是 2^20 次经验分布，F̂ 只对“以 p̂ 为真分布”严格；对真 p 的保守性依赖 Jensen 论证和尾部修正，必须单独标注。

## A1 档案 CALM 的 M 规模（13:54 EST 写定）——N1 的 CPU 代理
- 96 个 CALM 档案半谱，用与 N1 相同的 analyze_nhist.py，R=256：simple 在 (L=1, B=1024) 与 (L=1, B=32M) 下，M=8/32/128 对 F̂ 的比值。判定同 N1（以 M=32 为主，看 8→32→128 是否单调下降）。档案结果不能替代 N1。

## A2 有限样本截断对照（13:58 EST 写定，计算前）
- 动机：A1 中档案 CALM 的 Good–Turing 未见质量均值为 0.357，而在 Qwen 真 p（全词表）上，α=1.5 的 simple/floor 都 >1。假设：档案中的 0.605 部分来自经验分布截断了稀有尾。
- 做法：取 64 个 Qwen holdout 语境（按 id 排序取前 64），每个从真 p 抽 32,768 次（与 CALM 档案半谱同量级），以及 2^20 次，得到 p̂，用同一个 analyze_nhist.py（R=256）计算 simple/F̂。真 p 的对照值取 S2/S4 的同语境结果。
- 判定：若 2^15 p̂ 上 M=32 的比值 CI 上端 <1，而真 p 上 >1，记“截断伪影 CONFIRMED”；若 2^15 p̂ 上比值也 >1，记 REJECTED。2^20 一档用来看 N1 的分辨率是否够用。

# 第二轮（14:06 EST 起）

## SA 六臂 holdout 独立结算（14:06 EST 写定；已知的只有 holdout-status 里的交付计数，还没看分片）
- 数据：G4 `dev/native-host-simple-v1/holdout/*.json.gz`，48 个语境 × 6 臂 × 4 次，已核对 sha256。
- 主交付：termination=complete、raw_physical ≤65,536、elapsed ≤4 s，三条同时满足；否则记为弃权（不按幸存者算均值）。次要口径：131,072 行加 4 s。
- 指标：
  - 每臂交付率，以及语境 bootstrap（2000 次）CI；
  - simple 对 weighted_prefix、vector_mendo_c、vector_mendo 的配对交付差；
  - 含 cap 罚的成本 min(raw_physical, 65,536)，配对的语境均值比；
  - 双方都交付的组上的 raw 比（次要，有选择偏差）；
  - 未交付原因分类：draw cap 还是 4 s，以及 elapsed 与 raw 的分布。
- 再用 Dots 的 analyze_calm_native_groups.py 跑同一批数据，比较两边的结论。
- 可用性判定：simple 主交付率 ≥50% 且对比臂 ≥30%，才认为“新鲜 CALM 成本比较”可用；否则只能作为交付率或墙钟证据。

## S7 区域图（regime map；14:07 EST 写定，计算前）
- 合成族 62 个：
  - Zipf p_i∝i^{−s}，s∈{0, .5, .8, 1, 1.2, 1.5, 2}，N∈{2^6, 2^8, 2^10, 2^12, 2^14}；
  - 头尾混合：(1−τ)·Zipf(s, 64) + τ·Uniform(N)，s∈{.8, 1.2, 2}，τ∈{.05, .2, .5}，N∈{2^10, 2^12, 2^14}。
  - 每个分布 × α∈{1.25, 1.5, 1.75, 2.25} × M∈{8, 32, 128}。
- 联合法：jsim2，在 16 个 (L, B/M) 配置上用种子 A（R=64）调参，用独立种子 B（R=512）评估；α=2.25 的候选成本取 naive 解析值（是上界，如实标注）。
- 目标量：y = 联合/floor_sup；“联合打破独立下界”定义为 y<1。
- 候选预测量（从 p 直接算）：
  - G = (M/λ + W_M)/(M·R)，其中 λ=Z_α^{1/α}，R=Z_{α−1}/Z_α，即理论给出的联合/独立成本比尺度；
  - Z_{.5}/Z_{1.5}；N_eff=1/Σp²；熵；
  - n=2^15 时的 Good–Turing 未见质量（期望值 Σp(1−p)^n）；
  - λ；M。
- 规则拟合：对每个单变量预测量取最优阈值（按 log 尺度扫描），用合成的一半（按分布名哈希分折）训练，另一半测试；再在外部面板上验证：CALM 档案 96 个半谱（A1，M=8/32/128，α=1.5），以及 Qwen 256 个语境（S2/S3/S4/S5，α=1.25/1.5/1.75/2.25，各 M）。
- 报告：每个预测量的留出准确率；最好的规则及其阈值；在外部面板上的准确率。PASS = 某个单一标量在合成留出集与两个外部面板上的准确率都 ≥85%。

## SC α≥2.25 共享 q_k 阶段：链式两钟门（14:10 EST 写定）
- 构造（chain/jsim3.cpp）：候选只是一次原始抽样（k=1，完全共享流），然后串联 G 个两钟门，每个门的指数 b=(α−1)/G<1。由同标签 FIFO 的队首票据在共享 rate-1 标记流上依次执行（每个门都从上一个门的结束时刻开始，用新增量），接受概率 ∝x^{Gb}=x^{α−1}，输出 q_α。整数部分因此不再需要逐槽的 q_k 抽样。
- 已知信息（写定前的探针，如实披露）：6 个 holdout 语境、α=2.75、M=32 时，最优配置的成本约为 jsim2 的 1.8–2 倍、wald_il 的约 5 倍。
- 正式检验：
  - 精确性：4 个小分布 × α∈{2.25, 2.75, 3.5} × G∈{2,3,4}（要求 b<1）× M∈{2,3}，每格 3×10^5 次，看全联合 χ² 的 KS 和负对照。
  - 成本：用 Qwen dev 的 32 个语境在 G∈{2,3,4} × L∈{.25,.5,1,2,4} × B/M∈{1,2,4} 上调参（R=64），再在 64 个 holdout 上评估（R=256），M=32，α∈{2.25, 2.75}，对照 M×wald_il、M×Mendo 和 jsim2(cftp)。
- KILL：不精确，或者对 min(M×wald_il, M×Mendo) 的比值 CI 下端 >1。PASS：CI 上端 <1。

## S8 区域规则的跨族验证集（14:13 EST 写定，S7 分析结果出来之前）
- 族：Dirichlet(β) 随机分布，β∈{.05, .2, 1, 5}，N∈{2^8, 2^11, 2^14}，各 3 个种子；对数正态权重，σ∈{.5, 1, 2, 3}，同样三个 N，各 2 个种子。共 60 个分布 × α∈{1.25, 1.5, 1.75} × M∈{8, 32, 128}。
- 流程与 S7 相同：种子 A 调参，种子 B 评估。S7 拟合出的规则在这里只做测试，不重新拟合（跨族留出）。

## S9 — confirmatory regime-rule test + α-boundary map (written 14:31 EST, before launch)
Frozen rule (fitted on S7 train fold only, chosen post hoc after S7/S8/Qwen, so this is the confirmatory test):
  HYBRID: α≤1.25 → joint simple beats floor_sup; α=1.5 → beats iff G=(M/λ+W_M)/(M·R) ≤ 0.463 (logG ≤ −0.7696); α≥1.75 → never beats.
  PER-α logG: thresholds logG ≤ −0.4424 (α=1.25), ≤ −0.7696 (α=1.5), never (α≥1.75).
Data: 40 new distributions (Zipf with exponential cutoff, geometric, fresh-seed Dirichlet, step+flat background), α∈{1.1,1.25,1.375,1.5,1.625,1.75,1.9}, M∈{8,32,128}; same tuning protocol as S7 (tune on seed s7t, evaluate 512 reps seed s7e). 840 cells, 25 workers, nice 19, CPU only.
PASS: both rules ≥85% accuracy on α∈{1.25,1.5,1.75} cells AND beat the trivial "never" baseline by ≥10 pp. KILL: <75% or no lift over trivial.
Descriptive: fraction of cells beating floor vs α (boundary between 1.5 and 1.75), best per-α G threshold at 1.1/1.375/1.625/1.9.

## S10: large-R coverage test of the Qwen "joint < floor" cells (written 14:44 EST, before launch)
Motivation: coverage diagnostic (qwen_coverage.json). In the existing Qwen cells (R = 8192 reps, M = 32), the tail of labels with cumulative q-mass < 5/(R·M) holds a median 70% (α = 1.25) and 42% (α = 1.5) of floor_sup. Against the floor restricted to covered labels, joint beats in 0.2% / 0.1% of cells, against 67% / 20% for the full floor. Hypothesis H_art: the apparent Qwen beats are MC under-coverage artifacts.
Design: 32 holdout Qwen contexts (sorted ids[:32]), M = 32, locked configs (α = 1.25: L = 0.25, B/M = 16 from s5dev-lock; α = 1.5: L = 1, B/M = 2 from s2dev-lock). R = 2^20 at α = 1.25 and R = 2^22 at α = 1.5, in 2^16-rep chunks with distinct seeds. At these R the uncovered fraction drops to about 18% and 9%.
Outputs per context: mean ± SE at R = 2^16 (first chunk) vs full R; y = mean / floor_sup; aggregate ratio Σ joint / Σ floor_sup with a context-bootstrap CI.
ARTIFACT (KILL of the Qwen-beat claim): aggregate y at full R ≥ 1, or the CI upper bound ≥ 1 with the context mean rising ≥ 15% from R = 2^16 to full R.
REAL: aggregate y upper CI < 1 at full R and fewer than 25% of contexts move from y < 1 to y ≥ 1.
Otherwise INCONCLUSIVE.

## S11: true joint vs exact cftp-Mendo across M on Qwen (written 15:12 EST, before launch; queued to start after S10 exits)
Basis: the cost of sample_old (cftp-Mendo) for 1 < α < 2 is exactly E = (1 + Z_b)/Z_{1+b} per output, b = α − 1, because the Mendo coin's E[flips] = p^{b−1}. Checked against simulation on 3 small distributions: 4.462 vs 4.449, 4.619 vs 4.616, 3.762 vs 3.743. The R = 8192 Mendo sims on Qwen come out at a median 0.52× the exact value (under-coverage).
Design: 32 Qwen holdout contexts (ids[:32]); 16 for α = 1.25, M = 256. Dev-locked configs: 1.5/8 (1,4); 1.5/128 (1,8); 1.5/256 (0.25,8); 1.75/32 (0.5,2); 1.75/256 (0.5,2); 1.25/256 (1,4). R·M ≈ 2^26–2^27, except 1.25/256 at R = 2^16. Chunks of 2^16, launched round-robin. S10 supplies 1.5/32 and 1.25/32.
Primary metric: aggregate Σ joint / Σ (M·Mendo_exact), with a context-bootstrap CI, by (α, M).
PASS ("joint truly beats independent Mendo, with gains growing with M"): α = 1.5 upper CI < 1 at every M ∈ {8, 32, 128, 256}, and the point ratio is non-increasing from 8 to 256.
KILL: the α = 1.5 point ratio is ≥ 1 at M ≥ 32.
Also reported: joint / floor_sup, and the uncovered-tail share at the R used.

## N2: native reference histogram on 192 further fresh CALM contexts (GPU; written 15:29 EST, before launch)
- Contexts: the panel construction from G.panel (same rules, pools and disjointness), sliced fresh[64:256]. These are disjoint from the six-arm panel and from N1; the script asserts that fresh[:64] reproduces G.panel exactly. If the pool has fewer than 256, use whatever exists and report the count.
- Protocol: identical to N1. CALM-L via Dots' backend (read-only import, same overlay), seed seed('native-ref-hist-v1', id), 2^20 physical raw draws per context, only sha256(word)[:16]→count stored. One atomic file per context in /content/g4calm/nhist2; resumable. Stop at once if Dots queues GPU work: by design the launcher only starts when no GPU compute process and no calm-py312 process exist. Never kill Dots.
- Analysis (CPU), the same analyze_nhist.py as N1, plus a coverage diagnostic (share of F̂ in the cumulative tail with q-mass < 5/(R·M)) and the exact cftp-Mendo cost on p̂ ((1+Z_.5)/Z_1.5 per output).
- Primary: N2 alone as a replication of N1, and N1+N2 pooled (256 contexts). simple/F̂ at M = 8/32/128 with a context-bootstrap CI; simple/Mendo_exact at M = 32.
- PASS / KILL: same as N1 (PASS if M=32 CI upper < 1 and the ratio decreases monotonically over 8→32→128; KILL if CI lower > 1). Replication succeeds if N2's M=32 point estimate lies inside N1's 95% CI.

## N2-C: confirmatory test of the batch phase-transition claim on fresh CALM (written 16:39 EST, before analysing any N2 context beyond the first 36)
- Honesty note: at 16:20 I already analysed N2's first 36 contexts (ids in nhist2/seen36_ids.txt; M=128 simple/F̂ = 0.683). Those 36 are EXCLUDED here. The confirmatory set is the remaining N2 contexts (up to 156; fresh[64:256] minus seen36), which nobody has analysed. N1 (64) and seen36 serve only as exploratory/dev.
- Frozen pipeline: analyze_nhist.py (α = 1.5, L = 1, R = 1024, B ∈ {1024, 32M}, taking the per-context minimum of the two B settings, exactly as in N1's nhist_extra.py) plus nhist_extra.py (exact Mendo, coverage). Extended to M ∈ {8, 32, 128, 512} using the same code path; M = 512 uses B = 32M and R = 256 because of cost.
- Floor: F̂ = floor_simple on p̂ (0.5·M·Ẑ_.5/Ẑ_1.5/v̂), the independent-repetition floor used in N1. It is a lower bound for the simple-type independent family. The "ANY independent algorithm" floor is floor_sup; it is reported as a secondary endpoint, computed the same way.
- PRIMARY: M = 128, aggregate simple/F̂ with a 2000× context-bootstrap. PASS iff the 95% upper bound < 1. KILL iff the lower bound > 1.
- SECONDARY: (a) M = 512, same rule. (b) Slope of log(aggregate ratio) vs log M over {8, 32, 128, 512}: least squares plus a bootstrap CI; the claim "advantage grows with M" needs the slope CI upper bound < 0. (c) M = 128 simple/floor_sup. (d) The same against exact Mendo.
- Caveat fixed in advance: p̂ is an empirical 2^20-draw law; the claim holds for p̂ as the target distribution, and the tail conservativeness argument is separate.

## N3: generality on a second model, CALM-XL (GPU; written 16:46 EST, before any XL data)
- Model: cccczshao/CALM-XL at the revision pinned in Dots' backend (c02d00a9…), same autoencoder, transformers 4.43 overlay. It downloads into MY HF_HOME=/content/g4calm/hf with metadata in /content/g4calm/n3meta, so Dots' cache and dirs are untouched.
- Contexts: fresh[256:320] from the same panel construction, 64 LAMBADA contexts, disjoint from the six-arm panel, N1 and N2. Same Oracle/prefix protocol, 2^20 raw draws per context, seed seed('native-ref-hist-v1', id), hashed counts only. Sharded workers with locks, resumable, under the same yield watchdog (any non-mine calm-py312 or GPU process → SIGTERM mine).
- Analysis and criteria: identical to N2-C. PRIMARY M = 128, aggregate simple/F̂ with a context bootstrap; PASS iff the upper 95% bound < 1, KILL iff the lower bound > 1. Secondary: M = 512, the log-log slope over {8, 32, 128, 512}, floor_sup, exact Mendo.
- A domain shift (non-LAMBADA prompts) is NOT included: the only prepared non-LAMBADA set on the box is Dots' sealed WikiText holdout (frozen/*.private.json), which I will not touch.

## N4: CALM-XL replication set, fresh[320:387] (GPU; written 17:37 EST, before launch; starts when N3 finishes)
- Same script, settings and watchdog as N3. Contexts are fresh[320:387], the remaining 67 of the 387-context fresh pool, disjoint from everything else. Purpose: an independent XL replication, so the second-model claim does not rest on one 64-context set.
- Criteria as in N3/N2-C: PRIMARY M = 128 aggregate simple/F̂; PASS iff the upper 95% bound < 1; replication holds if the N4 point estimate lies inside the N3 CI.

## A3: α-generality on native p̂ (CPU, box; written 17:37 EST)
- Native histograms are α-independent, so the N1 64 contexts (exploratory) are rerun at α ∈ {1.25, 1.75}, M ∈ {32, 128, 512}, L = 1, B = 32M, R = 256, against floor_sup and floor_simple.
- Prediction from the S7–S9 regime rule (frac α ≥ 0.75 never beats; α = 1.25 beats more easily): at α = 1.75 the ratio is > 1 at every M; at α = 1.25 it is below α = 1.5's ratio at each M. This is exploratory; no PASS/KILL.

## N5: tail sensitivity of p̂ with 4× deeper histograms, CALM-L (GPU; written 18:19 EST, before launch, no N5 data yet)
- Why: N2-C's caveat is that p̂ is an empirical 2^20-draw law. If unseen or rare tail words matter, the batch advantage could be an artefact of truncating the histogram. This test measures that directly.
- Contexts: the first 32 contexts of the N2 confirmatory set, in fresh order (fresh[64:256] minus seen36). Model CALM-L, same backend, prefix and Oracle as N2. RAW = 2^22 physical raw draws per context. New seed tag G.seed('native-ref-hist-v1-r22', id), independent of N2's draws. Only hashed counts are stored. Script: /content/g4calm/nhist5/native_hist4.py, with the same lock and watchdog setup (the name matches the watchdog pattern). 16 workers.
- Analysis: the frozen N2-C pipeline (analyze_nhist R=1024, α=1.5, L=1, per-context min over B; nhist_extra) on the 2^22 p̂, compared with the same 32 contexts' 2^20 p̂ from N2. The statistic is the paired ratio of ratios Q = agg(simple/F̂)[2^22] / agg(simple/F̂)[2^20] at M=128 and M=32, with a 2000× paired context bootstrap. Also reported: the mass of labels first seen at 2^22, and the change in Ẑ_.5/Ẑ_1.5.
- Criteria (M=128): ROBUST iff the 2^22 aggregate upper 95% bound is < 1 AND the CI of Q includes values ≤ 1.10. FRAGILE iff the 2^22 lower 95% bound is > 1, or the lower bound of Q is > 1.25. Otherwise INCONCLUSIVE.

## N6: deep native histograms, 2^24 draws, on 8 N1 contexts that span tail heaviness (GPU; written 19:05 EST, before launch, no N6 data yet)
- Requested by the parent at 19:02. Question: do the large-M floor beats on p̂ survive a finer p? The real tail and singleton mass is measured directly.
- Contexts: 8 CALM-L contexts from N1 (fresh[:64]), picked at sorted Good-Turing-unseen ranks 0, 9, 18, 27, 36, 45, 54 and 63:
  - lambada-00475 (GT unseen 0.031), 02954 (0.071), 03230 (0.096), 03361 (0.129), 02107 (0.150), 01901 (0.157), 01414 (0.170), 02870 (0.226).
  - Chosen by the N1 GT statistic only, before any N6 data.
- Draws: 2^24 physical raw draws per context, run as 8 independent parts of 2^21. Part k uses seed G.seed('native-ref-hist-v1-deep24-p<k>', id). Counts are summed over parts. Same backend, prefix and Oracle as N1, and the same hashed-label format. Script /content/g4calm/nhist6/native_hist4.py, with the lock and yield watchdog as before. Runs alongside N5. 2^25 only if time allows (it will not before 20:15).
- PRIMARY: at M = 1024, compare aggregate simple/floor (floor_simple F̂ and floor_sup, both reported) on the 2^24 p̂ with the same 8 contexts' 2^20 p̂ (N1). Use α = 1.25 and α = 1.5, mscale_a.py pipeline: L = 1, B = 32M, R = 256, 2000× context bootstrap over the 8 contexts.
- PASS iff the α = 1.25 ratio on the 2^24 p̂ has an upper 95% bound < 1 (stays below the floor). α = 1.5 below 1 is reported as secondary. KILL iff the α = 1.25 lower bound is > 1. With n = 8 the CI is wide, so the per-context change ratio (2^24 / 2^20) is also reported, plus the deep GT unseen mass, the singleton fraction and the label count.

## N7: depth convergence, CALM-L (GPU; written 20:14 EST, before launch; no N7 data)
- Requested by the parent at 20:12.
- Contexts:
  - The 8 N6 contexts.
  - Plus 8 more N1 contexts at sorted-GT ranks 4, 13, 22, 31, 40, 49, 58 and 61 (ids in nhist7/ids_extra.txt), used only if capacity allows.
- Draws: independent 2^21 parts, seed G.seed('native-ref-hist-v1-deep24-p<k>', id), continuing N6 at k = 8, 9, …. Checkpoints are 2^24 (k < 8), 2^25 (k < 16) and 2^26 (k < 32). Every part is its own file, so a drop loses at most the parts in flight.
- Priority order (all workers walk one global list via locks):
  1. N6 contexts k 8–15
  2. extra contexts k 0–7
  3. N6 contexts k 16–31
  4. extra contexts k 8–15
- PRIMARY: aggregate simple/floor_sup at α = 1.25 and M = 1024, as a function of depth N ∈ {2^20, 2^21, …, deepest}. Lower depths are nested binomial thinnings of the deepest merged histogram, and the native 2^20/2^24 values are reported too.
  - Pipeline: mscale_a (L = 1, B = 32M). R = 256 at M = 1024, R = 64 at M = 4096, R = 16 at M = 16384.
- Extrapolation model (fixed now): ratio(N) = a − b·N^(−c), with b > 0 and c ∈ (0, 2). Fit by least squares on log2-spaced depths; the context bootstrap (1000×) refits the model.
- Decision for α = 1.25, M = 1024:
  - **PASS** iff the bootstrap upper 95% bound of the asymptote a is < 1.
  - **KILL** iff that upper bound is ≥ 1.
  - If the fit is not identified (c at a boundary), report "no convergence" and treat it as KILL.
- Secondary: α = 1.5 at M = 1024; M = 4096 and 16384 at α = 1.25 and 1.5 at the deepest checkpoint.
- **N7 amendment (20:50 EST, before any N7 part completed: 0 files).** Dots preempted the GPU at 20:25 and again at 20:45, and each time the 2^21 parts were about 12–16 min in and every in-flight part was lost. To bound the loss, N7 parts become 2^20 draws:
  - Indices q in 2^20 units; seed G.seed('native-ref-hist-v1-deep-q<q>', id).
  - The N6 contexts continue at q = 16…31 (→ 2^25) and q = 32…63 (→ 2^26), because N6's 8×2^21 = 2^24 = q 0…15. The extra contexts use q = 0…15 (→ 2^24), then q = 16…31 (→ 2^25).
  - 14 workers. Everything else is unchanged.
- N7 amendment 2 (21:37 EST): priority reordered to put the PRIMARY 2^26 depth first: N6 contexts q32–63 now come before the extra contexts. Seeds and parts are unchanged. About 12 extra-context parts (q0–1) were already done and are kept.
