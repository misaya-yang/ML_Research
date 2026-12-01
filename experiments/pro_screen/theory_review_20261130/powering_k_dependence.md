# T2：单源概率幂采样，任意输入的多项式成本

设 k≥2，\(S=\sum_x p_x^k,\ s=S^{1/k}, q_x=p_x^k/S,\ \mu_k=EJ_k\)，其中 Jₖ 为首次 k 重碰撞。

**已证明：**
\[
\max\{\mu_k,\mathrm{CR}_k(p)\}\ \le\ \inf_B E_p T_B
\ \le\ E_pT_{\rm batch}\ \le\ 80k^2/s
\ \le\ 440 k\,\mu_k.
\]
同一个算法不需要知道 p、支撑大小、S 或 μₖ。它在所有分布上的归一化成本至多线性随 k 增长。另有均匀大 k 的第三下界，使 \( \max(\mu_k,\mathrm{CR}_k)\) 不能成为 k 一致的常数因子刻画。

## 1. 停时 KL 和 CR 下界（已证明）

任取均值零有界 h，令 \(p_\theta(x)=p_x(1+\theta h_x)\)，取 \(|\theta|\|h\|_\infty<1/2\)。若 \(E_pT=\infty\) 无需证明。对有限停止记录（含独立内部随机种子），似然比恰为前 T 个逐步似然之积：可按 T 的取值分割，在每一片用有限前缀 Radon–Nikodym 公式。加总 log 似然的期望合法，因为单步 log 比有界且 \(E_pT<\infty\)。是否调用第 i 个样本仅取决于之前样本和种子。故
\[
E_pT\,D(p\|p_\theta)
=D(\mathrm{transcript}_p\|\mathrm{transcript}_{p_\theta})
\ge \mathrm{kl}(q_\ell(p)\|q_\ell(p_\theta)).
\]
这样不需要交换参数导数和不定长停时，也不要求邻域的 \(E_{p_\theta}T\) 有界。支持不变，允许无限可数个正质量标签。用有界 Taylor 展开和支配收敛，左侧每次调用的 KL 为 \(\tfrac12\theta^2 E h^2+O(\theta^3)\)；右侧二阶项为 \(\tfrac12\theta^2 (E[h a_\ell])^2/[q_\ell(1-q_\ell)]\)，其中
\[
a_\ell(x)= kq_\ell\!\left(\frac{1_{x=\ell}}{p_\ell}-\frac{q_x}{p_x}\right),\qquad E a_\ell=0.
\]
对 \(0<q_\ell<1\)，\(a_\ell\) 有界，因为 \(q_x/p_x=p_x^{k-1}/S\)。取 \(h=a_\ell\)（其方差为零则下界零）得到 \(ET\ge E a_\ell^2/[q_\ell(1-q_\ell)]\)。展开即任务书公式；退化标签不纳入上确界。对于有限支持取最大值，可数支持取上确界。见证引理给出 \(T\ge J_k\) 路径逐点。公平硬币和任意至少两点的有限均匀分布均有 \(\mathrm{CR}_k=k^2\)。

## 2. 留出批次任意输入上界（已证明）

令 M 为残余批次的最大占用，至多 n 个样本。恒等式
\[
g_k(M)=\sum_{j=0}^{k-1}\binom{M+j}{k-1}
\le \frac{k}{(k-1)!}(M+k)^{k-1}
\]
来自对 \(\binom{\cdot}{k}\) 望远镜求和。若 \(X=\sum_\ell(c_\ell)_{\underline k}\) 是有序 k 重匹配总数，则 \(M\le k-1+X^{1/k}\)：对 M≥k，每个下降阶乘因子至少 M−k+1；对 M<k 直接成立。又 \(EX=(n-k)_{\underline k}S\le n^k S\)，不存在的阶乘计 0。由 \(L^k\) 三角不等式及幂均值，
\[
E(M+k)^{k-1}\le (2k+ns)^{k-1}.
\]
于是对 \(ns\ge16k^2\)（因 s≤1，此时 n≥16k²），
\[
\frac{E g_k(M)}{\binom nk S}
\le
\frac{k^2}{ns}
\left(1+\frac{2k}{ns}\right)^{k-1}
\left(1-\frac{k-1}{n}\right)^{-k}
\le \frac{e^{1/4}}{16}<1/9 .
\]
最后用 \(-\log(1-x)\le2x\) 对 \(x\le1/2\)。残余的预期匹配数不超过 \(\binom nkS\)，故 Jensen 给出成功概率 ≥.9。对 k、2k、4k… 的全新批，首个达标 n₀ 小于 \(2\lceil16k^2/s\rceil\)，累加前段成本 ≤n₀、后段 ≤\(n_0/(1-.2)\)，合计 <\(80k^2/s\)。精确性来自选择固定位置子集后残余独立，见 T3。

另由并界 \(P(J_k\le x)\le\binom{\lfloor x\rfloor}kS\le(esx/k)^k\)。积分到 \(x=k/(es)\)，得到 \(\mu_k\ge k^2/[e s(k+1)]\ge k/(2es)\)。相反，对 \(p_x^{k}/S\) 的权重取各标签第 k 次出现时间的期望加权，得 \(\mu_k\le \sum_x (p_x^k/S)\,k/p_x\)，不过线性比较只需前一个下界。代入得 \(80k^2/s\le160e k\mu_k<440k\mu_k\)。

**与任务书阈值 \(\tau_k\) 对齐。** 第 3 文件的覆盖引理对 α=(k) 直接给 \(ET_{\mathrm{batch}}\le C(k,K)\tau_k\)，同一尺度用每批样本数而非批次编号定义。上面的矩方法不需要该引理，给出比它的粗常数更强且明确的线性因子。

## 3. 均匀源确有第三下界（已证明）

令 p 在 N 个标签上均匀，\(L=\log N\ge16\)，整数 \(k\ge L\)。对每个 j 植入
\[
p^j=(1-\delta)p+\delta e_j,\quad
a=N^{1/k},\quad \delta=(a-1)/(N+a-1).
\]
这样 j 与其它任一原标签的质量比恰为 a，幂后返回 j 的概率为 \(N/(2N-1)>1/2\)。由于 \(L/k\le1\)，\(\delta\le 2L/(kN)\)，每步 \(D(p^j\|p)\le\chi^2(p^j,p)\le N\delta^2\le4L^2/(Nk^2)\)。取 \(t=\lfloor Nk^2/(1600L)\rfloor\)，则 \(tD\le L/400\)。

设 \(L_j\) 是 t 前缀似然比，截断上限 \(\sqrt N\)，备择下丢失概率 \(\varepsilon\le 2/400+2/(eL)<.051\)（与 T1 同一正对数尾界）。与 T1 同理，互斥输出事件给出备择平均 \(P_j(T\le t,\mathrm{out}=j)\le N^{-1/2}+\varepsilon\)；非对角二阶矩 \((1-\delta^2)^t\le1\) 给出前缀混合 TV ≤\((\varepsilon+\sqrt{N^{-1/2}+2\varepsilon})/2\)。因此基准 \(P_p(T>t)\ge 1/2-N^{-1/2}-\varepsilon-\mathrm{TV}>1/4\)，故
\[
E_p T\ge Nk^2/(12800\log N).
\]
这出现在**固定均匀输入**；算法必须也对非均匀备择精确。因 \(\mu_k\le Nk\)（等待预先任选标签第 k 次出现）且 \(\mathrm{CR}_k=k^2\)，当 \(N,k/\log N\) 都趋于无穷，该第三项可超过二者无界倍。公平硬币 \(s^{-1}\le2\)，所以反而得到 \(\Theta(k^2)\)。

## 4. 基线和未解决项

**二元基线不可省。** [后续补记](binary_powering_optimality.md) 证明原论文附录 B.1 已知的首次到达随机游走，在二元承诺下对每个偏率都逐点最优，公平时最优期望恰为 \(k^2\)，而非只知道 \(\Theta(k^2)\)。因此，撞倒公平硬币上的 CFTP/早停拒绝不能当成二元算法新意；真正的上界贡献是不作二元承诺、允许任意未知可数支撑，且对所有输入成立。

原论文 [Exact Probability Powering, Appendix B.1](https://openreview.net/forum?id=KegWkHURAG) 的两标签 CFTP 成本等于 \(\mu_k/S\)。早停拒绝成本是 \((2+\sum_{i=2}^{k-1}\sum_xp_x^i)/S\)，公平硬币上等于 \(3\cdot2^{k-1}-2\)（对 k≥2）；它也指数增长，但比原论文的 CFTP 明显强，不能省略。两者均可与留出法比较；第 3 文件还给出了与早停拒绝安全轮转的 \(2\min\) 保证。探索 REPORT 的模拟存在报告过的计数 bug；本证明不用这些成本数字或修正百分比。

未解决：一般实例随 k 一致的常数因子刻画，均匀大 k 的 \(O(Nk^2)\) 与 \(\Omega(Nk^2/\log N)\) 之间剩余 \(\log N\) 因子；以及实际哪个输入族上批次法更接近下界。不能用本定理声称留出批次法每个输入均比 CFTP 或拒绝采样快。

后续补充见 [均匀输入的高概率下界及多源不同调用成本](uniform_powering_tail_by_cost.md)。它给出本节单尖峰识别归约的尖锐门槛，不证明精确采样算法的匹配上界。

2026-11-30 后续：均匀输入的数量级缺口已由 [留出前身门控的精确上界](uniform_exact_powering_matched_upper.md) 闭合；一般异质输入与首项常数未解。
