# A*：先定义要控制的分布、可接受误差及其实际代价

**目的不是证明某个新门更快，而是把精确采样从一个孤立算子做成可决策的研究问题：在只能抽样时，什么时候改变温度真的改变了用户关心的分布？需要多少预算，精确性何时值得买？**

## 从失败倒推，不再复制旧队列

- 旧卡已跑 CALM-L 局部采样计时、截尾、整数幂和 PoE，并在顺序队列上负责 CALM-XL / Qwen 双视角。长程包不排任何这些旧阶段，不用 sparse TV 抬高效果，不以超时后剔除运行的交付冒充精确。
- 对旧 CALM-L 16 语境、16,384 抽构造的有限经验律，记录的 k=2 TV 中位约 0.877；仅仅因为评估只输出 2,000 条而必然产生的中位 TV 下界约 **0.862**。k=8 的中位 0.014 只看完成子集，每语境中位交付率仅 **4.55%**。另一独立面板中 11/24 个 4,096 抽语境全无重复。旧图不能作为真实分布差异或下游损害的证据（审计数字在 \`receipts/\`）。
- [Stanford NLP 的 semantic temperature 原文](https://www-nlp.stanford.edu/blog/maximum-likelihood-decoding-with-rnns-the-good-the-bad-and-the-ugly/) 已提出按语义类别调温、类别内保留条件分布。若没有样本黑盒复杂度、真实后果或实机可控性的新证据，不把该目标说成新方法。
- [CALM §5](https://arxiv.org/html/2510.27688v1#S5) 已证明精确分数幂可做；[ICLR 对照及作者回复](https://openreview.net/forum?id=KegWkHURAG&noteId=OtEQoEFHLV) 也有候选匹配位方案。基础 A2 只主张相对这些方法的固定非整数全域逐实例紧界、受限信息类额外代价。不要使用录用分数替代理论标准。

## 两个要证伪的假设

1. **需求粒度**：模型样本转成用户动作之前做温度，能因为等价原始样本的拆分而反转选择；这在实际模型上是否稳定改变真实词补全，而非只改变一张分布图？对照必须包括同预算的 action-aware 多数/empirical power（不强迫精确抽样），以及同预算、相同生成来源的 chunk 温度。受限等待时间必须将失败留在分母。精确采样不赢便宜的同粒度近似，不卖“一定要 exact”。原始记录可通过只看类别的选取规则零额外调用保留；精确性是算法的性质，不是文本质量保证。
2. **精度的价格**：实现“用户允许容差”的观察复杂度并非只能在精确和任意启发式之间二选一。优先看有上下界的有限预算精度阶梯；明确可知的结构和全域完全未知是两种信息权限，严禁把有限结构下的较快精确混合称为推翻全域下界。真实应用要证明一个事前指定误差会改变是否继续抽样、是否升级模型或是否交付的决策。只要高准确率而不用保持分布时，直接选择器是真基线，不是论文需要绕过的对手。

## 论文怎么分岔

| 结果 | 主张 | 下一步 |
|---|---|---|
| 正确方向的粒度反转、同预算真实任务净提升、且间隔排除零或最强廉价策略明确输 | 理论 + 可见的生成控制后果；如果廉价语义基线同样好，新贡献是诊断/接口，不能写精确门的应用胜利 | 只向第二套冻结校准或模型确认扩，别再调原留出集 |
| 分布差异稳定，但不改善既定下游且廉价方法持平 | 可解释的温度表示偏差，不足以主打应用 | 保留复杂度主线，语义实验做边界图，停止扩大模型 |
| 探针高噪声、重放数据有限、真实方向不稳定 | 证据不足，不是真实偏差已被证实 | 不用换指标补，优先真实观测或保留纯理论 |
| 得到独立的容差阶梯上下界，并能预测现实的代价分界 | 可发的主贡献候选，比一个 synthetic speedup 强 | 先明确最近工作覆盖范围，再考虑更强应用；不保证 Oral |

完整工作必须逐语境/问题配对看预算内交付与实际成本；置信区间以题目或语境为单位。对选门的 dev、最终 holdout 及再次确认独立层标记；全部实跑成本都计入。原四臂或 CPU 模拟不算本包的实机结果。

## Positive theorem found during preparation: the exact finite-budget frontier

In a promised family of M named pairs, each pair has known odds ρ between its larger and smaller atom; the orientation of each pair is unknown. For a fixed exponent α, the target fraction of mass on larger atoms is H_α=ρ^α/(1+ρ^α). After n draws let D_n be the maximum absolute within-pair count imbalance. The **exact minimax TV** with at most n samples is
\[
 (H_\alpha - \mathbb E H_{D_n})_+.
\]
Reason: under independent random orientations the posterior a proposed label is large is completely determined by its two counts. Best possible posterior success is H_(D_n). The maximizer chosen symmetrically across all names/orientations distributes mass uniformly within each true tier, attaining the TV lower bound; if it is too concentrated, mix with a lower-tier-mass symmetrized policy to hit H_α. Padding makes the lower bound valid for any stopped policy with the same hard cap. This is **not** the unconstrained unknown-distribution result. If arbitrary label output is permitted the named universe is known; a witnessed-output variant for n≥1 can mix with the first IID draw instead of unseen labels.

The α=2.75, ρ=2 threshold H_α−H_2 is **0.0705865**. On this family, crossing this error tolerance into higher requested fidelity changes the leading draw scale from a two-collision to three-collision regime. Exact finite caps are possible with known shape; this does not contradict the lower bound for all unknown inputs. Root independently checked every orientation for 42 grid choices via rational enumeration. See \`core/check_frontier_independent.py\` and the full proof/audit in \`benchmark/\`. A CPU demonstration of this mathematical family is not a GPU or application result. Whether real systems require that error tolerance remains an empirical question.

## 用真实答卷池先淘汰不值上卡的主张

在同一批 64 候选上，7B MATH500：随机 71.87%，按 2.75 次幂随机 81.35%，简单多数 82.80%；AIME60 分别 6.90%、13.86%、18.33%。升幂不会改变同一题最高频标签，不能击败在原任务上什么也不改的多数法。选择性准确率的跨题排序可能不同，但已有简单频率/熵对照更强，不以这个旧证据再跑数学池。

剩余调度探索改成独立模型和 ANLI：**便宜模型看起来可能错**不等于**昂贵模型值得叫**，后者还可能把本来做对的题改错。先在独立 R2 量真实救援/损害并交叉拟合，对照多数、置信、熵、普通 learned-error 等；固定资源后仍有可行动的优势才在 R3 确认。它不是“首次做模型路由”，也不要求改变抽样分布。

### Strengthening: a known spectrum can still force linear cost

See [the multi-tier theorem](core/MULTITIER_FRONTIER.md). With known tier mass values and counts but hidden names, the exact limiting TV frontier of sublinear sampling is the distance to the closed convex hull of **integer** powered tier laws. Two tiers permit interpolation and sublinear exact sampling. With a third distinct tier, a separating functional witnesses an obstruction at any noninteger exponent. There are explicit α=2.75 examples where **every** sublinear algorithm has asymptotic worst-case TV at least **1/7**, despite being given the full probability spectrum. This is a supporting result under a specified information contract, not a claim the exact tier pattern occurs in any model. [Sampling Correctors](https://arxiv.org/abs/1504.06544) and [Perfect Lp Sampling in a Data Stream](https://epubs.siam.org/doi/10.1137/18M1229912) are adjacent distinct problems; their estimand or resource model differs. Priority still requires further primary-source audit.
