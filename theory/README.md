# theory/

27 篇证明，全部在 `proofs/` 下，按题分组如下。题号对应 [../RESEARCH_INDEX.md](../RESEARCH_INDEX.md)。每篇的核验状态写在文件开头。旧题的证明不移动，因为笔记和结果文档都链接到这些路径。

## 9 A1 双源精确乘积采样（当前候选）

状态：11-30 Claude 内部审查没有发现错误，[审查报告](../experiments/pro_screen/REVIEW_20261130.md)。外部专家核验尚未做；`two_source_adaptive_fallback` 和 `two_source_implementation_cost_bounds` 的证明正文还没审。

- [two_source_product_complexity](proofs/two_source_product_complexity.md)：Exact product sampling from two sample oracles，主定理。
- [two_source_asymmetric_allocation](proofs/two_source_asymmetric_allocation.md)：Separate oracle costs when one source is a point mass。
- [two_source_adaptive_fallback](proofs/two_source_adaptive_fallback.md)：双源精确乘积采样的非对称查询保证。
- [two_source_implementation_cost_bounds](proofs/two_source_implementation_cost_bounds.md)：Bounding the cost of the recorded exact baselines。
- [two_source_rare_overlap_efficiency](proofs/two_source_rare_overlap_efficiency.md)：First-order oracle costs at rare overlap with persistent modal masses。
- [two_source_three_by_two](proofs/two_source_three_by_two.md)：Which oracle should receive the fifth query?
- [two_source_instance_optimality](proofs/two_source_instance_optimality.md)：逐实例最优（11-30 Claude 草稿，未经他人核验）：每个输入上成本 ≍ max{1/√Z, m/Z, 藏匿尺度}。

## 10 Resolution law

- [resolution_law](proofs/resolution_law.md)：Outcome resolution and the cost of sharing a trajectory。文中的核对脚本在 `archive/resolution_law/tests/`。

## 4 前缀分叉与重抽

- [prefix_sampling](proofs/prefix_sampling.md)：Two different questions about prefix sampling。

## 2 精确首达

- [first_passage_core](proofs/first_passage_core.md)：preserving the original policy's clock, output, and verification costs。
- [certified_thinning](proofs/certified_thinning.md)：one read rule, one lower bound。
- [lazy_power_mh](proofs/lazy_power_mh.md)：Exact early rejection for power-sampling MH。
- [speculative_first_passage](proofs/speculative_first_passage.md)：what cheap information can skip, and what it cannot。
- [one_sided_first_hit](proofs/one_sided_first_hit.md)、[marked_forward_horizon](proofs/marked_forward_horizon.md)、[stopped_weighted_ranking](proofs/stopped_weighted_ranking.md)、[forward_first_hit_candidate](proofs/forward_first_hit_candidate.md)。

## 1 冷启动 IMH 审计（旧论文）

- [three_channels](proofs/three_channels.md)：Three information channels，汇总篇。
- [cold_risk_bound](proofs/cold_risk_bound.md)、[variance_scaled_floor](proofs/variance_scaled_floor.md)、[small_overlap_joint_frontier](proofs/small_overlap_joint_frontier.md)、[tail_profile_frontier](proofs/tail_profile_frontier.md)。
- [fixed_target_power](proofs/fixed_target_power.md)、[fixed_target_extensions](proofs/fixed_target_extensions.md)。
- [long_horizon_two_source_frontier](proofs/long_horizon_two_source_frontier.md)、[normalization_disclosure_half_variance](proofs/normalization_disclosure_half_variance.md)、[normalizer_estimation_black_box](proofs/normalizer_estimation_black_box.md)、[pro_moment_frontier_original](proofs/pro_moment_frontier_original.md)。

## 文献

- [related_work/literature_review.md](related_work/literature_review.md)
