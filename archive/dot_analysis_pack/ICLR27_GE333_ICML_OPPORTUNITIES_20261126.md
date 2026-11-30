# ICLR 2027 均分 ≥3.33 语料：适合 ICML 2027 冲 Oral 的小算力方向（2026-11-26）

数据来源：本机 `/workspace/iclr2027_mean_ge_3.33_fulltext/`。分数是 Paper Copilot 在 2026-11-21 06:11 ET 抓的第三方快照，不是官方录用结果。1390 篇有全文，**本地没有审稿意见原文**，所以下文“审稿人为什么给高分”是我根据论文本身的卖点推断的，正式引用前要上 OpenReview 核对。中间产物在 `/workspace/icml_audit/ge333/`（corpus.pkl、rows.json、shortlist_abs.txt）。

## 0. 结论先行
- 这个池子里最有料、又最合您口味的，是**冻结表征的二阶几何（协方差、谱、度量）决定读出效果**这一簇：Whitening 线性探针、JLD、WCW、EXACT、谱投影 OOD、CLIP 质量方向、Concept-Blobs。它们各自拿了 3.33–3.67，**但全部只做分类、IQA 或全局任务，没有一篇做稠密读出**。这是最大的空白。
- 第二个高上限方向是**稠密感知的测试时算力分配**（该在哪儿看得更细）。锚点是 FoRE 和 CoordUp，再加 4.0 分的 Carve VFM。
- 推荐顺序：**D1 稠密读出的度量 > D2 测试时“注视”预算 > D3 稠密免反传 TTA > D4 稠密任务的 VFM 雕刻**。D1 是纯评测实验，4080 上 48 小时内就能判死活。
- 解码方向的附带警报：**同一个池子里有一篇 3.67 分（3;4;4）的论文，直接声称“精确幂采样”的实例最优性**，和我们 C* 的“Exact cost of power sampling / instance-optimal”框架正面撞车，详见第 6 节。这进一步支持解码止损。

## 1. 语料统计
| 项目 | 数量 |
|---|---|
| ≥3.33 总数 / Active | 1392 / 1375（16 篇 Desk Reject，1 篇 Withdraw） |
| Active 中 ≥3.5 / ≥3.67 / =4.0 | 284 / 242 / 38 |
| 视觉相关且非 LLM（标题加摘要用正则粗筛） | 351（其中 ≥3.5 的 66 篇） |
| ├ 冻结 VFM、表征几何、探针、等变 | 57（正文写明单卡或消费卡、未见 ≥8 卡的 20 篇） |
| ├ 免训练、TTA、OT、谱、能量类读出 | 38（小算力 11 篇） |
| ├ UQ、共形、选择性计算 | 17（小算力 8 篇） |
| └ 小规模 ML 机制（泛化、隐式偏置、优化） | 48（小算力 17 篇） |
| 以上四簇并集 | 134 篇（小算力 42 篇） |
| 拥挤簇的标题计数 | 多视图聚类 18；token 剪枝/合并 13；推测解码 11 |

“小算力”按正文提到的 GPU 用正则判断，是粗筛，具体每篇的算力见第 2 节。

## 2. 锚点论文（12 篇）
| # | 论文 | 均分 [评分] | 一句话机制 | 推断的高分原因 | 算力（原文） | 留下的具体空白 |
|---|---|---|---|---|---|---|
| 1 | **Carve VFM: Carving Specialists out of Generalists, Automatic Task-Specific Compression of Vision Foundation Models**（mztlVxoA85） | 4.00 [4;4;4] | 跨层按任务敏感度分配容量，层内“选择与恢复”联合决定，用闭式低秩修正把被删部分并回去 | 一条原则（选择和恢复不可分离）加闭式解；单卡几分钟；DINOv3 S/B/L 与 MetaCLIP-2，12 个基准；8 个配置里 7 个最佳 | 单卡几分钟（RTX PRO 6000） | 原文 Limitations 自己写了：**只做分类、512 张有标注校准图**；稠密预测和无标注校准都列为未来工作 |
| 2 | **Whitening Improves Robustness to Spurious Correlations in Linear Probes**（jyS8W0bWJR） | 3.67 [3;4;4] | 线性探针等价于最大间隔分类，会偏向大特征值方向；白化把谱拉平，从而减少对伪相关的依赖 | 机制解释干净（谱偏置），零先验、零标签，一行代码 | 很小 | 只做全局分类。作者承认的失败案例：MultiNLI 上大特征值方向恰恰有用。**什么时候该白化、白化多少**没有判据，也没碰稠密任务 |
| 3 | **JLD: Perceptual Distance through a Jacobian Lens**（HDZmeQWsiP） | 3.67 [3;4;4] | 用冻结编码器的 E[JᵀJ] 做早层特征上的拉回度量；100 张无标注图、35 秒拟合 | 几何解释清楚（拉回度量）；不需要人类标签；分辨率翻倍后相关性几乎不变（0.850→0.845） | 拟合 35 秒 | 只用于图像对的感知距离；度量有零空间（丢掉了 320 维）；**从没被用作稠密 patch 相似度** |
| 4 | **Do Not Cross the Boundary: Within-Class Whitening for Test-Time Adaptation**（RRmA0m7gUL） | 3.33 [3;3;4] | 域偏移会拉长每个类的协方差；用类平均的类内协方差白化倒数第二层特征，免反传、即插即用 | 有上界理论（越界概率），作为插件能稳定多种 TTA | 单卡 A6000 | 只做分类（ImageNet-C 等）；需要靠伪标签估类内协方差，稠密场景下的估计问题没碰 |
| 5 | **EXACT: Estimation–Support Asymmetry in Test-Time Adaptation**（mtgeo9qBIo） | 3.67 [3;4;4] | 全局统计量在数据少时更可靠，类别统计量随样本累积才变好；用覆盖度判据决定何时切换 | 一个反直觉又可验证的统计观察，免反传，7 个基准、4 种设置全部第一 | **单卡 RTX 5080 16GB** | 假设样本独立。**稠密场景里一张图有上千个 patch，但它们强相关，有效样本量远小于名义值**，这个不对称会怎么变没有研究 |
| 6 | **Spectral Projection Profiles for Out-of-distribution Detection**（b4IrzWdpW7） | 3.33 [2;4;4] | 在“表现良好”的模型里，OOD 样本集中在分类头的大奇异值方向；领先方向编码局部纹理，尾部方向编码全局结构 | 解释了为什么 logit 类 OOD 方法在强模型上失灵，并给出后处理分数 | 后处理 | 只用分类头的 SVD。**“领先方向是纹理、尾部方向是结构”在 patch 级是否成立**、对稠密读出意味着什么，都没测 |
| 7 | **Quality Signal Is Already There: Training-Free Cross-Domain IQA by Amplifying Latent Quality Direction in Frozen CLIP**（oK08t6zPoe） | 3.67 [3;4;4] | 质量信号在冻结 CLIP 里是潜在的（集中在少数成分、能量占比很小），放大这个方向即可 | 典型的“信号本来就在，只是被默认度量压低了” | 免训练 | 任务太窄（IQA）。背后的道理，即**默认余弦度量会压低低能量但有用的方向**，是通用的 |
| 8 | **Concept-Blobs: The Geometry of Concepts and Attribute Binding in Foundation Models**（FJ1uEPMYoW） | 3.33 [3;3;4] | 把概念建模成 (μ, Σ) 的马氏“团块”，组合用 Minkowski 和 | 范式性的表述，跨 CLIP、DINOv3、AIMv2、SigLIP2 | 小 | 只在 CLEVR 受控场景；**没用到真实分割或检索读出** |
| 9 | **Foveal Re-Encoding for Frozen Backbones**（wlT0Oy0zY1） | 3.33 [3;3;4] | 给冻结 DINOv3 加“中央凹”：按点查询预测该框按原生分辨率重编码后的特征，每次查询 2.8 ms | 25 个数据集、15 种以上读出；还发现学生在逐 patch 读出上超过老师，用方差缩减的“平均律”解释 | 训练用 2 卡，查询在 A6000 上测 | 作者自述：评测用的是 crop 级协议，**注视策略（看哪里）只是初步**，更丰富的策略留作未来工作；放大倍率只训练到 1.7–4.3 倍。**注意：它的读出里包含 in-context matching，跟您已投的工作相邻** |
| 10 | **CoordUp: Upsampling Any Feature Beyond the Megapixel Regime**（jbpfiDdn6c） | 3.33 [3;3;4] | 把特征上采样写成坐标条件算子，与特征维数无关；80 Mpx 只用 8.6 GB | 适用任意骨干，零样本迁移到 DA3 和 SAM3 | **训练用 4×A100** | 运行时间随输出线性增长（0.39 s/Mpx），作者自己说需要**稀疏查询**，但没给“查哪里”的策略 |
| 11 | **Read Where the Model Reads: Causal Anatomy of ViT Classification and Its Instruments**（Pv7EP7ebxg） | 3.33 [3;3;4] | 类别证据在 patch 流里形成，只在最后几层（“读窗口”）才写进 CLS；据此提出 RTLens | 推翻了 ViT 上常规的 logit lens 用法，5 个骨干，因果实验 | 小 | 只研究分类。**稠密任务的证据在哪几层、哪些层对稠密读出是冗余的**，没有答案（可以和 Carve 连起来） |
| 12 | **Global Average Precision for Representation Learning**（AsDkLi7mAk） | 3.67 [3;4;4] | 全体 query–candidate 对排成一个列表做 AP，可微替代 gSAP，可直接换掉 InfoNCE | 指出“相似度跨 query 不可比”这个被忽略的问题；同一阈值下召回最多到 4 倍 | 有 2×H200 的实验 | 需要训练编码器，算力偏大；但“跨 query 可比的相似度”对稠密读出（全图统一阈值）同样关键 |

另外两篇作背景参考（不当主锚）：**Linearizing Vision-Language ViTs Beyond the Training Resolution**（3.5，用了 RTX 4090）和 **Super-Resolution in the Right Latent Space: A Frozen Vision-Foundation Substrate**（3.33，用了 23 层融合的冻结 VFM 隐空间）。两篇都在说“冻结 VFM 空间是正确的底座”。

## 3. 四个 ICML 2027 候选方向

### D1（首推）稠密读出的瓶颈是度量，不是特征
- **(a) ICML 关心的普适命题**：冻结表征的特征谱各向异性，大能量方向偏向局部纹理（锚点 6），这会系统性地偏置**所有**非参数和线性读出，包括 kNN、原型、聚类、匹配和 OOD。只要用少量无标注图估一个**谱校正度量**（收缩白化，或 JLD 式拉回度量），就能同时修好这些读出。另外要给出**何时白化有害**的判据：领先方向与任务标签对齐时（锚点 2 的 MultiNLI 失败案例）。
- **(b) 为什么不是增量**：锚点 2/3/4/6/7 在五个不同子领域各自拿了 3.33–3.67，但都只做全局任务。D1 把它们统一成一个原则，并**首次落到稠密任务**上：同一个度量、一次拟合，在对应、语义分割探针、无监督分割和像素级 OOD 四类任务上同时涨点，还附带一条可预测涨跌的谱判据。卖点是一个原则加跨任务的一致提升，不是新模块。
- **(c) 48 小时判死活实验（4080 足够）**：骨干用 DINOv2 和 DINOv3 的 ViT-S/B 冻结特征；用 100 到 1000 张无标注图估 patch 协方差。对比 5 种度量：cosine、逐维标准化、ZCA 白化、Ledoit-Wolf 收缩白化、Jacobian 拉回。任务有四个：① SPair-71k 零样本对应 PCK@0.1；② ADE20K 和 VOC 的 kNN 与线性探针 mIoU；③ 在 COCO-Stuff 和 Cityscapes 上对 patch 做 k-means，比无监督分割 mIoU；④ RoadAnomaly 或 Fishyscapes 像素级 OOD（马氏距离与 cosine 比）。全部是前向加小规模线性代数，单卡几小时就能跑完。
- **(d) 风险与止损**：主要风险有三个。一是先验：图像检索里的 PCA 白化（Jégou & Chum 2012 一系）很早就有，必须证明稠密场景有新机制（例如 patch 谱的纹理/结构分离）。二是被逐维标准化或选对层这类简单基线吃掉。三是与您已投工作的边界：**主任务不能用单参考 in-context 分割**，要先人工确认已投方法有没有用到度量校正。**止损条件**：2 个骨干上，4 类任务里至少 3 类要有 ≥2 个点的稳定增益，并且要胜过逐维标准化和最佳层选择；达不到就砍。

### D2 稠密感知的测试时算力分配：往哪里看得更细
- **(a) 命题**：冻结视觉编码器的分辨率是一种测试时算力。按信息价值分配（预测的特征变化 × 读出敏感度）应该能在同等 FLOPs 下明显好过均匀提分辨率，并给出**稠密感知的测试时缩放曲线**。ICML 现在对“测试时算力”很买账，但几乎全是 LLM 的工作。
- **(b) 突破点**：FoRE 学会了“怎么看细”，CoordUp 明说需要稀疏查询，两者都没回答“看哪里、看多少”。D2 要给出免训练的选择器，加上近最优性分析（预算约束下的次模或背包问题），再用实测的 mIoU–FLOPs 前沿证明它压过均匀高分辨率。例如目标设为用约 30% 的 FLOPs 达到 2 倍分辨率的 mIoU（这是待验证的目标，不是已有结果）。
- **(c) 48 小时实验**：冻结 DINOv3 ViT-B，在 Cityscapes 和 ADE20K 上训练线性头（4080 上约 1 小时）。先做 oracle：把每个 tile 用 2 倍分辨率真实重编码，测逐 tile 的 mIoU 增益分布。再在 10%–50% 的预算下比较选择器：随机、边界密度、线性头熵、特征梯度范数、Jacobian 敏感度。
- **(d) 止损**：oracle 总增益不到 1.5 mIoU（说明天花板太低）就砍；最佳免训练选择器在 25% 预算下拿不到 oracle 增益的一半也砍。风险是动态分辨率和 zoom-in 方向的已有工作，以及 FoRE 作者自己做续作，做之前要查新。

### D3 稠密免反传 TTA：空间相关 patch 的有效样本量
- **(a) 命题**：EXACT 证明了“估计支持的不对称”，但默认样本独立。在稠密预测里，一张图给出上千个 patch，它们强相关，名义样本量会严重高估可信度。用**有效样本量（ESS）修正**的类条件均值和协方差收缩，可以给出何时切换到类别统计、白化多少的闭式规则。
- **(b) 突破点**：锚点 4 和 5（以及 GAIN）全部只做分类。D3 是第一个有统计判据的、免反传、逐图更新的稠密 TTA。
- **(c) 48 小时实验**：冻结 DINOv3 加线性头，在 Cityscapes 上训练，在 ACDC（雾、夜、雨、雪）上测试。对比：不适应、全局均值修正、EXACT 式切换、patch 级 WCW、ESS 修正版。
- **(d) 止损**：ACDC 平均增益不到 2 mIoU，或者打不过“测试时刷新原型”这个简单基线，就砍。风险是冻结 VFM 本身已经很鲁棒，可提升空间可能不大。上限是 solid accept；拿 Oral 需要 D1 的统一原则来托。

### D4（后备）稠密任务的无标注 VFM 雕刻
- **(a/b)**：Carve VFM（4.0）把稠密任务和无标注校准都列为未来工作；RTLens 表明 CLS 只在最后几层读取证据。命题是：稠密任务需要的容量分布和分类完全不同，可以用**保持 patch 协方差**（与 D1 共用同一套工具）代替标签做闭式雕刻。
- **(c)**：DINOv3 ViT-B，对后几层做截断或低秩，测 ADE20K 线性探针 mIoU 和 NYU 深度相对 FLOPs 的曲线，对比“直接取中间层再截断”。
- **(d)**：最大的风险是“稠密任务本来就偏好中间层”这个已知事实。如果简单截断就能做到差 1 个点以内，D4 就退化成调参，上限只是 solid accept。

## 4. 陷阱清单（看着在 4080 上好做，其实上限低或已经很挤）
1. **多视图聚类**：标题里有 18 篇，有几篇 3.67。数据集小、指标饱和、模块互相换皮，冲不了 Oral。
2. **ViT token 剪枝或合并做分割加速**（GrabMe、OraP、ADoRe、SparseSAM 等，剪枝/合并类标题 13 篇）：工程型提速，审稿人只会看加速比，很难提出 ML 原则。
3. **特征上采样器**（CoordUp 训练用 4×A100，加上 AnyUp、NAF、Upsample Anything、FoRE）：赛道正挤，训练也不算小。只有换成 D2 的“分配问题”才有意思。
4. **REPA 对齐目标**（Purify Before You Align，3.67）：看起来原理清楚，但要做扩散训练，原文用 A100/H100，4080 跑不出可信的 FID 曲线。
5. **在冻结 CLIP 里放大某个方向做小众任务**（例如 IQA，3.67）：容易复现，但被归为应用题，ICML 只认背后的通用原理（这部分已并入 D1）。
6. **共形和校准的纯理论**（Huber 污染下的区间长度等）：实验弱，不合您的口味。

## 5. 与已投工作的边界（必须人工确认）
D1 和 D2 都用 DINOv3 冻结特征。FoRE 的读出里也有 in-context matching。为避免和已投的单参考 in-context 分割重叠，**主实验不使用单参考 in-context 分割**，并需要您确认已投方法是否已经用了度量校正或局部重编码。本报告没有读取任何 CVPR/JETS 仓库内容。

## 6. 附：解码方向的先验风险（与本次选题无关，但影响止损判断）
**Exact Probability Powering from Samples Alone at the Collision Scale**（KegWkHURAG，3.67 [3;4;4]，OpenReview: https://openreview.net/forum?id=KegWkHURAG）。它只用样本就按 p^k 精确采样（Collision-map CFTP），需要 Θ(n^{1−1/k}) 个样本，而拒绝采样需要 Θ(n^{k−1})。它还证明任何对所有分布都精确的采样器必须先看到输出 k 次，因此其方法是**实例最优**的（平方情形下常数因子 < 11）。这与我们 C* 框架里的“精确 p^α 采样、实例最优、代价夹逼”在叙事上高度重叠。设定不同：它只有样本，我们能读出概率。但审稿人一定会拿来比较。如果解码线继续，这篇必须引用并说清区别；它也进一步支持止损。
