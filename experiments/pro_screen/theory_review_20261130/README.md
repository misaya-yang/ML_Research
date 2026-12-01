# A1 理论存档：从两源乘积到整数单项式

这组文件是 2026-11-30 至 12-01 的理论稿和内部核验记录。问题是只访问独立样本 oracle，在未知可数支持上按整数单项式目标精确输出。这里的成本是**全部 oracle 调用**，不是墙钟时间或 LLM 准确率。原双源证明及旧冻结结果保持不变。

## 主证明

1. [固定整数次数，全异质输入的逐实例最优性](exact_monomial_instance_optimality_full.md)：同一个留出采样器在整个正归一化常数输入域精确；混合占用阈值同时给上界与对任意普适精确、自适应选源算法的逐实例下界。匹配常数允许依赖总次数。内含结构性零概率、换测度和停止时间处理。配套[仅样本参考实现](exact_monomial_sampler.py)；其标签查找强调只要求相等性，不是高性能实现。
2. [单源全次数定理及共同均匀输入](exact_powering_complete_theorem.md)：把次数的依赖也显式纳入逐实例理论；与固定次数的全异质结论分开读，不能把它的次数一致性推广到全部异质输入。
3. [独立审核与同目标不同成本的构造](pro_theorem_audit_and_group_overlap.md)：三源、同一个三标签均匀目标、相同归一化常数，改变交集之外的共享关系，可把最优成本的对数因子从三分之一次方变成三分之二次方。
4. [固定 TV 容差下的下界](monomial_approximation_robustness.md) · [已知非等价 oracle 价格](weighted_monomial_instance_optimality.md) · [事先承诺源均匀的对照](uniform_source_promise_comparator.md)：分别区分近似、查询价格与先验承诺三个不同模型。

## 补充

- [两源专项审核](T1_review.md)、[一般单项式早期稿](monomial_instance_optimality.md)、[次数早期稿](powering_k_dependence.md) 为演进记录；同范围用上面的完整主证明。
- 均匀高次的常数窗口、预算尾部和多次 IID 输出缓存下界见 `uniform_*.md`。单次输出的常数阶匹配不等于领先系数闭合，也不等于多输出已匹配。
- 二元特例见 `binary_*.md` 与 [周期随机游走](periodic_binary_monomial.md)。这里的矩与等号结果都有各自的偏置、价格和输出数假设，尤其不能把二源单输出的完整分类外推到一般多输出。
- 文中原有的数值检查是来源报告记载，本次未重跑其整套数值附件。没有外部同行评审、优先权结论或真实模型上的性能保证。[1.5B 池快照](../a1_pool_snapshot/REPORT.md) 单列实证状态。
