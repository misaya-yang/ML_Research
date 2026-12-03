# ICML 2027 研究检查点 · 2026-12-02 19:49 UTC

| 方向 | 已能裁决 | 尚缺的实证或权限 |
|---|---|---|
| A1 纯样本校正 | 四标签移动族上，允许任意独立试点、先定单阈值且付满主批的最优成本为 \(\Theta(k^{7/4})\)，局部校正为 \(\Theta(k^{3/2})\)。固定五标签例的整套算法阶优势被更强的独立试点＋递归竞速对照否决。 | 不能据此声称超过已经包含同一局部校正的竞速。四个新增有限配置尚待阶段 B 决定。[算法、证明和有限检验协议](../a1-exact-receipt-crosscheck-20261202/DECISION.md) |
| A1 已有模型样本 | MATH500 的 7B 纯样本 1.5× 中位加速门在 \(k=2\) 至 8 全部关闭。AIME 独立 60×64 已评分，8 阶上限 16.14127×。Mistral 冻结 24 题的中位成本比下界 1.868516343461×，点估 9.46842×。 | AIME 上限仅保留空间；Mistral 的 A100 32 调用试点三法各交付 0/9、1/9、0/9。先审现有 21 题 CPU 的短预算问题，再决定新 GPU。[完整 M4 回执](REPORT.md) · [A100 首轮及后续](../a1-exact-receipt-crosscheck-20261202/REPORT.md) |
| A1 两源付费分数 | 在已锁的结构族上，付费读锚点与参照点可得精确混合采样器，对纯样本与最佳单向拒绝有严格分离。 | 已有答案文本没有给出目标状态的准确分数。可枚举的两分片例由直接法胜出，真实应用仍缺满足访问合同的实例。[原独立裁决](../../../experiments/a1_rescue/DECISION.md) · [答案状态与 token 权限](../../../experiments/a1_rescue/ANSWER_SCORES.md) |
| Agent 正确率 | 四个旧池的上限为 2/4，Astra 初判、自检、自由和主动 pi 都已达到。14508 的错误源定位到接受小写指数的宽松读法，且实际选解收益取决于计分合同。理论上同样的单源错率可以支持完全不同的多查收益。 | 保留自主找到足以改变强基线提交的必要条件这一问题。公开框 500 个、已知排除 13 个。40 题仅做两臂天花板筛查，需批准入组与最多 160 次推理。[失败与定理](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-agent-acceptable-sets-20261202/DECISION.md) · [抽样承诺和执行入口](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-agent-selector-ready-20261202/README.md) |
| Claude duet | 本机和远端 `duet` 均为 `93c3757`。64 个冻结根上，若结果距 5% 门槛至少 0.005 token/轮，前向 17、反向 148 条完整原生条件行足以保证判符号。 | 真实后继新增 0 行，真实收益未裁决。需在冻结的两个模型与各自分词器上采集。[方向、界与已准备的采集/计分入口](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-duet-partial-rows-20261202/DECISION.md) |

**执行顺序。** 待用户决定的即时工作是四个 A1 有理数配置、21 道已有开发题各两条 32 抽带的五法 CPU 比较，以及 40 道 Agent 天花板筛查。前两项新增 GPU 调用均为零。若短预算 CPU 门槛通过且方差支持，再申请至多 768 调用的 A100 串行开发检验；独立 250×64 的无截止迁移留出另审。Agent 的正式强模型方法比较需要另外计入强模型费用。Pi 源码已快进到上游 `08556dc68`，4 题封票和拟议配对的执行版本仍以 manifest 绑定的 `cf8c2dc0` 为准。[21 题入口与判据](../a1-recursive-control-20261202/REPORT.md) · [运行时与盲锁](/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-agent-selector-ready-20261202/replay.manifest.json)
