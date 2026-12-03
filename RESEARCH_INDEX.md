# 全部选题总结

更新至 2026-12-02。本页把仓库里做过的每个题按时间排开，写清问题、实测结果、结局、还能用的部分和文件位置。数字都摘自所链接的原始报告，引用前请回原报告核对口径。已停的题全部移到 [`archive/`](archive/README.md)。

**现状：主投未定。** A1 主线判退、理论组件保留；Agent 仍为备选，未达到同预算强基线胜出。ICML 2027 摘要截止 2027-01-14，全文截止 2027-01-22（AoE）。

## 总表

| # | 题目 | 时间 | 结局 | 一句话 | 入口 |
|---|---|---|---|---|---|
| 1 | 冷启动 IMH 审计（三通道、披露） | 11-22 以前 | 旧主线，不再推进 | 理论较完整，留有旧英文 PDF；公开结构的基线能追平 | [简报](archive/paper/research_notes/research_brief_zh.md) |
| 2 | 精确首达加速（PowerMH 早拒、certified thinning、投机 MH） | 11-22~24 | 停 | 精确加速只复制原策略的答案；PreSTO 已发表同类加速 | [原问题](archive/paper/research_notes/first_hit_research_question_20261123.md) |
| 3 | First-answer 引导（FLEC） | 11-23 | G1 未过，停 | 相对似然对照只多 1 题 | [笔记](archive/paper/research_notes/first_answer_steering_20261123.md) |
| 4 | 前缀分叉、重启与相关采样 | 11-24~25 | 证伪 | 长 CoT 上相对独立重抽没有可用增益 | [证据表](results/prefix_sampling/README.md) |
| 5 | Verified evidence actions | 11-25~26 | 未成立 | 三个任务上全部打平最强对照 | [报告](archive/verified_evidence_actions/README.md) |
| 6 | 扩散奖励引导与稀有模式审计 | 11-26~27 | 收口 | 多找到稀有模式不等于估准其质量 | [审计](archive/diffusion_audit/README.md) |
| 7 | 视觉基础模型谱方向（dense spectra） | 11-26 | 停 | 首个冻结 VFM 试点两道门槛都没过 | 仅本机：`results/local_runs/dense-spectra-20261126/PIVOT_REPORT.md` |
| 8 | 外部分析包（原 `dot研究/`：Track 1–3 等） | 11-25~28 | 多数 KILL 或 INCONCLUSIVE | Track 1 是对一篇 ICML26 Oral 的勘误级发现 | [包说明](archive/dot_analysis_pack/README_先读这个.md) |
| 9 | **A1 双源精确乘积采样** | 11-27 | **主线判退** | 60/60 AIME 阶段 0 终稿通过，子后验应用未过；混合访问单独留档 | [最终裁决](archive/a1_rescue_evaluation/DECISION.md) · [理论组件](archive/a1_rescue_hybrid/README.md) |
| 10 | Resolution law（周末计划 Track C） | 11-27~28 | K3 停 | 8 个格子只有 2 个达到分类精度，要求 6 个 | [最终报告](archive/resolution_law/FINAL_REPORT.md) |
| 11 | 评测配比迁移（witness transfer） | 11-28 | PASS | 选出的任务配比在新题上大幅缩水 | [报告](archive/benchmark_witness_transfer/FINAL_REPORT.md) |
| 12 | 反超预报（两轮） | 11-29~30 | KILL / NOT_ESTABLISHED | 精确率、召回率都没到预注册门槛 | [第一轮](archive/prospective_rank_reversal/KILL_REPORT.md) · [第二轮](archive/rank_reversal_decisions/FINAL_REPORT.md) |
| 13 | 知识库发版后的缓存答复更新 | 11-29~30 | 停（G1 未开），新增方法已自行撤下 | 盲审下新增方法 0/8 | [方法止损](archive/kb_cache_updates/METHOD_DECISION.md) |
| 14 | Goedel / Lean 证明器实验（first-proof-study） | 11-23 | 未汇总；进程仍挂着 | 无报告，只有原始运行 | 仅本机：`results/local_runs/first-proof-study-20261123/` |
| 15 | 固定候选的共享盲点（Agent） | 12-02 | 备选，不宣称正确率提升 | 同材料四类选择器均 2/4 | [报告](experiments/shared_assumption/REPORT.md) · [统一入口](experiments/agent_correctness/README.md) |
| 16 | Duet 部分原生后继行 | 12-02 | 前向 top-20 判退；其余读数条件分开保留 | 证书和可执行复现齐备，本机与归档原件分别保留 | [入口](experiments/duet_partial_rows/README.md) |

## 反复出现的教训

- **小模型长 CoT 上，复用前缀不比重抽强。** 第 2、4、10 题从不同角度测，结论一致。Bulut（arXiv 2609.03436）已发表类似结论。
- **门槛冻结前没有算功效。** 第 10 题的 LLM 格子只有 31–138 道题，却要求 95% 区间半宽不超过 0.1，在真实效应存在时也几乎不可能通过。第 12 题同理。
- **换题太快。** 每个题只有 3–48 小时。Agent 在题被杀后自行选新题，越选越偏向“CPU 上用公开归档几小时能跑完”的题。

---

## 1 冷启动 IMH 审计

- **问题：** 从提议分布启动的独立 Metropolis–Hastings 链，时间平均的期望 MSE 何时低于目标方差的一半？做的是固定链的证书。
- **结果：** 16 个预注册的近阈值任务（8 安全、8 不安全）。只看接受样本能证 6/8 个安全任务，加上拒绝信息证 7/8，有可靠尺度区间证 8/8，没有误证。公开 HMM 因子时，动态规划不抽样就能判定全部 16 个。[逐例结果](results/disclosure/README.md)
- **还能用的：** 11 篇证明，见 [theory/README.md](theory/README.md)，入口是 [three_channels](theory/proofs/three_channels.md)。旧英文 PDF 见 [archive/paper/manuscripts/](archive/paper/manuscripts/README.md)，未投稿。
- **位置：** 冻结结果在 `results/{disclosure,ewt,finite_state,diagnostics,pro}/`（不可覆盖）。复现代码留在 `experiments/{ewt,finite_state}/`，见 [REPRODUCE_zh.md](experiments/REPRODUCE_zh.md)。审计代码在 `archive/{audit_lab,audit_ext}/`。路线图和计划在 [roadmap_zh.md](archive/paper/research_notes/roadmap_zh.md) 和 [EXPERIMENT_PLAN_zh.md](archive/plans/EXPERIMENT_PLAN_zh.md)。本机运行目录是 `X0`–`X11`、`TEST*`、`theory_checks-20261122`、`QW15-*`。

## 2 精确首达加速

- **问题：** 不改变固定策略的输出分布，能省多少验证或生成？PowerMH 早拒、certified thinning、投机 MH 都属于这一线。
- **结果：**
  - 14× 的确认来自固定归档图，并容许一处额外假阳性。旧的 9×／95% 结论因标签错误已撤回。
  - 真实 Qwen 窄载荷减少 14.90% 额外 logits 行，低于原定的 15% 门槛。
  - MBPP56 完整 K4 负载在同结果下从 391.333 秒降到 323.276 秒，[复算](results/first_passage/mbpp56_audit/README.md)。
  - 投机 MH：PowerMH 在 10 题上 5/10 用 583.2 秒，单次低温采样 5/10 只用 173.7 秒，且答对的是同一组题，[笔记](archive/paper/research_notes/speculative_first_passage_20261123.md)。
  - P-GCD 的候选实现总平均请求时间 CPU 增加约 7.06%，M4 增加约 42.73%，[快照](results/evidence/local_screening_snapshot.json)。
- **结局：** 11-24 审计认为这条线不够 Oral：精确加速只复制原策略的答案，而 PreSTO（arXiv 2610.13171）已发表 1.71–2.33× 的精确 PowerMH 加速。
- **还能用的：** 8 篇首达证明，入口 [certified_thinning](theory/proofs/certified_thinning.md)。MBPP56 祖先证书回执。
- **位置：** 代码在 `archive/{first_passage,speculative_mh}/`，结果在 [results/first_passage/](results/first_passage/README.md)，Oral 计划在 [oral_plan_claude_20261123.md](archive/paper/research_notes/oral_plan_claude_20261123.md)。本机运行目录是 `POWERMH-*`、`powermh-*`、`first-passage-*`、`native-*`、`speculative-mh-*`、`56-observed-frontier-*`、`pgcd-finite-policy-20261124`、`math-cap-continuation-20261124`、`tabucol-consformer-*`。

## 3 First-answer 引导

- **问题：** 在相同总预算下，靠任务信号（可见测试）选分叉，能否提高第一次作答的正确率？
- **结果：** G0 通过，单分叉 oracle 上限为 5/16。G1 未过：冻结策略相对似然对照只多 1 题，Stage 1–3 没有跑。[笔记](archive/paper/research_notes/first_answer_steering_20261123.md)
- **后续：** 执行定位分叉（dev24）已冻结，结果没有汇总，运行在本机 `first-answer-localized-dev24-*`。
- **位置：** `archive/{first_answer,first_answer_localized}/`，本机 `first-answer-*`。

## 4 前缀分叉、重启与相关采样

这是 [RESEARCH_QUESTION.md](RESEARCH_QUESTION.md) 记录的 11-25 主线。

- **问题：** 对冻结推理模型，复用部分轨迹、换分叉深度或耦合并行样本，能否在同 token 预算下比独立重抽多答对？
- **结果：**
  - Thought Anchors：对失败的基础轨迹，中点续写效率中位数为 0.75×（R1-Distill-Qwen-14B）和 0.54×（R1-Distill-Llama-8B）。
  - Prefix Consistency：留一题选出的固定截断，在 7 个格子的全部 5 个预算上都与普通 IID 打平。复用后 75% 前缀时，重复先前错误答案的比例为 24–62%，新鲜样本只有 2–11%。
  - 本地 Countdown 正对照：lattice 比 IID pass@8 高 2.97 个百分点（配对 95% 区间 +0.05 到 +7.55），但这是短输出任务。
  - E1-P 主实验的 F1 格式不可用：2,048/2,048 条输出都撞到 24 token 上限。
  - 来源：[证据表](results/prefix_sampling/README.md)。
- **结局：** 证伪。Bulut（2609.03436）已发表相近结论。
- **还能用的：** [两个问题的区分与反例](theory/proofs/prefix_sampling.md)。
- **位置：** `archive/prefix_sampling/`，本机 `restart-*`、`claude-*`、`e1p-20261125`、`ancestry-budget-20261125`、`ministral-frozen-live-20261125`、`native-smc-continuation-20261125`。

## 5 Verified evidence actions

- **问题：** 把已验证的证据（对偶证书、失败计划的后缀、多条解释的片段）变成动作，能否在相同推理预算下多交付正确答案？
- **结果：**
  - Petersen `mknap1`：0 胜 0 负 7 平。
  - 推箱子计划修复：两套完整策略都解出 89/141，配对 0 胜 0 负。
  - Guardian 字谜：跨轨迹合并 290/1000，同轨迹 289/1000，配对 95% 区间 −0.4 到 +0.6 个百分点。
  - 来源：[报告](archive/verified_evidence_actions/README.md)。
- **结局：** 报告结论为“requested main result is not established”。第二轮 `archive/verified_evidence_actions_round2/` 没有 README，只有原始日志。

## 6 扩散奖励引导与稀有模式审计

- **问题：** 在冻结扩散模型和固定前向预算下，奖励引导能否可靠地找到并估准稀有模式？
- **结果：**
  - E6：128 个配对单元，同缓存 TV 为 0.058 对 0.056，没测出引导增益。
  - TEST2：GH 的 TV 为 0.277，IID 为 0.429，但仍有 13/32 组命中稀有模式 B，却估不到参考比例的一半。
  - 硬 TEST2 最终回放：冷启动 TV 为 0.319。
  - 来源：[审计](archive/diffusion_audit/README.md)。
- **结局：** 收口。外部分析包的文献审计认为“学一个扭曲函数再配精确 IS/SMC”已被 Twisted SMC、SVDD、RTB 等占住，[审计](archive/dot_analysis_pack/ORAL_GAP_AUDIT_20261127.md)。
- **位置：** 结果在 [results/diffusion_audit/](results/diffusion_audit/)，本机 `particle-mdg-*`、`kl-mis-doob-*`、`v2-bf-hard-*`、`v2fix-bf-*`、`test2_shared_prefix_mis_*`、`fp-diag-*`、`mf_sds_killgate*`。

## 7 视觉基础模型谱方向

- **结果：** 11-26 的转向报告写明，首个冻结 VFM 试点既没过方法门槛，也没过“四个里三个 ≥2 个百分点”的门槛，而且一般表述已被 FoRE 等工作预先占据。
- **位置：** 只在本机，`results/local_runs/dense-spectra-20261126/`（8.3G）。

## 8 外部分析包（原 `dot研究/`）

这是另一个 agent 在 11-25 至 11-28 产出的分析包，含 Kaggle 运行，整包移到 [archive/dot_analysis_pack/](archive/dot_analysis_pack/README_先读这个.md)，内容未改。

- **Track 1（输出可达性，针对一篇 ICML26 Oral）：** 作者公开代码给了模型第一个目标 token。在 fp32 复检下，强搜索与复刻斜率之比为 1.144623，按冻结门槛判为 ROBUST。目前只够勘误或稳健性复核。[审计](archive/dot_analysis_pack/三条线证据审计与实验方案_20261128.md)
- **Track 2（罕见事件、前缀成功机会）：** KG1 判 HARD KILL，主方法 pooled relMSE 为 1.938，对等墙钟 IID 为 0.465。2D 只完整得到 5 道题。
- **Track 3（DiScoFormer 误差下限）：** KG2 主运行 INCONCLUSIVE，重跑判 KILL_logit_fix。
- **其他：** ARMD、MF_SDS、B1、repulsive pass@k 都已停，各自的 `*_KILLGATE` 或 `*_FINAL` 报告写了原因。

## 9 A1 双源精确乘积采样

- **问题：** 两个模型都只返回样本时，精确地从 $\pi_i\propto p_iq_i$ 抽一个标签，最少要多少次查询？
- **理论：**
  - 两侧在 $N$ 个标签上均匀、只有一个共同标签时，最优期望成本为 $\Theta(N\sqrt{\log N/\log\log N})$。
  - 有 $k=N^\gamma$ 个共同标签时，最优成本为 $\Theta_\gamma(N/\sqrt{k})$。
  - 状态：内部对抗推导，优先权核查和外部专家核验尚未做。[一般定理](theory/proofs/two_source_product_complexity.md)
- **合成实验：** $N=512,k=1$ 时，新方法平均 7,543 次查询，标记 CFTP 为 61,365 次，独立配对为 512,453 次。精确枚举下，校正后的输出在每个组合上总变差为零。[报告](results/pro_screen/README.md)
- **真实模型，有赢有输：**
  - GPT-2 长/短上下文：新方法 55.96 次，配对 111.76 次，CFTP 74.66 次。
  - GPT-2 × Qwen2.5-Math：配对 239.74 次，比新方法的 290.79 次更省。
  - 数学两位数答案：新方法比配对贵，倍数为 1.136。
  - 312 篇新文章上，非对称规则比配对省 7.41%（95% 区间 2.33%–12.14%）。[GPU 复验](results/pro_screen/a1_gpu_confirmation/README.md)
  - 64 篇上，任何双侧等额查询的精确方法相对配对最多只能省 2.75%。理论同时预测了赢和输。
- **审查（11-30，Claude）：** 主定理、平坦支撑、非对称下界和 3×2 表都逐步核过，没有发现错误；独立精确枚举 231 个情形，TV 全部为 0。没有撞车：最接近的 ICLR'27 投稿《Exact Probability Powering from Samples Alone at the Collision Scale》全文已读，它只做单源 $p^k$。它反而提供了对照：单源下精确性只贵常数倍，两源下不是。新增的缺口是一般输入上的逐实例最优，已有证明草稿：[two_source_instance_optimality](theory/proofs/two_source_instance_optimality.md)，未经他人核验，数值一致性已通过。该论文的审稿意见说明：A1 第一版就必须带真实模型实验。[审查报告](experiments/pro_screen/REVIEW_20261130.md)
- **扩展（11-30，等用户批准）：** 把问题从 $pq$ 推广到任意单项式目标 $\prod_jp_j^{\alpha_j}$，同时覆盖单模型锐化 $p^k$、多模型乘积和 A1。同一个留出批次采样器对所有单项式精确，60 个有理情形的 TV 全为 0。在 $p^k$ 上，它对 $k$ 的依赖是多项式：公平硬币上约 $2.1k^2$，而 ICLR'27 方法为 $2^{k-1}\mu_k$。在大而分散的支撑、小 $k$ 上，它比 CFTP 贵 2–4 倍，所以两者合用。[简报草稿](experiments/pro_screen/STUDY.md) · [探索报告](experiments/pro_screen/explore/REPORT.md) · [GPT 理论任务书](experiments/pro_screen/GPT_THEORY_BRIEF.md)
- **更新（12-01）：** [完整理论与审核](experiments/pro_screen/theory_review_20261130/README.md)收录固定整数次数、未知可数支撑上的逐实例上下界，以及单源全次数、同目标不同成本、近似和非等价查询扩展。[M4 Max 1.5B 快照](experiments/pro_screen/a1_pool_snapshot/REPORT.md)：MATH500 32,000 条、单抽 43.61%；AIME60 15,360 条、单抽 0.89%。答案池已评分，不代表成本门或多模型应用门已过。
- **更新（12-02）：** [A100 开发结果](results/a1_colab/README.md)收齐 24 题、1,536 条。固定面板的 Qwen-7B × Mistral 乘积为 43.68%，最强固定单源为 86.77%；相同经验 \(p^8\) 目标的前缀法对完整 CFTP 中位调用成本比为 11.29×，不是墙钟加速。
- **最终裁决（12-02）：** [60/60 题终稿](archive/a1_rescue_evaluation/DECISION.md)确认阶段 0 通过，阶段 1 不如单特征，阶段 2 未过；A1 不作为 ICML 主线。[同名混合访问分支](archive/a1_rescue_hybrid/README.md)仅作独立理论组件，不能推翻本裁决。
- **位置：** 代码在 `experiments/pro_screen/`，结果在 `results/pro_screen/`，6 篇证明是 `theory/proofs/two_source_*.md`，本机运行目录是 `pro-a1-*`。同一轮筛掉的 C1 和 A4 也在 `experiments/pro_screen/`。

## 10 Resolution law（周末计划 Track C）

- **问题：** 用一条“结果方差何时被解决”的曲线，能否预测重启、分叉、耦合何时能在同等算力下打败 i.i.d.？
- **结果：** G0 判 AMENDED-PASS，G1 判 KILL_ATLAS：精度扩展后，8 个可识别格子中只有 2 个达到分类精度，预注册要求 6 个。保留下来的是同一批 1024 个 CIFAR 根上，从亮度换到红绿变化后带符号面积的变化 −0.24302（配对 95% 区间 [−0.36854, −0.10793]）。[最终报告](archive/resolution_law/FINAL_REPORT.md) · [停止报告](archive/resolution_law/KILL_REPORT.md)
- **还能用的：** 10 个标为已证并已核的结果，[resolution_law](theory/proofs/resolution_law.md)。
- **位置：** 包在 `archive/resolution_law/`，计划在 `archive/plans/WEEKEND_MASTER_PLAN.md`，本机 `resolution_law_20261128`。

## 11 评测配比迁移

- **问题：** 为某对模型挑出的任务权重，换一批题还有效吗？
- **结果：** MMLU-Pro 上，发现题的分差增益为 4.28 个百分点，剩余全部题上只兑现 1.31。BBH 上对应为 6.45 和 3.78。G0、G1 都 PASS，独立审计一致。[报告](archive/benchmark_witness_transfer/FINAL_REPORT.md)
- **位置：** `archive/benchmark_witness_transfer/`，本机 `independent_directions_20261128`。

## 12 反超预报（两轮）

- **第一轮：** 在 LiveBench 上提前点名会反超的模型对。17 对中命中 4 对，精确率 23.5%、召回率 5.9%，低于预注册的 50% 和 20%，判 KILL。[停止报告](archive/prospective_rank_reversal/KILL_REPORT.md)
- **第二轮：** 固定预算下命中 6 对，精确率 35.3%、召回率 17.1%，比最强简单对照多命中 0 对，判 NOT_ESTABLISHED。[报告](archive/rank_reversal_decisions/FINAL_REPORT.md)
- **位置：** `archive/{prospective_rank_reversal,rank_reversal_decisions}/`，本机 `*rank_reversal*_20261129`。

## 13 知识库缓存更新

- **问题：** 知识库发版后，哪些已缓存的答复需要重算、怎样改对？
- **结果：** G0 通过：pandas 的 16 道开发控制题修回了 6 个过时答复，新引入错误 0 个。之后两位盲审按用户完整请求评分：直接读当前文档 1/8，新增方法 0/8，新增方法因此被撤下。[止损](archive/kb_cache_updates/METHOD_DECISION.md) · [G0](archive/kb_cache_updates/G0_REPORT.md)
- **状态：** Codex 于 11-30 停止，包内 STATE 仍写着 ACTIVE（未改），G1 未开。包在 `archive/kb_cache_updates/`，本机 `kb_cache_updates_20261129`。

## 14 Goedel / Lean 证明器实验

- **位置：** 只在本机，`results/local_runs/first-proof-study-20261123/`（20G），没有汇总报告。11-23 启动的几个 Python 进程仍挂着，其中一个处于暂停状态。同期的 `native-minif2f-verdicts-*` 和 `semantic-decoding-feasibility-*` 与它相关，但归属未逐一核实。

## 15 固定候选的共享盲点

- 4 题、20 个候选补丁中，自由与主动验证、强模型直接判读、机械规则均选对 2/4，等于候选池上限；不能据此宣称主动验证有增益。
- [条件定理](experiments/shared_assumption/THEOREM.md)区分外部证据只是复述自检和分层校准能带来真正信息两种情况。[逐题证据和紧界](results/shared_assumption/README.md)。
