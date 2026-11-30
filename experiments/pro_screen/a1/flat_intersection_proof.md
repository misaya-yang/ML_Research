# 两个未知离散分布的精确乘积采样：平坦支撑的完整交集相图

## 协议与定理

算法可自适应询问两个独立 IID 样本流，可比较标签，并使用与输入独立的随机性。输入为可数标签空间上的任意概率分布，只要求 $Z=\sum_i p_iq_i>0$。一次输出的目标为 $\pi_i=p_iq_i/Z$。算法必须对每一对满足条件的输入精确。下面评估均匀分布时，算法并未获得均匀性、支持、$N$ 或 $k$。总成本 $T=N_p+N_q$ 包含全部失败批次。

**定理。** 设 $p$ 和 $q$ 分别在 $N$ 元集合 $A,B$ 上均匀，$|A\cap B|=k\ge1$。令 $d\ge1$ 为下式的唯一解，$t_*=Nd/\sqrt{k}$。

$$
d^2\log(e d\sqrt{k})=\log(eN).
$$

一个对全协议有效、与 $N,k$ 无关的精确算法在每个上述实例上使用 $O(t_*)$ 次期望查询。每个普适精确算法在每个上述实例上的期望成本至少为 $\Omega(t_*)$。两界常数可取为绝对常数。$N=k=1$ 时取 $d=1$。

当 $k=1$，复杂度为 $\Theta(N\sqrt{\log N/\log\log N})$。当 $k=N^\gamma$、$0<\gamma\le1$ 固定，复杂度为 $\Theta_\gamma(N/\sqrt{k})$。当 $k=\exp(\sqrt{\log N})$，乘在生日尺度上的因子为 $\Theta((\log N)^{1/4})$。这些结论针对每次输出的查询数。若预先承诺输入均匀，共同标签的对称性可以改变所需成本。

## 上界

在相互独立的大小为 $t,t$ 的批次中，$a_i,b_i$ 为左右标签计数，$C=\sum_i a_i b_i$。对每个标签等于 $i$ 的匹配位置对，从各侧删掉其一个位置，用剩下的计数定义

$$
D=C'+1+M',\qquad C'=\sum_j a'_j b'_j,\qquad M'=\max_j(a'_j+b'_j).
$$

空表的最大值取零。因为补回匹配对后 $C=C'+1+a'_i+b'_i\le D$，每条匹配边可赋予选择概率 $1/D$，这些概率的和至多为一，余下概率拒绝本批。实现只需先均匀选一条边，再以 $C/D$ 接受。对固定潜在边，删去它的两侧位置后，剩余样本与该边两侧标签独立。因此某批返回 $i$ 的概率精确为 $t^2 p_iq_i\,\mathbb E[1/D]$。这里 $D$ 按另一组 $t-1,t-1$ 个独立样本计算，与 $i$ 无关。所有成功批次的条件输出均为 $\pi$。这一留出重算的接受步骤属于 ensemble rejection sampling 原理，等值匹配允许计算精细的补回上界。[Deligiannidis, Doucet & Rubenthaler, Ensemble Rejection Sampling](https://arxiv.org/abs/2001.09188)

令 $M_s$ 为两侧各取 $s$ 个样本后的最大标签总计数。Jensen 不等式给出单批成功率

$$
s_t\ge\frac{t^2 Z}{1+(t-1)^2 Z+\mathbb E M_{t-1}}.
$$

算法依次取 $t=1,2,4,\dots$ 的全新独立批，无需先估计尺度。对于任意输入 $M_{t-1}\le 2t$，故 $s_t\to1$，算法几乎必然停止，且期望成本有限。

在定理的平坦输入上 $Z=k/N^2$。取 $C_0=1024$，$t_0=\lceil C_0t_*\rceil$，$H=\lceil 32C_0 d^2\rceil$。各个标签的总计数由独立 Bernoulli 变量相加，均值至多 $\mu=2t_0/N\le(2C_0+2)d/\sqrt{k}$。对至多 $2N$ 个标签作 Chernoff 并界，有

$$
\Pr(M_{t_0}\ge H)\le 2N(e\mu/H)^H\le 2N\exp[-32C_0 d^2\log(e d\sqrt{k})].
$$

后一个不等号来自 $32C_0/[e(2C_0+2)]\ge e$。又 $M_{t_0}\le2t_0$，所以 $\mathbb E M_{t_0}\le(32C_0+2)d^2$。将更大的样本块分为长度至多 $t_0$ 的批，再用最大值的次可加性，得到对 $t\ge t_0$ 均有 $\mathbb E M_{t-1}\le 2(t/t_0)(32C_0+2)d^2$。由于 $t_0^2 Z\ge C_0^2 d^2$，此后的每个批次成功率至少 $3/4$。到第一个 $t\ge t_0$ 的总成本为 $O(t_0)$，其后每步成本翻倍而存活概率至多乘以 $1/4$，故 $\mathbb E T=O(t_*)$。

## 下界一：共同观察

普适算法输出 $i$ 前，两个来源均须见过 $i$。反证时取一个有正概率返回 $i$ 却在某一侧未见 $i$ 的有限停止记录。令该侧对 $i$ 置零，对记录中的其他标签赋正质量，并令另一侧给记录中的所有标签及某个 $j\ne i$ 正质量。还可给第一侧 $j$ 正质量保证 $Z>0$。该有限记录仍可发生，在新输入上输出 $i$ 却不合法。随机化算法可将内部随机性条件化于有限的询问来源与标签记录，论证不变。标签宇宙假设含至少两个可用标签。

因此若 $T\le s$，两侧各自最初 $s$ 个 IID 样本之间必有匹配。预先生成这两个前缀后并界得到 $\Pr(T\le s)\le s^2 Z$，继而 $\mathbb E T=\Omega(1/\sqrt Z)=\Omega(N/\sqrt{k})$。此界处理 $d$ 有固定上界的情形。

## 下界二：随机隐藏的共同标签

设 $N\to\infty$ 且 $d\to\infty$。这已涵盖生日界与声称尺度的所有无界差距。定义 $U=A\setminus B$，$m=|U|=N-k$。由定义式 $\log(e\sqrt{k})\le\log(eN)/d^2$，故 $k=N^{o(1)}$、$m\sim N$。取 $J$ 在 $U$ 上均匀，并在两个源中植入同一个 $J$。

$$
a=d\sqrt{k}/N,\qquad b=\sqrt{k}/(Nd),\qquad
p^j=(1-a)p+a\delta_j,\qquad q^j=(1-b)q+b\delta_j.
$$

对大 $N$，$a,b\in(0,1)$，且 $ab=Z$。在 $A\cap B$ 上保留的未归一化乘积总质量为 $(1-a)(1-b)Z$。植入 $j$ 的乘积质量为 $b[(1-a)/N+a]\ge ab=Z$，因此每个备择的精确目标分给原共同集合至多 $1/2$。原输入则必须以概率一输出这个集合中的标签。

固定 $\eta=1/16$ 与 $t=\lfloor\eta Nd/\sqrt{k}\rfloor$。考虑两侧**各自**的前 $t$ 个原始样本，足够回放任意算法在总查询预算 $t$ 内的行为。与原始 $q$ 的共同耦合可用概率至多 $tb\le\eta$ 在这个前缀触发任一植入。这个界对给定 $J$ 也成立。先在每个备择耦合掉 $q$ 的改动，就可在 $q$ 仍独立且服从原分布时，只比较 $p^{J}$ 的混合前缀与 $p$ 的前缀。

记 $X_j$ 为基准 $p$ 的这 $t$ 个样本中 $j$ 的出现次数。固定 $j$ 的似然比与截断为

$$
L_j=(1-a)^t(1+Na/(1-a))^{X_j},\quad
\mu_1=t[(1-a)/N+a],\quad H=\lceil 2\mu_1\rceil,\quad
\widetilde L_j=L_j\,1_{\{X_j\le H\}} .
$$

在固定备择 $p^j$ 下，$X_j$ 服从均值 $\mu_1=(\eta+o(1))d^2\to\infty$ 的二项分布。Chernoff 给出 $\mathbb E_0\widetilde L_j=1-o(1)$，对 $j$ 一致。由于 $a=o(1)$ 且 $d\sqrt{k}\to\infty$，

$$
\log\sup\widetilde L_j\le H\log(1+Na/(1-a))
\le(2\eta+o(1))d^2\log(e d\sqrt{k})=(2\eta+o(1))\log(eN).
$$

故 $\mathbb E_0\widetilde L_j^2\le N^{2\eta+o(1)}\mathbb E_0 L_j=N^{2\eta+o(1)}$。不同隐藏位置 $j\ne\ell$ 的完整交叉矩为

$$
\mathbb E_0[L_j L_\ell]=\left(\sum_x p^j_xp^\ell_x/p_x\right)^t=(1-a^2)^t\le1,
$$

其中求和限于 $A$。截断只会减小此非负乘积。于是 $\widetilde L=m^{-1}\sum_{j\in U}\widetilde L_j$ 的期望趋近一，二阶矩至多 $1+N^{2\eta+o(1)}/m=1+o(1)$。原混合似然比 $L=m^{-1}\sum_j L_j$ 满足 $\mathbb E_0|L-\widetilde L|=o(1)$，遂有其与原始 $p$ 前缀的 TV 距离 $\frac12\mathbb E_0|L-1|=o(1)$。这一步只比较未标记的混合分布。把隐藏索引暴露给算法会破坏论证。

令事件 $E$ 表示“算法在总预算 $t$ 内停止，且输出属于原共同集合”。对固定的 $A,B$，该事件由两段前缀及独立私有随机性决定；自适应选源不影响数据处理不等式。基准输入有 $\Pr_0(E)=\Pr_0(T\le t)$，混合备择有 $\Pr_{\mathrm{alt}}(E)\le1/2$。前缀 TV 至多 $\eta+o(1)$，故

$$
\Pr_0(T>t)\ge1/2-\eta-o(1),\qquad
\mathbb E_0 T=\Omega(Nd/\sqrt{k}).
$$

这个结论发生在无植入的**同一个固定基准实例**。备择只用于逼迫普适正确性，算法无需事先识别 $A,B$。为得 $k$ 一致的绝对常数，若声称下界之比可趋零，沿该子序列生日界即迫使 $d\to\infty$，而截断证明给出严格正常数，矛盾。有限的剩余 $N$ 可并入常数。

## 既有对照与含义

独立配对每次消耗两次查询，成功概率 $Z$。标记 mixture-CFTP 从 $r=(p+q)/2$ 运行单源平方采样。给定整个无标记标签流及与生成器独立的 CFTP 辅助随机量，所选标签的前两次出现具有条件独立的来源标记，单次来自 $p$ 的条件概率为 $p_i/(p_i+q_i)$。形成混合流的选源硬币保留在该条件分布中。异源接受的联合标签质量为 $p_iq_i/(2\|r\|_2^2)$。其接受概率为 $Z/(2\|r\|_2^2)$，每个平方样本的成本为 $\Theta(1/\|r\|_2)$，故总成本为 $\Theta(\|r\|_2/Z)$。一轮内部成本与接受与否可相关，独立重启仍有每输出均值等于单轮成本均值除以成功概率。平坦实例上 $\|r\|_2^2=(N+k)/(2N^2)$，标记法成本为 $\Theta(N\sqrt{N+k}/k)$。对 $k=1$，两者相差 $\Theta(\sqrt{N\log\log N/\log N})$。[Exact Probability Powering, Thms. 1–2 and Alg. 1](https://openreview.net/forum?id=KegWkHURAG)

平坦族中的精确分离可见于有限规模。但 $k=1$ 渐近对数下界来自隐藏的难以检测尖峰，模拟单一均匀标签的直方图或对有限 $N$ 拟合斜率均不能验证该下界。另有更早的精确配对目标公式、首个跨色重合偏差与近极端 TV 例子。[Arratia & DeSalvo, Section 9.1](https://arxiv.org/abs/1211.6486) [Bhattacharya, multicolor collision times](https://arxiv.org/abs/1311.4243)
