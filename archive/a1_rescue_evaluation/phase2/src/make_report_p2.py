"""Builds phase2 REPORT.md (Chinese) from cost_results.json, approx_results.json, vci_results.json, p20_results.json"""
import json, sys
D = '/workspace/a1_rescue/p2/'
cost = json.load(open(D + 'cost_results.json')); approx = {r['name']: r for r in json.load(open(D + 'approx_results.json'))}
vci = json.load(open(D + 'vci_results.json')); p20 = json.load(open(D + 'p20_results.json'))
C = {(r['name'], r['S']): r for r in cost}
f3 = lambda x: 'NA' if x is None else (f'{x:.3g}' if abs(x) < 1e-3 or abs(x) >= 1e4 else f'{x:.3f}')
f1 = lambda x: 'NA' if x is None else f'{x:,.1f}'
gate_names = ['a_varsel_p12', 'b_mixture_partition_m9', 'c_conflict_grid']
L = []
rows = []; nsat = 0
for n in gate_names:
    r = C[(n, 2)]; ap = approx[n]['approx']['1000']
    c1 = r['ratio_A1_over_cheapest'] <= 0.5
    tvmin = min(ap['hist_prod_TV'], ap['consensus_TV']); c2 = tvmin >= 0.05
    sat = c1 and c2; nsat += sat
    rows.append((n, r, ap, c1, c2, sat))
verdict = 'PASS' if nsat >= 2 else ('KILL' if nsat == 0 else 'INCONCLUSIVE')
L.append('# 阶段 2 报告：子后验合并试点\n')
L.append(f'**结论：{verdict}（S=2 的三个问题里满足 C1∧C2 的有 {nsat} 个，PASS 要求至少 2 个）。**\n')
for n, r, ap, c1, c2, sat in rows:
    L.append(f"- {n}: A1 成本 {f1(r['A1']['mean'])}，最便宜精确基线 {f1(r['cheapest_exact_baseline'])}（配对拒绝 {f1(r['rejection_closed'])}，CFTP {f1(r['CFTP']['mean'])}），比值 **{r['ratio_A1_over_cheapest']:.3f}**（C1 要求 ≤0.5：{'满足' if c1 else '不满足'}）；n_out=1000 的预算下直方图相乘 TV={f3(ap['hist_prod_TV'])}，Consensus 类比 TV={f3(ap['consensus_TV'])}，两者的较小值 {f3(min(ap['hist_prod_TV'], ap['consensus_TV']))}（C2 要求 ≥0.05：{'满足' if c2 else '不满足'}）。")
L.append('')
L.append('读法：A1 只在「各片交集很小」的问题 (c) 上明显比两个精确基线便宜；在 (a)(b) 上只便宜 17%、39%，不到门槛要求的一半。C2 方面，**直方图相乘**在同样预算（n_out=1000）下已经相当准（(a) TV≈0.011，(b)≈0.022，(c)≈0.031，都小于 0.05），说明在这些小的可枚举离散问题上「精确」并没有换来可见的好处；Consensus 类比在 (a)(b)(d) 上偏差很大（TV 0.38–0.59，因为对指示向量/共同归属矩阵取平均后四舍五入会系统性偏离），但在一维高斯型的 (c) 上很准（TV≈0.008）。门槛按预注册的「两种近似都 ≥0.05」判，所以 C2 在 3 个问题上都不满足（见下表）。\n')
L.append('## 1 成本（调用成本 = 消耗的子后验样本总数；自适应 MC 到 SE/mean≤5%）\n')
L.append('| 问题 | S | 状态数 K | 交集 Z=Σ∏π_s | A1 | 配对拒绝（闭式） | CFTP | A1/最便宜基线 | 目标最大质量 |\n|---|---|---|---|---|---|---|---|---|')
for r in cost:
    L.append(f"| {r['name']} | {r['S']} | {r['K']} | {f3(r['overlap_Z'])} | {f1(r['A1']['mean'])}±{f1(r['A1']['se'])} | {f1(r['rejection_closed'])} | {f1(r['CFTP']['mean'])}±{f1(r['CFTP']['se'])}{' (封顶)' if r['CFTP']['capped'] else ''} | **{r['ratio_A1_over_cheapest']:.3f}** | {f3(r['target_top_mass'])} |")
c4 = json.load(open(D + 'c4_a1only.json'))
L.append(f"| c_conflict_grid | 4 | 401 | {f3(c4['overlap_Z'])} | {f1(c4['A1_mean'])}±{f1(c4['A1_se'])}（只跑了 300 次） | {f1(c4['rejection_closed'])} | 未完成（嵌套 CFTP 超过 12 分钟 CPU 被终止） | NA（A1 比拒绝闭式便宜 {c4['rejection_closed']/c4['A1_mean']:.0f} 倍） | NA |")
L.append('\nS=4 只报告不入门槛。CFTP：S=2 为标记 CFTP（Claude 的 `baselines.py::marked_cftp` 的 numba 逐行移植）；S=4 为我自己的**嵌套**组合（先各自对 π1π2、π3π4 精确采样，再对二者做标记 CFTP），不是 ICLR\'27 原方法，也不是它的原生推广。\n')
L.append('## 2 精确性验证（输出对枚举真值的 TV；噪声底=同样个数的真精确样本的 TV）\n')
L.append('| 问题 | S | A1 (N, TV, 噪声底) | CFTP (N, TV, 底) | 配对拒绝模拟 (N, 成本, TV, 底) |\n|---|---|---|---|---|')
for r in cost:
    a, c, p = r['exact_A1'], r['exact_CFTP'], r['paired_sim']
    L.append(f"| {r['name']} | {r['S']} | {a['N']}, {f3(a['TV'])}, {f3(a['floor'])} | {c['N']}, {f3(c['TV'])}, {f3(c['floor'])} | {p['N']}, {f1(p['mean_cost'])}, {f3(p['TV'])}, {f3(p['floor'])} |")
L.append('\n所有精确方法的 TV 都落在噪声底附近；(a) S=2 的 A1 TV 为 {} 对噪声底 {}，该次偏高。事后复核（`t_exact.py`，8 个独立种子）：N=2×10⁴、2×10⁵、2×10⁶ 个输出时 A1 的 TV 均值依次为 0.00755、0.00236、0.00071（标准差 0.0016、0.0004、0.0001），同量真精确样本的噪声底为 0.00672、0.00263、0.00086。TV 随 1/√N 下降并与噪声底重合，没有残留偏差，0.012 属于单次抽样波动（约 3 个标准差，已如实保留在表中）。配对拒绝闭式成本与模拟成本一致。\n'.format(f3(C[('a_varsel_p12', 2)]['exact_A1']['TV']), f3(C[('a_varsel_p12', 2)]['exact_A1']['floor'])))
L.append('(a) 合并目标（各片边际似然之积）与全数据同一 β 的真后验之间的 TV = {:.3f}：这是模型差距，不是采样误差。\n'.format(C[('a_varsel_p12', 2)]['extra']['tv_product_vs_true_full']))
L.append('## 3 近似方法在同总预算下的 TV（S=2）\n')
L.append('预算 = A1 产出 n_out 个精确样本的总成本（n_out=1000 是门槛口径），平均分给两片。Consensus 类比的合并样本数在 K 大时有上限 B_eff（见表），其 TV 含有限样本噪声，噪声底一并列出。\n')
L.append('| 问题 | n_out | 每片预算 | 直方图相乘 TV | 乘积为空比例 | Consensus 类比 TV | B_eff | Consensus 噪声底 |\n|---|---|---|---|---|---|---|---|')
for n in gate_names + ['d_vci_partition_n8']:
    if n not in approx: continue
    for k, v in approx[n]['approx'].items():
        L.append(f"| {n} | {k} | {v['budget_per_shard']:,} | {f3(v['hist_prod_TV'])} | {v['hist_prod_empty_frac']:.2f} | {f3(v['consensus_TV'])}{' (B_eff 封顶)' if v['consensus_capped'] else ''} | {v['consensus_Beff']:,} | {f3(v['consensus_noise_floor_at_Beff'])} |")
L.append('')
L.append('## 4 门槛汇总（S=2，n_out=1000）\n')
L.append('| 问题 | C1: A1/最便宜精确基线 ≤0.5 | C2: min(两种近似 TV) ≥0.05 | 满足 |\n|---|---|---|---|')
for n, r, ap, c1, c2, sat in rows:
    L.append(f"| {n} | {r['ratio_A1_over_cheapest']:.3f} → {'是' if c1 else '否'} | {f3(min(ap['hist_prod_TV'], ap['consensus_TV']))} → {'是' if c2 else '否'} | {'是' if sat else '否'} |")
L.append(f'\n**门槛结果：{verdict}。**\n')
# ---------- component ablations ----------
L.append('---\n\n# 组件消融\n')
L.append('## 消融 1：片间交叉评估基线（每片能给其他片的样本打分）\n')
L.append('精确合并 = 从片 1 抽样，以 ∏_{s≥2}π_s/max 接受；**假设最大值已知**（用枚举值，对基线有利，所以是基线成本的下限）。每次尝试 1 次抽样 + (S−1) 次打分。总成本 = 抽样 + ρ×打分，ρ = 打分成本/抽样成本。表中 A1 成本只含抽样。\n')
L.append('| 问题 | S | 接受率 a | 交叉评估：抽样数/输出 | ρ=1 总成本 | ρ=10 | ρ=100 | A1 成本 | 盈亏平衡 ρ* | 重要性重采样(N=1000) TV / 噪声底 |\n|---|---|---|---|---|---|---|---|---|---|')
for r in cost:
    ce = r['cross_eval']; ir = r.get('IR_N1000')
    L.append(f"| {r['name']} | {r['S']} | {f3(ce['accept_prob'])} | {f1(ce['sample_cost'])} | {f1(ce['total_cost']['1'])} | {f1(ce['total_cost']['10'])} | {f1(ce['total_cost']['100'])} | {f1(r['A1']['mean'])} | {ce['breakeven_rho']:.2f} | {('%s / %s' % (f3(ir['TV']), f3(ir['floor']))) if ir else 'NA'} |")
L.append('\nρ*=(c_A1·a−1)/(S−1)：打分成本超过 ρ* 倍采样成本时 A1（只用样本）更便宜，低于时交叉评估更便宜。**读法：** ρ* 在 (a) 约 6，(b) 约 5，(c) 约 10，(d) 约 17（S=2）。也就是说只要「用另一片的似然给一个样本打分」的代价不低于 ~5–17 次抽样，A1 就划算；若打分与抽样同价（ρ=1），交叉评估拒绝采样在这四个问题（S=2）上都比 A1 便宜，约 3–9 倍。该基线需要似然可跨片计算且最大值已知，A1 不需要。\n')
L.append('## 消融 2：Product Monte Carlo（PMC）对「平均 A1 精确样本」，同子后验样本预算\n')
L.append('PMC 为按论文算法 1 与仓库 `LinearPMC` 定义的 numpy 重实现（共识=算术平均，差异=相邻片嵌入之差，h(C) 对 D 做多项式 OLS，取 D=0 的截距）；p1=一次项，p2=一次项+平方项（无交叉项）。指标：对枚举真值的 RMSE（200 次重复；T=10⁶ 为 100 次，(b)(d) 为 40 次）。A1：在预算内完成的精确输出取平均；n=0 时该次无估计（占比单列）。\n')
for n in gate_names + ['d_vci_partition_n8']:
    if n not in approx: continue
    A = approx[n]['pmc']
    L.append(f'### {n}\n\n| 函数 | 真值 | T | PMC 一次项 RMSE | PMC 加平方项 RMSE | A1 平均 RMSE | A1 无输出占比 |\n|---|---|---|---|---|---|---|')
    for T, v in A.items():
        for fn, fv in v['funcs'].items():
            L.append(f"| {fn} | {f3(v['truth'][fn])} | {int(T):,} | {f3(fv['p1']['rmse'])} | {f3(fv['p2']['rmse'])} | {f3(fv['a1']['rmse'])} | {v['no_A1_output_frac']:.2f} |")
    L.append('')
L.append('\n**PMC 对 A1 平均的读法（数字来自上面各表）**：(a) 光滑函数 P(γ1=1)、P(γ5=1) 上，T=10⁶ 时 PMC 加平方项 RMSE 1.6e-5、2.8e-4，A1 平均 3.5e-5、4.3e-4，两者相当；非光滑函数（|γ|=4 的指示、γ1γ2）上 PMC 的偏差不随预算消失（T=10⁶ 时 0.057、0.021），A1 平均降到 0.001、0.002。(b)(d) 的主要事件 P(K=3) 上 PMC 的 RMSE 不随预算下降（b 约 0.54、d 约 0.61，基本等于真值本身），A1 平均在 T=10⁶ 降到 0.011、0.060；只有小概率事件 P(0~4) 在小预算（T≤10⁴）PMC 更准；(c) 上 PMC 每个预算都比 A1 准（例如 T=10⁵ 时 E[θ] 的 RMSE 0.002 对 0.014）。这是离散适配版 PMC，不是原论文在连续参数上的设定；结论只适用于这里的小离散问题。\n')
L.append('## 消融 3：(d) VCI 式纵向切分的随机划分（n=8，4140 个划分）\n')
L.append(f"两片纵向子后验之积恰为精确全后验。子后验自身对全后验的 TV：片 1 = {f3(vci['TV_subposterior_1_vs_target'])}，片 2 = {f3(vci['TV_subposterior_2_vs_target'])}。\n")
L.append('熵正则 Wasserstein 重心（代价 VI，等权重，迭代 Bregman 投影 2000 次）：\n\n| ε (nat) | 对精确全后验 TV（精确子后验输入） | 每片 1000 样本输入的 TV | 边际残差 | 重心最大质量 | 重心众数=目标众数 |\n|---|---|---|---|---|---|')
for e in ('0.05', '0.2', '1.0'):
    v = vci['eps=' + e]
    L.append(f"| {e} | {f3(v['TV_exact_inputs'])} | {f3(v['TV_1000_samples_per_shard_mean_of_10'])}±{f3(v['TV_1000_samples_sd'])} | {f3(v['residual'])} | {f3(v['bary_top_mass'])} | {v['bary_mode_equals_target_mode']} |")
L.append(f"\n对照：每片 1000 样本的直方图相乘 TV = {f3(vci['TV_histprod_1000_per_shard_mean_of_50'])}。重心把质量摊到「两片划分之间的中间划分」上，所以对精确后验的 TV 很大；这是简化版（等权重、无 VCI 的偏好权重）的结果，只说明「重心合并不是精确后验」，不代表 VCI 论文方法在其目标（高维聚类点估计）上的表现。\n")
d = C[('d_vci_partition_n8', 2)]; cl = d['coarse_levels']
L.append('### A1 粗到细碰撞（先块数 K，再具体划分）的各层成本\n')
L.append(f"第 1 层（块数 K，{cl['Kc']} 个取值）：单独对 K 做 A1 的成本约 {f1(cl['coarse_A1_cost_only'])} 次样本，粗标签交集 Σq1q2 = {f3(cl['coarse_overlap'])}。\n")
L.append('| 问题 | 方案 | 每输出总成本 | 第 1 层样本数 | 第 2 层扫描样本数 | 每输出尝试次数 | 对枚举真值 TV（噪声底） | 总成本/最便宜精确基线 | 总成本/直接 A1 |\n|---|---|---|---|---|---|---|---|---|')
for n in ('b_mixture_partition_m9', 'd_vci_partition_n8'):
    r = C[(n, 2)]; cl = r['coarse_levels']
    L.append(f"| {n} | 直接 A1（完整划分标签） | {f1(r['A1']['mean'])} | — | — | — | {f3(r['exact_A1']['TV'])}（{f3(r['exact_A1']['floor'])}） | {r['ratio_A1_over_cheapest']:.3f} | 1 |")
    for key, nm in (('exact_paired_stage2', '粗到细·精确（第 2 层配对）'), ('A1_stage2_inexact', '粗到细·第 2 层用 A1（**不精确**）')):
        v = cl[key]
        L.append(f"| {n} | {nm} | {f1(v['total_cost'])} | {f1(v['stage1_draws'])} | {f1(v['stage2_scan'])} | {v['attempts']:.1f} | {f3(v['TV'])}（{f3(v['floor'])}） | {v['ratio_vs_cheapest']:.2f} | {v['ratio_vs_directA1']:.2f} |")
L.append('\n读法：精确的粗到细在两个划分问题上都比直接 A1 **更贵**（(b) 约 12 倍，(d) 约 3.2 倍）。原因：粗层只匹配块数，匹配后两片具体划分一致的概率 Z_c 很小（(b) 平均要 321 次尝试，(d) 约 2937 次），每次尝试都要重新扫描样本。第 2 层改用 A1 后成本接近直接 A1，但输出分布错了（缺 Z_c 因子）：(b) TV 0.296，(d) TV 0.029（噪声底 0.017）。所以在这两个问题上，粗到细不是省成本的手段。\n')
L.append('## 消融 4：p=20 变量选择（2^20 个模型，不枚举）——可行性测量\n')
ref = p20['reference']
L.append(f"设定：N=400，S=2，每片 MH 链（翻转+换位提议，稀释步长 10）得 2×10⁶ 个样本池，按顺序消耗不复用；参考链 = 合并后验的 MH 链，长度 {ref['len']:,}（稀释 20），前后半段入选概率最大差 {ref['half_diff_max_incl']:.4f}，粗标签 TV {ref['half_diff_coarse_TV']:.4f}；参考链最大模型质量 {ref['top_mass']:.3f}，不同模型 {ref['n_distinct']}；两片各自池里不同模型数分别 {p20['pool_stats'][0]['n_distinct']:,}、{p20['pool_stats'][1]['n_distinct']:,}（最大质量 {p20['pool_stats'][0]['top_mass']:.3f}、{p20['pool_stats'][1]['top_mass']:.3f}）。\n")
L.append('| 方案 | 池顺序 | 输出数 | 每输出样本成本 | 第 1 层 / 第 2 层扫描 / 尝试 | 入选概率最大误差（自助噪声底） | 前 5 变量粗标签 TV（噪声底） |\n|---|---|---|---|---|---|---|')
for k, v in p20.items():
    if k in ('reference', 'pool_stats'): continue
    tag = '打乱（≈IID）' if k.startswith('shuffled_') else '链顺序'
    nm = k.replace('shuffled_', '')
    ex = f"{f1(v.get('stage1_per_output'))} / {f1(v.get('stage2_scan_per_output'))} / {f1(v.get('attempts_per_output'))}" if 'stage1_per_output' in v else '—'
    L.append(f"| {nm} | {tag} | {v['n_outputs']:,} | {f1(v['mean_cost_per_output'])} | {ex} | {f3(v.get('max_abs_err_incl'))}（{f3(v.get('max_abs_err_incl_floor_bootstrap'))}） | {f3(v.get('coarse_TV'))}（{f3(v.get('coarse_TV_floor_bootstrap'))}） |")
L.append('\n读法：(1) **MCMC 链顺序消耗会破坏精确性**：A 在链顺序下入选概率最大误差 0.069、粗标签 TV 0.073，比噪声底（0.008、0.009）大约一个量级；把同一个池随机打乱（相当于从池的经验分布做近似 IID 抽样）后，A 与 B 都回到噪声底以内。也就是说在真 MCMC 上必须保证样本近似独立（足够的稀释或打乱），这是 A1 在实际子后验合并中的真实门槛。(2) 直接对完整 20 位标签碰撞可行：打乱池下每个输出约 544 个样本，池耗尽前可出 7350 个输出。(3) 粗标签（前 5 个变量）再细化的**精确**版本（B）比直接碰撞贵约 8 倍（4306 对 544），每个输出要尝试约 32 次；**不精确**版本（C）约 1205，但偏差高于噪声底（打乱池下入选概率误差 0.033 对 0.010）。粗到细在 p=20 上也没有省成本。注意参考「真值」是同一目标的长 MCMC 链（4×10⁷ 步、每 20 步取一个，共 2,000,000 个样本），不是枚举真值；它本身带 MCMC 误差，所以上面 TV 与噪声底的比较只是量级判断。\n')
L.append('## 说明与局限（诚实声明）\n')
L.append('- 主口径用枚举的子后验做 IID 精确抽样，等于假设 MCMC 已充分混合；消融 4 说明现实中这一步要付出代价。(a) 的副口径（真 MCMC 稀释 t∈{1,5,20} 的 12 变量问题）**没有做**，由消融 4（p=20）的链顺序与打乱对照代替。')
L.append('- (a) 的合并目标与「同一 β 的全数据真后验」差 TV 约 0.50，不是采样误差，而是 Zellner g 先验按片边际化的模型差距；(b)(d) 同样用片内独立的局部扰动参数使各片条件独立。(d) 是唯一的「乘积恰好等于全后验」的问题。')
L.append('- Consensus 类比与 PMC 都是我对离散参数的适配，不是原论文方法；VCI 重心是简化实现。S=4 的嵌套 CFTP 是我的组合。')
L.append('- n_out=1000 的预算口径是我预注册时选的；直方图相乘对小的可枚举状态空间很准，所以 C2 在三个问题上都不满足。这个结论不代表在状态空间大到无法枚举时也如此（消融 4 里 2^20 个模型，直方图相乘的有效性没有测）。')
L.append('\n## 复现\n\n```\ncd experiments/a1_rescue/phase2/src\npython run_cost.py cost_results.json      # 成本+精确性+交叉评估+粗到细\npython run_approx.py cost_results.json approx_results.json   # 近似方法与 PMC\npython vci_baseline.py vci_results.json\npython p20.py p20_results.json\npython make_report_p2.py\n```\n需要 numpy、scipy、numba。原始结果 JSON 与脚本在同目录。')
open(D + 'REPORT_p2.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[:12]))
