# 后续研究备选：黑盒分布变换的局部近似与全局精确

状态：**用户提供的后续研究线索，独立复审中**。不替换当前论文主张，不把候选上界或附件数值算作已完成成果，不由此启动 GPU。

## 核心问题与已检查的部分

同一个未知有限类别 IID 源，只可读 n 个标签，目标是 M 个独立的幂分布输出。区分三种契约：

1. **局部联合近似**：对声明的局部参数邻域，要求全部 M 个输出的联合 TV 趋零。Fisher 比率来自高斯局部实验比较，不等于在固定点的下界；若可为单个已知点设计近似器并只考核该点，直接抽已知的目标分布即可。
2. **通用最终精确、按时交付**：算法对所有未知源最终精确，统计 n 抽前的交付率。交付条件下的子分布不声明精确。低于固定替代源给出的 KL 比率，存在严格正间隙时，以完整的 n 输入和 M 最终输出来比较似然，指数上界成立：在按时事件，$\mathbb E_0[1_{\{T\le n\}}\exp(L_Y-L_X)]\le1$；其余用两个边际的浓缩分别控制，不要求输入与输出独立。与现有[有限截止传输](../scripts/a1_fractional/budget_hull/ORAL_FINITE_DEADLINE_TRANSPORT.md)接合。
3. **硬预算理想耦合近似**：要求两个端点的整份联合分布逼近最大耦合，而不是只近似各自边际。单阶段选择偏差是相对最终生成律的 TV，不是对真实标签的统计校准。

有限二分类、内部源 $p$、$\alpha>1$，设 $q=p^\alpha/(p^\alpha+(1-p)^\alpha)$。局部 Fisher 比率为 $\alpha^2q(1-q)/(p(1-p))$。全局 KL 比率为 $\alpha(2q-1)/(2p-1)$（$p=1/2$ 处连续值 $\alpha^2$）；非公平源由反射替代源 $1-p$ 取到。附件推导的关键是半对数几率坐标下 $\tanh(\alpha x)/\tanh(x)$ 在正半轴递减。以 $p=0.8,\alpha=2.75$ 为例，局部约 1.000、全局约 4.385。**附件单独给出的上界仍是技术草稿；已有活跃分支给出若干不同模型下的可达证明，须按下列范围比对，而非重新宣称突破。**

对于二元预览 Y、最终 Z，若策略仅按看到的 Y 选择保留或等待，令修订率 $r=\Pr(Y\ne Z)$，端点边际差 $\Delta=\operatorname{TV}(\mathcal L(Y),\mathcal L(Z))$，则输出相对最终分布的最坏 TV 是 $(r+\Delta)/2$。写 $a=\Pr(Y=1,Z=0)$、$b=\Pr(Y=0,Z=1)$，该差为 $\max(a,b)$。这不是任意可见轨迹策略的多阶段结论。对硬 n 抽的理想最大耦合，附件的二元 $n^{-1/2}$ 阶线索值得独立复核：非负 Bernstein 概率通过对数几率中点不等式遭遇一侧折角，匹配上界可用经验概率与公共均匀数。当前不外推锐常数或一般 K。

## 已有内部工作：不要重复计算为新成果

- [局部近似容量](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_APPROXIMATE_LOCAL_CAPACITY.md)（Air 工作提交 `3a4babc5`）已写固定有限维紧内部、整词 TV 和付费 pilot 下的精确/近似比较，局部转换不是本附件新结论。
- [紧区间精确容量](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_COMPACT_SMOOTH_FACTORY_CAPACITY.md)（`02f4fcad`）已有光滑、远离边界、全区间精确的构造；另有[全有限单纯形固定中心](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_SHARP_FINITE_EXACT_DEADLINE.md)、[未知中心和有限真实支撑的付费 pilot](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_ADAPTIVE_EXACT_KL_RATE.md)、[顺序交付吞吐](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_ADAPTIVE_STREAMING_CAPACITY.md)和[抽数强逆及相同二元闭式](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_RAW_RATE_STRONG_CONVERSE.md)。以上是活跃分支的内部证明线索，不作为当前主文新定理；区分有限维、紧区间、随机性计费、渐近期望吞吐与固定批量/有限时限。
- [二元闭式、有限 ROC 检查和优先权边界](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/BINARY_ESCORT_CAPACITY_COROLLARIES.md)（`7548e559`）提供[复算代码](../assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/binary_escort_deadline_roc.py)。[展平不可能性](../theory/proofs/a2_power_flattening.md) 已经存在，不能再作为新发现。两点强逆也需对照 [Buscemi、Sutter、Tomamichel](https://arxiv.org/abs/1907.08539)。

## CPU 优先：哪个结果会改变论文

- **第一关：有限预算验证，别重做已有渐近证明。** 先固定二元 p、α 和预算比，按现有两源 ROC/对偶给上界，用可证可行的稳健传输表给下界；明确高概率渐近、有限 n/M 与一组墙钟读数的区别。复算附件的 128–8192 数据并给出代码和误差控制；普通 plug-in 和方差修正做同预算、同源、同整批指标对照，计入付费 pilot 和 residual repair。
- **第二关：证明核对。** 对照已有固定中心与付费适应两套证明，核验附件的高斯残余是否有更短而独立的有限率构造，或在哪些更弱承诺、维度增长、上下文或截止定义下真正扩展。逐项检查占位、输入行预算、所有源的输出列支配和边界。若不闭合，不画新三相定理图。
- **第三关：近似与选择性使用。** 真正的同预算对手包括普通 plug-in、方差修正/局部转换以及强自适应近似；单个经验分类概率偏差不能替代整批 TV。先裁定最大耦合的有限预算阶是否相对既有 Bernstein/工厂文献仍有新意。可用 [Sample Amplification](https://proceedings.mlr.press/v119/axelrod20a.html) 与 [统计复杂度/Le Cam 比较](https://arxiv.org/abs/2201.04315) 划清哪些是既有实验转换，哪些是最终精确且按时交付特有。
- **只有前三关产生明确预测，才申请原生 CALM 检验。** 独立校准集学到 $F(p)$ 后，用仅样本接口实现该概率变换；校准到金标与采样忠实度分别打分。多分类、类别权重、展平、语义 UQ 暂作延伸，不自动改主稿或开新卡。$\alpha<1$ 且允许点质量和无界隐藏尾部时有不连续性障碍；应用应先指定有限字母表或尾约束。
