# ICLR'27 #31517 全文核对（2026-12-05 EST 10:40–11:20）
来源：/workspace/icml_audit/iclr31517/iclr31517_main.pdf（32 页，PDF CreationDate 2026-11-17 05:52 EST）。用 pdftotext 提取正文和附录 A–F 并全部读完。行号 L531–533、L1470–1480 与作者 rebuttal 引用的位置一致，所以这就是**修订版**。下文"L"是论文页边行号。

## 0. 论文实际包含什么（与我们相关的部分）
- Thm 1（§2.1）：Collision-map CFTP（Algorithm 1）精确输出 q_k，E N ≤ C_k µ_k ≤ kC_k/‖p‖_k，C_2 = 691/64。
- Thm 2（§3，证明在 A.8）：任意 universal exact sampler 的输出标签在返回前至少出现 k 次，所以 N_B ≥ J_k a.s.，且"适用于成本的每个分位数"（L212）。
- Lemma 6（A.2）：detailed balance（重命名论证）。Lemma 7（A.3）：default+exceptions 表示。Lemma 8–10（A.4–A.5）：pair contraction，以及**块数 T 的几何尾** P(T>k+ℓ) ≤ min{1, b_kρ_k^ℓ}，对 p 一致。Eq. (2)：块长生存函数 e^{−(‖p‖_k t)^k/k!} ≤ P(τ_k>t) ≤ φ_k(‖p‖_k t)。Eq. (6)：E N = µ_k E T（Wald）。
- Prop 4、13（§6、B.2）：均匀输入 E T_n → k+1−r_k，k=2 时为 8/3。Prop 12（B.1）：两标签 T ~ Geom(p^k+(1−p)^k)，fair coin 的 E N 为 5、33/2、93/2。Prop 14（B.3）：k 随 n 增长时的障碍。B.3：均匀 3 标签、k=2 时 µ_2 = 26/9，E T = 225/91，E N = 50/7。
- §8 Discussion（L531–535）：**"Noninteger powers α = k + β ≥ 2 can be sampled exactly by accepting our output x with probability p_x^β through a Bernoulli factory (Mendo, 2019) … Open questions include the collision scale for fractional powers, sharing samples across outputs as in batch settings, and the cost of approximate sampling."**
- C.1（L1424–1427）：对 Mendo (2019) 的评论是"**a noninteger power has no direct analogue of the stopping rule that waits for a label's kth occurrence**"。
- C.3（L1468–1480）：CALM 的精确方案 = 整数段组拒绝 + 小数段 Bernoulli 工厂（Mendo）；本文 CFTP "could replace the rejection sampler in the integer stage"。
- A.8 末尾（L1052–1054）：**"The proof is not an amortized lower bound for multiple outputs and does not extend to approximate outputs or additional likelihood access."** C.3 末（L1490–1491）：amortization across multiple outputs 会改变 Thm 2 的比较类。
- F.4：exact hybrid（先跑 32 个 CFTP 输出，之后每 32 个输出按过去的样本选 CFTP 或 rejection）。F.3：live generation 每批 32 个请求，未用的生成留给下一个输出。
- 全文**没有**：α∈(1,2) 的任何处理；分数阶算法的伪代码或成本分析；P(N>n) 的多项式尾、重尾类、精确常数；多输出联合 TV；近似（预算截断）输出的下界；停时门硬币；惰性交错。

## 1. 逐条复核 NOVELTY 判定
| 我们的结果 | 全文核对结论 | 判定变化 |
|---|---|---|
| cftp 对 q_k 精确（P7 §1–2） | Thm 1 + Lemma 6/7 + A.6 完全覆盖，Lean 验证 | 不变：**已知** |
| P1 R3"每块以 ≥Z_k 合并 ⇒ CFTP 指数尾" | Lemma 10 给出**对 p 一致**的几何尾，比我们依赖 Z_k 的界更强；Prop 12 的证明里也有"常值块概率 = S_k" | **新增"已知"**：R3 降级为引用 Lemma 10；P2 的 k≥2 常数可改用 Lemma 10 + Eq.(2)，得到对类一致的常数（更好） |
| 惰性交错（P7 §3） | 全文无。C.1 只提到 read-once CFTP（Wilson 2000）、Fill 的可中断算法，都不是惰性交错 | 不变：新，工程级 |
| sample_old 精确 + E[T_old] 恒等式 | 精确性：§8 L531–533 + C.3。恒等式：论文只有 Eq.(6) E N = µ_kE T，没有分数阶成本公式。我们的公式 = Eq.(6) + Wald + Mendo Thm 2 | 不变：**已知 / 直接推论**（PDF 里没有 rebuttal 中的均匀阶 max(n^{α−k+1−1/k}, n)；我们的公式在均匀输入上恰好给出这个阶，见 §2） |
| **停时门硬币 p_xμ_r/r（interleaved_image_wald）** | 全文无。而且论文**明确**把"collision scale for fractional powers"列为开放问题（L534），并在 C.1 说分数幂"没有等待第 k 次出现那样的停止规则" | **加强为"新"，且直接回应论文的开放问题**。均匀输入实测见 §2：Image Θ(n)，§8 方案 Θ(n^{1.25}) |
| Z(2) 一致尾 n^{−ρ}、κ 常数、ρ=1 无 log | 全文无尾概率的多项式界，只有 T 的几何尾、块长的 Gamma 型尾（都是轻尾）。重尾来自 Mendo 段，论文没有分析 | 不变：设定新 |
| Z(1)（任意算法、可近似/弃权的 TV 下界） | Thm 2 只针对 universal **exact**；A.8 明说"does not extend to approximate outputs" | 不变：新。技术与 Thm 2/A.8 的 ε→0 非负多项式证据论证同源，必须引用 |
| 定理 G（M 输出联合 TV） | A.8 明说"not an amortized lower bound for multiple outputs"；§8 把跨输出共享样本列为开放问题 | 不变：新（陈述层面） |
| S 重述 | 同上，论文无 | 不变 |
| α∈(1,2) 的任何结论 | 论文只处理 α = k+β ≥ 2，k=1 没有定义 | 我们的 α<2 结果不与论文重叠；但 **"ICLR §8 臂"在 α<2 是错误的标签**（见 §3） |
| D7′ | 无关 | 不变 |

## 2. 复刻臂（sample_old）对 §8 的忠实度 — **判定：忠实**（α≥2）
- **CFTP**：Algorithm 1（L270–293）与 `fractional_power.cftp` 逐行对应。COLLISIONMAP 返回 (y, keys(M)\{y})；初始 d←y、D←{x↦x}；更新 d′ = lookup(D,y,d)，D′ = {x∈A : lookup(D,x,d) ≠ d′}，直到 D=∅。代码里 exc 的键是 seen\{winner} = A，相同。
  - 论文的精确成本**逐个精确复现**（numeric/p7/iclr_cost_check.py，Fraction 精确）：fair coin k=2/3/4 的 E N = 5、33/2、93/2；均匀 3 标签 k=2 的 µ_2 = 26/9、E T = 225/91、E N = 50/7，**全部恒等**。
  - 原封代码 MC：均匀 n=2^20、k=2 为 3457±33（2000 次），论文预测 3422、模拟约 3400，z = 1.07。
- **k 与 α**：parse_power 取 k = ⌊α⌋、β = α−k；α=2.75 时 k=2、β=3/4，与 §8 的 α = k+β 一致。
- **Mendo 工厂**：§8 只写"Bernoulli factory (Mendo, 2019)"，rebuttal 写硬币是"a fresh sample equals x"。复刻的 power_coin 就是 Mendo Algorithm 1 取 f(p)=p^β（d_j = β/j），每次翻币一个新抽样，E[翻币数] = p^{β−1}。在 Mendo 论文里这正是渐近最优的版本，所以复刻**不弱于**论文的描述。拒绝后重新跑 CFTP 取新候选，这是精确性必需的；论文没有给出任何复用方式。
- **复刻可能弱于论文的地方**：
  - (a) F.4 exact hybrid 要先有 32 个输出的历史，**M=1 时退化为纯 CFTP**；M=32 时前 32 个也全是 CFTP。所以 P4 的 M1/M32 都不受影响。
  - (b) 集中分布上，early-abort rejection 比 CFTP 便宜约 10%（论文 Table 3）。P4 已经包含 pair_mendo 臂（= CALM 精确方案的 early-abort 版），覆盖了这一点。
- **复刻可能强于论文的地方**：没有发现。
- **批处理**：论文 live 实验每批 32 个、未用的留给下一输出。P4 用 256 微批、各臂按 dev 分别调预取，所有臂都保留未用的付费行。M=1 时留存无影响。粗粒度对抽数少的 Image 更不利（55% 的 Image 尝试在第一个 256 微批内完成），所以相对论文协议，P4 对 Image 是**保守**的。
- **均匀输入、α=2.75 的标度**（numeric/p7/uniform_frac_scale.py，回执 C++，n = 10^3/10^4/10^5）：

  | n | 复刻 §8 平均抽数（/n^1.25） | Image 平均抽数（/n） | Image/§8 |
  |---|---|---|---|
  | 10^3 | 20,773 ± 330（3.69） | 3,133 ± 47（3.13） | 0.151 |
  | 10^4 | 336,657 ± 5,211（3.37） | 28,750 ± 428（2.88） | 0.085 |
  | 10^5 | 6,294,334 ± 179,270（3.54） | 249,388 ± 6,426（2.49） | 0.040 |

  §8 臂符合 E[K]n^β + n ≈ 3.34n^{1.25} + n（rebuttal 的阶）；Image 符合定理 E 上界 c·n^{(1+β)/2} + 2n = Θ(n)。Lemma W 在均匀输入上约为 d·n = 0.25n，所以 **Image 在均匀输入上达到下界的阶（常数差约 10×），§8 方案差 n^{1/4}**。注意：这只是均匀输入上的"阶匹配"，不是对一切输入的 instance optimality。

## 3. CFTP+Mendo 成本公式与 X1 的 Lemma W
- **成本公式**：X1 的 C 臂在 k=1 时用 (1+Z_b)/Z_α，k=2 时用 K2·Z_2/Z_α + Z_{1+b}/Z_α（K2 由 MC 得到）。与论文 Eq.(6)（K2 = µ_2E T）一致，小数段用 Mendo Thm 2。论文没有分数阶公式，无可冲突之处。
- **α∈(1,2) 的标签问题（需改）**：论文只定义 α ≥ 2。k=1 时 sample_old 就是"抽一个样本 + Mendo"，即 CALM 两段式取 n=1，根本不用到 ICLR 的 CFTP。X1 主表里 α<2 的"C = ICLR §8 CFTP+Mendo"应改名为"CALM/Mendo（k=1，一抽 + Mendo）"；它与 P、O 数值相同，本来就是同一个过程。X1 的结论（α<2 时 C 最好、路由无增益）不受影响，但**不能写成"在 α<2 与 ICLR 比较"**。
- **Lemma W 与 Thm 2 的关系（需改引用，且下界可以加强）**：
  1. Lemma W 第 2 步"N_i ≥ ⌈αm_i⌉"就是 Thm 2/A.8 的 ε→0 证据论证，推广到非整数 α（第 r 次出现贡献 ε^r，精确性要求 O(ε^α)，所以 r ≥ ⌈α⌉）和多重数 m_i。**必须引用 ICLR Thm 2**；新的部分只有第 1 步的 score identity 和多重数推广。
  2. 同一论证直接推出 E N ≥ µ_{⌈α⌉} = E J_{⌈α⌉}（任何精确算法的输出标签至少出现 ⌈α⌉ 次，所以 N ≥ J_{⌈α⌉}）。在 X1 的 1024 个语境上与 LW 比较（B = µ_2 已在 x1_contexts.jsonl 中）：

     | α | µ_2/LW 中位 | µ_2 > LW 的语境比例 | 最大 µ_2/LW |
     |---|---|---|---|
     | 1.1 | 0.0003 | 0% | — |
     | 1.25 | 0.0069 | 0% | — |
     | 1.5 | 0.357 | 0% | 0.92 |
     | 1.75 | 0.949 | 16.8% | 1.11 |
     | 2 | 0.998 | 42.4% | 1.65 |

     所以 **Lemma W 不是一致更强**：α ≥ 1.75 时应改用 max(LW, µ_{⌈α⌉})。α=1.5 主判据不变（µ_2 从未超过 LW），C/max 中位仍为 1.794。α=1.75 时 C/max 中位从 1.897 降到 1.869，α=2 时为 2.026。

## 4. 对我们主张的威胁
1. **P4 头条措辞**：PDF 证实"ICLR §8 = CFTP + Mendo，α ≥ 2"，复刻忠实，M=1 下 hybrid 不适用，所以"快于本地 ICLR §8 复现"成立。仍须保留"本地复现，非作者二进制"的说明。
2. **α<2 的任何"对 ICLR"表述都要删掉或改名**（论文不覆盖 α<2）。
3. **Lemma W 必须引用 ICLR Thm 2**，且在 α ≥ 1.75 应与 µ_{⌈α⌉} 取 max，否则审稿人会指出我们的"已证下界"比对方现成的界还弱。
4. **R3 应引用 Lemma 10**（对 p 一致的几何尾），不能作为我们的贡献。
5. **机会**：论文自己把"分数幂的碰撞尺度"列为开放问题，并断言分数幂没有类似的停止规则。我们的 r-碰撞停时门恰好给出这样的规则：均匀输入上从 n^{1.25} 降到 Θ(n)，与 Lemma W 同阶。这是对对方开放问题的直接部分回答，**值得作为主卖点**。但目前只有均匀输入上的阶匹配和定理 E 的一般上界，没有一般输入的 instance optimality；Image 的门成本是直接 Mendo 门的 r 倍（X1 发现），在集中分布上可能输。
6. 对方全部定理有 Lean 验证；我们的证明没有外部复核，状态必须如实标注。
