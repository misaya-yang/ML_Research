# ICML 2027 · 证据与去留

[周末实验与证据交接](experiments/a1_fractional/budget_hull/colab_pipeline/WEEKEND.md)

依据：是否改变下一步研究决策、能否独立用作理论组件、或是否是核对关键结论不可缺的原始回执。计划、初稿、重复统计和无独立增量的细节移出当前 Git。全量历史不改写。

## 保留的研究组件

[A1 当前入口：2026-12-04 已核验证据与下一步](experiments/a1_fractional/budget_hull/README.md) · [基础理论、Lean 与历史快照](experiments/a1_fractional/core_readout/README.md)。

| 路线 | 结论边界 |
|---|---|
| 精确整数幂采样 | [单源草稿](experiments/pro_screen/theory_review_20261130/exact_powering_complete_theorem.md)给统一于次数的点态复杂度；[异质多源](experiments/pro_screen/theory_review_20261130/exact_monomial_instance_optimality_full.md)的常数可随总次数变化。[差异与审查](experiments/pro_screen/theory_review_20261130/pro_theorem_audit_and_group_overlap.md)。这两个条件不能混讲；不是模型端推理提速。 |
| 非整数锐化与 CALM | [Wald 门与理论边界](Claude_worksapce/A_STAR_Long/core/WALD_STOPPED.md) · [A100 实测](Claude_worksapce/A_STAR_Long/A100_RESULTS_20261203.md#4-frozen-word-frontier-holdout-a100-80gb)。词级留出共 48 个语境、87,552 次 GPU 试验。Wald 在与 factorial-640 均值延迟接近时降低经验 TV，两个冻结近似对照的 p95 均更低。 |
| A2 非整数幂 | [展平 (0<\alpha<1)](theory/proofs/a2_power_flattening.md)的有界/无界、稀有新标签代价是内部理论组件；没有做完优先权核验，不替代锐化 (\alpha>1) 的最优复杂度。 |
| Agent 失败机制 | [四题逐候选评分](results/shared_assumption/official-score-receipt.json)：20 个候选里 9 个通过，但仍有两题候选全错；当代对照都 2/4，未显示新选择器增益。Astropy #13453 的 callable 自测给五个补丁都打 9/10；[改用题时契约的等价格式串](experiments/agent_correctness/paired_ceiling/format-tests-13453/scores.json)后只有两个官方通过的补丁保留 9/10，不过原最短补丁本身就对，最终增益为零。重复生成同类自测不能补足不同契约；不要只换一种投票。 |

## 只保留会改变决策的负结果

- **A1 子后验不做主线。** [60/60 终稿](archive/a1_rescue_evaluation/DECISION.md)：AIME 阶段 0 通过，但集中度方法不如单特征，三个子后验问题无一个同时满足预注册成本和精度条件。另一支混合访问理论不推翻这个裁决。单源 Mistral 24 题冻结经验分布上，把平衡递归一致纳入逐题最强对照后，中位调用比 **9.47×，20/24 超过 1.5×**，[逐题回执](archive/a1_rescue_hybrid/receipts/a1-recursive-control-20261202/audit.json)。严格裁决另列：[同一固定面板的确定性下界](archive/a1_rescue_hybrid/receipts/a1-exact-receipt-crosscheck-20261202/results.json)为中位 **1.8685×**，至少 **13/24** 严格大于 1.5×。真实 A100 小样本计时只交付 1/27，前缀 0/9，未证明提速；这三种口径不混用。
- **扩散：缓存重加权，不是引导，给出了已观察的收益。** [E6 的 128 单元回执](results/diffusion_audit/e6_summary.json)：引导加库 0.05841，重加权加独立样本 0.05589；配对差 +0.00252，95% 区间 [−0.00346, +0.01004]。这是当前 MDG 的判退，不是所有引导的不可能性。
- **前缀复用：节省过程成本不能冒充提高答对率。** [MBPP56 小审计](results/first_passage/mbpp56_audit/README.md)保留真实同读出回执和可运行计数检查：同为 35 正确、6 错误、15 无交付，56 条路径一致；历史串行耗时缩短，不能外推吞吐或原生采样质量。
- **Duet：读多少模型概率可裁决是单独的信息预算问题。** 正向 top-20 有[相同观测、不同判决的两世界证书](experiments/duet_partial_rows/certificates/indistinguishable_all.json)；17/148 是给定固定根表、效应间隔等约束的充分读行预算，不是实测模型胜出。历史全套材料见本机快照的 `experiments/duet_partial_rows/`，真实新读行实验未启动。复跑还需 M4 的 `results/local_runs/duet-partial-identification-goal-20261202/panel.json`，不属 Git。
- **旧对照只留教训。** 冷启动模型公开结构后，动态规划在旧 16 个 HMM 任务上全对且不需抽样；评测配比的同题选权收益在独立题集缩水。两者留在旧快照，不作为现有路线。
- **其余旧题，含完整论文登记、阅读包、准备中的 40 题、旧文稿、旧试点和重复推导**，只存本机完整快照和 Git 历史，不占当前目录。
