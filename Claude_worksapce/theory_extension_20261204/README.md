# A1 理论攻关结果（2026-12-04）

对照 Pro 完整理论稿 b181f44d48500bc27beaf333c4aba8ec99323f64。三路独立推导后交叉核对。未改写仓库或实验数据。

## 第一主张：精确升幂的成本取决于是否丢弃提议轨迹

- **SHARP_FRESH_GATE_GAP.md**：固定分数部分 β∈(0,1)，N=k^k 的均匀族。不限架构 Θ(N)，先独立交付整数候选、丢掉轨迹、再用全标签验收的整类方法，精确最优 Θ_β(N k^(β/(1+β)))。β=1/2 时多 k^(1/3)；下界用截断的隐藏重原子混合，匹配的上界是先筛候选、再做留一校准的精确门。
- **FRESH_SPLIT_BARRIER.md**：固定上方整数 h、d=h−α 趋近 0 时，整类 fresh split 门要付 Ω(N)，不限架构只需 Θ_h(N^(1−1/h)+dN)。这与固定 β 的新分离互补。
- **check_prefilter_coin.py**：用精确有理数枚举校验前置筛查硬币，9 组通过。另有扩展校验 140 组、140,076 个已通过预筛的概率全部精确匹配。枚举为实现自检；定理依据上述手证。

## 第二主张：任意预算下，不能把「交付」和「条件精确」混成一个口径

- **UNIFORM_DEADLINE_THEOREM.md**：对任何最终精确算法给出每个目标标签的交付率上界。过碰撞尺度、低于线性预算时，均匀族的最优交付率是 Θ((n/N)^d)，一条不知 N 或 n 的算法达到同阶。固定 M 个独立输出且允许原始样本共享，指数变为 Md。更短的前碰撞区没有闭合。
- **CONDITIONAL_INFORMATION.md**：逐输出条件 KL、有限均值下的条件协方差恒等式，以及双倾斜的延迟下界。对两侧 Jensen 的改进不需要对随机停时似然级数逐项求导；附精确有理数核对。

## 全部高阶矩与尾部相变

[MOMENTS_AND_EXPONENTIAL_TAIL.md](MOMENTS_AND_EXPONENTIAL_TAIL.md)：s≥1 的所有抽数矩逐实例最优阶，同一 Wald 程序达到；无限正支撑的非整数精确算法无指数矩，有限支撑和整数幂则存在指数矩。

## P5 范围与 P4 常数

- **P5_BOUNDED_NORMALIZED_MOMENT.md**：归一化 t 阶矩有界的全部可数分布（1<t<2），所有非整数 α>2 同时有 F_α+dR 的匹配界。独立二阶碰撞门够用且在该架构中是最小固定阶。包括全体 Zipf 指数 >1，不需要已知曲线或有界质量比。对任意谱的简洁公式及一个全域匹配采样器仍开放。
- **WALD_20P57_CERTIFICATE.md**：实际 Wald+CFTP 在 α=11/4 的全分布保证从 21.8 改到严格小于 20（也保留 20.57、20.4 两份中间证书）。10 倍未判定。
- **UNIFORM_CONSTANT.md**：均匀族的 OPT ∈[0.25N,0.2985N+O(N^(2/3))]。两钟分配的最佳切点可证明，对系数用了精确有理数证书。相比之下，大 N 上实际 Wald/OPT 在渐近约 6.70–8 的范围，不能把这个均匀族结论当成全分布界。

## Lean 已编译的范围

[lean/](lean/README.md) 内是 Lean 4.8.0 实编源码、运行脚本、依赖与 SHA 回执：有限有理停时计数、有限预算多项式的非整数有理幂次数障碍、联合输出重数不等式。三个模块 exit 0，无 sorryAx；不是全篇定理的机器验证，数学范围之外的归约在内部 README 中逐项列出。

## 快速复跑

```sh
python3 check_prefilter_coin.py
python3 check_conditional_information.py
python3 check_uniform_constant.py
python3 check_wald_20p57.py
python3 check_wald_20p4.py upstream/fixed_ratio_check.py 20.4
python3 check_wald_20.py upstream/fixed_ratio_check.py 20
```

本轮是证明与审计，不是 GPU 性能或 LLM 正确率声明。新颖性表述只相对已核对的项目稿，不宣称完成全球查新。
