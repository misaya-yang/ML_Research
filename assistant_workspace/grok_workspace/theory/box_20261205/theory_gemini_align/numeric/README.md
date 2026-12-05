# numeric/ 索引（全部在 box 上 nice 19 运行）
- k1lib.py, run_k1_tail.py → k1_tail_N262144_*.json, run_k1_tail_*.log：k=1 回执算法 P(T>n) 精确生成函数（无 MC），n 到 2^18；无限 Zipf / K=2^20 / V=1e5。复现了旧 dp1（0.68433、0.26096）。
- receipt_wald_zipf_tv.cpp（回执原样拷贝 sha256 29132de7…）→ receipt_wald.so；receipt_mc.py；receipt_module2_vs_exact.txt（24 格）。
- k2_pred.py, run_k2_mc.sh → k2_mc_theta0.8.jsonl：α=2.75 回执 MC 与单跳预测。
- cftp_lazy_check.py → cftp_lazy_check*.json/log；receipt_cpp_meanT_V2000.txt；receipt_cpp_chi2_V2000.txt。
- image_cost_check.py → image_cost_check.json：ICLR 臂精确恒等式、Image 臂上界。
- zlb_check.py → zlb_check.json：Z(1)、定理 G 常数与小实例精确核对。
- lemmaM_check.py → lemmaM_check.json：Le Cam、引理 M。
- blocksplit_check.py → blocksplit_check.json：块拆分 vs 单次拟合墙。
- seqM_check.py → seqM_check.json/log：M 次顺序截断的精确联合失败概率。
- receipt_simple_joint_gate.cpp（回执原样拷贝 sha256 df19352c…）, d7_check.py → d7_check.json/log。
- p7/exact_chain.py → exact_chain.json：块分布、细致平衡、CFTP 输出律、惰性门逐轮律，全部 Fraction 精确；含 3 个错误变体的检验力。
- p7/diff_test.py（+ mt64.py, mtcheck.cpp）→ diff_test.json：T1 C++ ≡ Python 逐位；T2 惰性 ≡ 急切逐路径。t2_power.py：检验力。
- p7/dfs_code.py → dfs_*.log：原封代码概率树枚举（区间弱，仅作附带证据；2–5 号作业被我手动停止）。

## p7/iclr_cost_check.py、p7/uniform_frac_scale.py（2026-12-05 11:20 EST）
- iclr_cost_check：用 Fraction 精确复现 ICLR #31517 的成本（Prop 12：5、33/2、93/2；B.3：26/9、225/91、50/7），全部恒等；均匀 n=2^20 的 MC 为 3457±33，论文为 3422。
- uniform_frac_scale：均匀输入、α=2.75 时 Image 与复刻的 §8 臂比较，n=10^3/10^4/10^5 的比值为 0.151/0.085/0.040。详见 ../ICLR_FULLTEXT_CHECK.md。
