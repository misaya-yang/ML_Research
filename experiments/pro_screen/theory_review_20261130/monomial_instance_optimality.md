# T3：一般单项式的正面定理、下界和缺口

**已证明。** 任意未知可数源、任意已知整数指数 α、Z>0，留出批次法精确且期望成本有限。下文给出 \(E T\le 10dR\tau_\alpha\)、一个显式矩上界、逐源见证、联合停时信息下界，以及适用于异质源的隐藏植入下界。这里 \(d=\sum_j\alpha_j\)。**尚未证明**的是任意 α 时，所有下界足以匹配该批次阈值。

## 1. 精确性与正面查询上界（已证明）

沿 α 比例取 \(n_j=\alpha_j n\)。定义
\[
A(n)=\prod_j\binom{\alpha_j n}{\alpha_j},\quad
B(n)=E\max_\ell g_\alpha(c(\ell)),\quad
\tau_\alpha=\min\{n\ge1:A(n)Z\ge K B(n)\}
\]
其中 \(B(n)\) 用完整批计数，包住原算法残余计数，\(K>0\) 任取。以 \(D=C'+\max g_\alpha\) 做留出包络。固定来自每个源的 αⱼ 个位置，匹配时被选且接受的条件概率为 \(1/D\)，余样本与这些位置独立且不读取其标签，因此整个单批输出标签 \(\ell\) 的概率是 \(A(n)E(1/D)\prod_jp_{j\ell}^{\alpha_j}\)。各阶段都精确；Jensen 给成功率 \(\ge A(n)Z/(A(n)Z+B(n))\)。\(B(n)=O_\alpha(n^{d-1})\) 由下述多项式或简单计数得出，而 \(A(n)\ge n^d\)，故阈值有限。

**占用覆盖引理（已证明）。** 若 \(n\ge n_0\ge1\)，则
\[
B(n)\le 2^d(3d n/n_0)^{d-1}B(n_0).
\]
Vandermonde 给出
\[
g_\alpha(c)=\sum_{0\le\beta\le\alpha,\ \beta\ne\alpha}
\left[\prod_j\binom{\alpha_j}{\beta_j}\right]\prod_j\binom{c_j}{\beta_j}.
\]
为避免逐项取 max 后丢掉同一侧期望，固定每个混合位置组合，将它按系数展开为与 β 对应的项；分别控制 \(B_\beta(n)=E\max_\ell\prod_j\binom{c_j(\ell)}{\beta_j}\)。对源 j、βⱼ>0，把 αⱼn 个位置分块，块长 \(\lfloor\alpha_j n_0/\beta_j\rfloor\ge\alpha_jn_0/(2\beta_j)\)。任何 βⱼ-子集都在某 βⱼ 个小块的并内，能选择不足 βⱼ 时可添其他块，因为总块数至少 βⱼ。每个并的大小不超过 αⱼn₀。块组合数至多 \((3\beta_jn/n_0)^{\beta_j}\)；βⱼ=0 的源忽略。对每个并的组合取 max 后求和，用补齐样本耦合界 \(B_\beta(n)\le(3dn/n_0)^{|\beta|} B_\beta(n_0)\)。最后 \(B_\beta(n_0)\le B(n_0)/a_\beta\)，其中 \(a_\beta=\prod_j\binom{\alpha_j}{\beta_j}\)，而满足 β≠α 的 β 向量至多 \(\prod_j(\alpha_j+1)-1\le 2^d\)。加总即所述界。

直接把 \(A(n)/A(n_0)\) 按每个下降阶乘因子比较可得至少 \((n/n_0)^d\)。所以令 \(R=\max\{1,9\cdot 2^d(3d)^{d-1}/K\}\)，任意 \(n\ge R\tau_\alpha\) 单批成功 ≥.9。第一档 dyadic 尺寸小于 \(2\lceil R\tau_\alpha\rceil\)；几何求和给 \(E T\le10dR\tau_\alpha\)。

**显式矩上界（已证明）。** 记 \(S_\beta=\sum_\ell\prod_jp_{j\ell}^{\beta_j}\) 对非零 β，规定 \(S_0=1\)。因为非零 β 的 max ≤ sum，而零项本身等于 1，有 \(B(n)\le\sum_{\beta<\alpha}a_\beta d^{|\beta|} n^{|\beta|}S_\beta\)。此处 \(\beta<\alpha\) 指逐项 ≤ 且不等。令 \(L=9\cdot2^d\max_{\beta<\alpha}a_\beta d^{|\beta|}\)，且
\(n\ge \max\{1,\max_{\beta<\alpha}(L S_\beta/Z)^{1/(d-|\beta|)}\}\)。
每一项至多 \(n^dZ/(9\cdot2^d)\)，和不超过 \(A(n)Z/9\)。纳入所有失败批次的期望查询数最多为上述 n 阈值的 \(10d\) 倍。它是保守上界，不当作匹配的复杂度。

## 2. 见证与停时信息（已证明）

**任意指数的逐源见证。** 假设有正概率在某源 j 只见过 \(m<\alpha_j\) 次 ℓ 就输出 ℓ。取一个有正概率的有限停止路径（源、标签和输出都可数），固定使该路径发生的内部种子集合。构造备择：令源 j 的 ℓ 质量恰为 ε，其他路径上标签保留固定比例的正质量；同时赋一个 \(b\ne\ell\) 常量正质量。其余源以固定比例混入 b，所有路径概率仍正。分母 ≥ b 的固定正单项式，故精确输出 ℓ 的概率是 \(O(\epsilon^{\alpha_j})\)，但该路径概率是 \(\Omega(\epsilon^m)\)，矛盾。若标签宇宙只有一个元素问题是平凡的，本引理假设至少两个可用标签。于是对实 x，\(P(T\le x)\le Z\prod_j\binom{\lfloor x\rfloor}{\alpha_j}\)，从 0 积至 \(b=(\prod_j\alpha_j!/Z)^{1/d}\) 得 \(ET\ge db/(d+1)\)。逐源 Wald 还给 \(EN_j\ge\sup_{\ell:p_{j\ell}>0}\alpha_j\pi_\ell/p_{j\ell}\)。对 αⱼ=1、原质量为零而其它源为正的情形，可用 T1 的 ε 耦合补出下界；αⱼ>1 时该一阶耦合不能给对应正下界。

**逐源与联合 CR。** 对每源选独立的有界均值零路径 \(p_{j,\theta}=p_j(1+\theta h_j)\)。停止记录 KL 仍等于 \(\sum_jEN_j\,D(p_j\|p_{j,\theta})\)，因为决定下一源先于该源样本，看第 2 文件。令
\[
a_{j\ell}(x)=\alpha_j\pi_\ell(1_{x=\ell}/p_{j\ell}-\pi_x/p_{jx}),\quad v_{j\ell}=E_{p_j}a_{j\ell}^2.
\]
在原支持求值。正目标质量标签的 \(a_{j\ell}\) 有界： \(\pi_x/p_{jx}\le 1/Z\)。输出二元事件给
\[
\sum_j \frac{v_{j\ell}}{EN_j}\le\pi_\ell(1-\pi_\ell)
\quad\Longrightarrow\quad
ET\ge\frac{(\sum_j\sqrt{v_{j\ell}})^2}{\pi_\ell(1-\pi_\ell)}
\]
对 \(0<\pi_\ell<1\) 成立；取 \(h_j=a_{j\ell}/EN_j\)，再用 Cauchy–Schwarz。零方差的源略过，零预算且有正方差不可能（只扰动该源右式仍为正）。

## 3. 异质隐藏命题（已证明）

固定预算 t≥1 和至少 \(n\ge e^{400}\) 个候选标签。每个备择都对同一隐藏标签 i 做源 j 污染 \((1-\delta_j)p_j+\delta_j e_i\)，其中 \(0\le\delta_j<1\) 不随 i 变。将源分为似然源集合 I（i 在相应支持中且 \(p_{ji}\ge m_j>0\)）和耦合源集合 J。只需：
\[
\prod_j\delta_j^{\alpha_j}\ge Z,\qquad
t\sum_{j\in J}\delta_j\le 1/32,\qquad
2t\sum_{j\in I}\delta_j\log(1+\delta_j/m_j)\le(\log n)/400.
\]
则基准 \(ET\ge t/4\)。证明：目标对植入标签≥1/2，J 的前 t 带总 TV≤1/32；I 的联合前缀 KL ≤第三式。各自与基准的似然比相乘，异标签的交叉二阶矩为 \(\prod_{j\in I}(1-\delta_j^2)^t\le1\)。截断、互斥输出事件、混合 TV 三步完全按 T1 的 L3，常数相同。不要求候选标签原先同为目标支持，也不要求耦合源给它正质量。可优化 t、源集合与 δ；这还不是可读出的匹配尺度。

## 4. T4 与剩余缺口

- **竞速反例（已证明）。** 两个独立普适精确算法先各完成同一目标的精确采样，再依输出人为延时：一个遇到 a 不延时，另一个也遇到 a 不延时，遇其它标签则延时。选任何 \(0<\pi_a<1\) 的实例，延时通过额外丢弃查询实现。令延时 \(L\to\infty\)，只要至少一个隐藏输出是 a、两个内部采样成本都 finite，其完成必先于非 a；两者都非 a 时不可能选出 a。竞速返回 a 的概率趋于 \(1-(1-\pi_a)^2>\pi_a\)，故存在有限 L 使竞速有偏。先用**已经结束的独立历史**选择下一次算法仍精确，原 [ICLR 投稿补充 F.4](https://openreview.net/forum?id=KegWkHURAG) 已用这一思路；不能把它等同于 cold-start 的最小常数竞争保证。
- **一个可用的冷启动组合（已证明）。** 把留出批次法和早停拒绝通过独立逻辑样本带逐查询轮转竞速，得到精确单输出，\(ET_{\rm race}\le 2\min(ET_{\rm batch},ET_{\rm reject})\)。留出法在任何确定的成功批次内的标签均为 π，故输出独立于自己的查询停时。早停拒绝以每源预定次数、预定次序读一个全相等试验（首个不等就失败）；所有成功试验恰需 d 次查询，之前失败试验的数量与长度不影响成功标签，故亦满足输出与自己的停时独立。竞速胜负和并列规则仅依两边停时，独立带保证获胜者条件输出仍为 π。轮转总调用数 ≤2 倍较小的自身停时。均匀不保证省于 CFTP，但单峰或高集中时自动利用早停拒绝，不需要拟合历史。
- **未解决。** 一般异质 α 如何从每个大的混合最大占用项，抽出相匹配的见证、信息或异质隐藏证据；以及单输出能否对 CFTP 和留出法的期望成本做到逐实例常数竞争。没有在受计数 bug 影响的对照数据上推导下界。
