"""usage: make_report_p01.py <phase0_summary.json> <phase1.json> <out_dir_phase0> <out_dir_phase1> <provisional 0/1> <N_total_problems>"""
import json, sys
p0 = json.load(open(sys.argv[1])); p1 = json.load(open(sys.argv[2])); d0, d1 = sys.argv[3], sys.argv[4]; prov = sys.argv[5] == '1'
f3 = lambda x: 'NA' if x is None else f'{x:.3f}'
N = p0['N']; g = p0['gate']
tag = f"（临时：只有 {N}/60 题满 64 条样本）" if prov else ''
L = ['# 阶段 0 报告：7B AIME 检查', '']
L.append(f"**结论：{g['verdict']}{tag}。**")
L.append(f"- 已完成题数 N={N}（每题 64 条样本，Qwen2.5-7B-Instruct 4-bit，温度 1）；top_mass<0.5 的题占 {f3(g['share_lt05'])}（门槛 ≥0.40：{'满足' if g['share_ok'] else '不满足'}）；该档在 k=4、k=5 的 r 中位数分别 {f3(g['dispersed_median_r_k4'])}、{f3(g['dispersed_median_r_k5'])}（PASS 要求任一 ≤0.667）；全体中位 r 在 k=4、k=5 为 {f3(p0['by_k']['4']['overall_median'])}、{f3(p0['by_k']['5']['overall_median'])}（KILL 要求两者 ≥0.9 且分散档中位数都 ≥1.0）。")
if prov:
    L.append(f"- **这是临时结论**：生成任务还没跑完（题序是 2024/2025-I/2025-II 交错的，已完成的题看起来是近似随机的子集，但没有证据证明这一点；末尾 3 个 k=2..8 的 r 在 N 增大后可能移动）。复跑命令见文末。")
L += ['', '## 数据与口径', '- 池：`~/a1_pools/pools/qwen2.5-7b-instruct-4bit/aime60_n64.jsonl`（2026-12-02 09:44 EST 起跑，只读；对拷贝评分，`score_pool.py`，math-verify）。只用满 64 条的题。',
      '- 逐题经验分布：correct 合并为 CORRECT，错误按提取答案字符串分标签，无提取答案为单例（与 PREREG、7B MATH500 成本门同口径）。',
      '- r = ours/min(CFTP, 拒绝)；ours、CFTP 自适应 MC 到 SE/mean≤5%（200–20000 次），拒绝为闭式。', '', '## 结果（k=2..8，按 top_mass 分档的 r 中位数；括号为该档赢（r<1）的比例）', '']
L.append(open(sys.argv[1].replace('.json', '.md')).read())
L += ['', '## 说明', '- 对照：7B MATH500（500 题）的同口径结果是 k=2..5 全体中位 r = 1.096/1.064/1.000/1.000（KILL），top_mass 中位数 0.9375。',
      '- 门槛是预注册的，没有改动；判决只看上面三条。', '', '## 复现', '```', '# M4：对运行中的池拷贝并评分完成的题（只读源文件）', 'python3 ~/a1_rescue/work/score_complete.py',
      '# 盒子：成本 MC 与汇总', 'python src/cost_pools.py --pool 7b_aime64 --src <aime60_n64_complete.scored.jsonl> --outdir results7b_aime --workers 6', 'python src/phase0_summary.py results7b_aime/cost_7b_aime64_singleton.jsonl results7b_aime/phase0_summary', '```']
open(d0 + '/REPORT.md', 'w').write('\n'.join(L) + '\n')
# ---------- phase 1 ----------
G = p1['gate']; b = p1['by_k']
L = ['# 阶段 1 报告：集中度判据（理论能否预测输赢）', '']
beat = all(b[k]['topmass_rule']['acc'] >= b[k]['pr_v2']['acc'] for k in ('4', '5'))
L.append(f"**结论：{G['verdict']}（按预注册门槛）{tag}。**")
L.append(f"- 门槛在 k=4 与 k=5 上都要求 Spearman≥0.6 且准确率≥80%。实测（主预测 V2，样本外，常数来自 B0）：k=4 Spearman={f3(b['4']['pr_v2']['spearman'])}、准确率={f3(b['4']['pr_v2']['acc'])}；k=5 Spearman={f3(b['5']['pr_v2']['spearman'])}、准确率={f3(b['5']['pr_v2']['acc'])}。")
L.append(f"- **理论预测并不比只用 top_mass 的简单规则更好**：top_mass 规则（阈值来自 B0）在 k=4、5 的准确率为 {f3(b['4']['topmass_rule']['acc'])}、{f3(b['5']['topmass_rule']['acc'])}（理论 V2：{f3(b['4']['pr_v2']['acc'])}、{f3(b['5']['pr_v2']['acc'])}），top_mass 与 r 的 Spearman 为 {f3(b['4']['topmass_rule']['spearman_top_vs_r'])}、{f3(b['5']['topmass_rule']['spearman_top_vs_r'])}（理论 V2：{f3(b['4']['pr_v2']['spearman'])}、{f3(b['5']['pr_v2']['spearman'])}；top_mass 与 r 是正相关，预测 r 与 r 也是正相关）。{'理论在这两个 k 上都不优于单特征规则。' if beat else '理论在至少一个指标上优于单特征规则，详见下表。'}")
L.append("- **相关性主要来自池与池之间的差异**：合并四池后 Spearman 达到门槛，但分池看（见下）7B MATH500 内部 k=4、5 的 Spearman 只有 " + f"{f3(p1['by_k_pool']['4|7B_math500']['pr_v2']['spearman'])}、{f3(p1['by_k_pool']['5|7B_math500']['pr_v2']['spearman'])}。这是预注册门槛所用的合并口径，我没有改；判读时要把这一点考虑进去。")
L.append("- 多数类基线：k=4、5 的赢率为 " + f"{f3(b['4']['win_rate'])}、{f3(b['5']['win_rate'])}，V2 准确率比多数类基线高 {b['4']['pr_v2']['acc']-b['4']['majority_acc']:+.3f}、{b['5']['pr_v2']['acc']-b['5']['majority_acc']:+.3f}。")
L += ['', '## 做法', '- 预测量来自 `exact_monomial_instance_optimality_full.md` 定理 1（单源 p^k）：A(n)=C(kn,k)，g(c)=C(c+k,k)−C(c,k)，B(n)=E max_x g(C_x)（Poisson 化），τ=min{n: A(n)Z≥16B(n)}（dyadic）。V2（主）：pred_ours=κ_τ,k·k·τ；V1（次）：plug-in 期望成本 κ\'_k·Σ_j k n_j Π(1−P)，P_n=AZ/(AZ+B)。pred_rej 为闭式；pred_CFTP=κ_CFTP,k·μ_k，μ_k 为首次 k 重碰撞期望时间（精确积分，核对：公平硬币 k=2 为 2.5，均匀 N=10⁴ k=2 为 126.0）。',
      '- κ、θ_k 只在 B0（Monkey Business，5 个模型×128 题×7 个 k）上校准，见 `phase1/b0_calibration.json`；V2 是看 B0 相关性后选的主预测，选择发生在看任何 Qwen 池预测之前（协议已提交）。',
      '- 四个池：1.5B MATH500（500 题）、1.5B AIME（60 题）、7B MATH500（500 题）、7B AIME（N=%d 题%s）。实测 r 沿用已有成本 MC。' % (N, '，临时' if prov else ''), '', '## 结果（合并四池；V2=主预测，V1=次预测）', '']
L.append(open(sys.argv[2].replace('.json', '.md')).read())
L += ['', '## 局限', '- 预测量是定理的逐实例量，定理只给出到常数的上下界（下界常数很小），所以必须校准 κ；校准后预测的是「相对尺度」。', '- 实测 r 本身有 MC 噪声（SE≤5%/源），r≈1 附近的赢/输标签有噪声；去掉 0.95–1.05 的模糊格子后的准确率在上表。', '- k=2、3 几乎全输（赢率 0.4%/7.5%），只报告不入门槛。']
open(d1 + '/REPORT.md', 'w').write('\n'.join(L) + '\n')
