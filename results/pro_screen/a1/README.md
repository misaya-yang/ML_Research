# 双源精确采样的平坦交集界与 CPU 验证

两个黑盒只返回 IID 标签，目标要求每次精确输出 $p_iq_i/\sum_j p_jq_j$。设两侧分别在 $N$ 个标签上均匀、其中 $k$ 个标签共有。对所有合法输入均须精确的算法，在该固定实例的最优预期成本是 $\Theta(Nd/\sqrt{k})$，其中 $d^2\log(e d\sqrt{k})=\log(eN)$。当交集仅一个标签，这比首次发现它多 $\Theta(\sqrt{\log N/\log\log N})$ 倍。隐藏在一个私有标签中的尖峰迫使任何普适算法继续采样。达到此界的批次算法按 $1,2,4,\ldots$ 增长，无须预先知道 $N$ 或 $k$。[完整证明](../../../experiments/pro_screen/a1/flat_intersection_proof.md)

## 逐次查询实验

13 个输入、3 种算法，每个格子 320 次独立输出。全部 12,480 次均完成。实际消耗 $p$ 侧 106,364,185 次、$q$ 侧 106,371,936 次，共 212,736,121 次 IID 标签查询。配对法也逐次产生两侧标签，包括所有被拒绝的对。括号里的 $k$ 为实际交集大小。表内均为每输出平均总调用数，最后一列给出标记法成本除以删边法成本。

| 输入 | 独立配对 | 标记 CFTP | 删边批次 | 比值 |
|---|---:|---:|---:|---:|
| 同分布均匀，$N=16$ | 31.2 | 36.8 | 28.3 | 1.30 |
| 同分布均匀，$N=64$ | 135.1 | 62.8 | 63.4 | 0.99 |
| 同分布均匀，$N=256$ | 491.6 | 119.1 | 139.8 | 0.85 |
| $N=32,k=1$ | 1,928.6 | 1,017.6 | 370.4 | 2.75 |
| $N=32,k=6$ | 361.8 | 186.9 | 130.4 | 1.43 |
| $N=128,k=1$ | 35,594.3 | 7,161.4 | 1,865.2 | 3.84 |
| $N=128,k=11$ | 3,056.8 | 679.5 | 401.2 | 1.69 |
| $N=512,k=1$ | 512,452.7 | 61,364.6 | 7,543.3 | 8.13 |
| $N=512,k=23$ | 21,575.4 | 2,613.6 | 1,170.0 | 2.23 |
| 私有尖峰，$\varepsilon=1/4$ | 31.2 | 79.7 | 48.7 | 1.64 |
| 私有尖峰，$\varepsilon=1/8$ | 118.6 | 309.2 | 204.2 | 1.51 |
| 私有尖峰，$\varepsilon=1/16$ | 479.7 | 1,238.8 | 970.4 | 1.28 |
| 异质范数，三个共同标签 | 226.8 | 324.3 | 187.0 | 1.73 |

$N=512,k=1$ 时，删边法平均 7,543.3 次（Monte Carlo SE 324.3），标记法 61,364.6 次（SE 3,418.8），配对法 512,452.7 次（SE 28,503.6）。三者第 99 百分位依次为 32,766、275,569、2,370,058 次。私有尖峰族为 $p(a,c)=q(b,c)=(1-\varepsilon,\varepsilon)$，独立配对在三个实测尺度上均使用最少查询。与之相容，若 $q_i=0$ 则以微量概率 $\delta$ 向 $q$ 植入私有 $i$，两种运行的耦合即给出 $\mathbb E N_q\ge p_i/Z$。两侧互换得到此族的总下界 $2(1-\varepsilon)/\varepsilon^2$，独立配对的精确均值是 $2/\varepsilon^2$。

异质输入的三个共同标签在 $p$ 中的票数为 $(16,8,8)/64$，在 $q$ 中为 $(1,3,4)/128$，其余概率放在各自私有标签上，精确目标为 $(2/9,1/3,4/9)$。320 个输出的计数依次为配对 $(66,117,137)$、标记 $(74,112,134)$、删边 $(70,104,146)$。这些有限样本检查实现误差。算法的精确性来自删去一条匹配边后剩余样本与其标签独立。[证明](../../../experiments/pro_screen/a1/flat_intersection_proof.md)

## 标记法的小支持校验

令 $r=(p+q)/2$，在两标签上记 $S=\sum_i r_i^2$。单源平方 CFTP 的一个块以概率 $S$ 抽两次后成为常映射，否则抽三次且在真实支撑上保持恒等。因此平方采样的精确平均调用数为 $(3-S)/S$。标记法每轮接受概率为 $Z/(2S)$，标记法的确切均值随之为 $2(3-S)/Z$。取 $p_1=3/4,q_1=1/4$，理论成本 $40/3$，24,000 次实测均值 13.348（SE 0.081）。取 $p_1=4/5,q_1=1/2$，理论成本 $491/50$，另 24,000 次实测 9.751（SE 0.057）。这两组独立校验另计 554,370 次查询。[校验记录](two_label.json)

## 文献与贡献归属

- Arratia 与 DeSalvo 的 Section 9.1 已写出精确配对目标，并展示了首个跨源碰撞分布可与目标相差接近 1 的 TV。Bhattacharya 研究到达同一桶的不同颜色首次碰撞时间。Bodini、Gardy 与 Roussel 的组合类 Hadamard 生成器分析近似尺寸区间及固定尺寸下对象的均匀性。上述工作应优先于任何“发现首碰有偏”的表述。[Arratia & DeSalvo](https://arxiv.org/abs/1211.6486) [Bhattacharya](https://arxiv.org/abs/1311.4243) [Bodini et al.](https://doi.org/10.3233/FI-2012-689)
- Bernoulli race 与 Dice Enterprise 给出用样本实现归一化概率变换的早期构造；CFTP 提供从过去耦合取得精确输出的方法。[Dughmi et al.](https://arxiv.org/abs/1703.04143) [Morina et al.](https://arxiv.org/abs/1912.09229) [Propp & Wilson](https://www2.stat.duke.edu/~scs/Projects/Trees/Theory/ProppWilson1998.pdf)
- 已核对《Exact Probability Powering from Samples Alone at the Collision Scale》作者稿的算法 1 和定理 1、2。每个碰撞块保留其胜者及其他出现过的标签，新映射须向过去复合。保留所选标签前两次出现的来源，并在两者不同时接受，即得到本轮采用的标记基线。原始算法和这个直接推论分别归于作者稿及已有 Pro 研究卡。用于核对的公开语料正文去掉本地前置标题后，SHA-256 为 `2c048479f2fb51888810da7fa784671c9eee919c9b8d02eca664517d792b8ed3`。[原稿](https://openreview.net/forum?id=KegWkHURAG) [公开语料](https://huggingface.co/datasets/woog/open-text-detector-papers)
- Ensemble Rejection Sampling 已采用留出候选、重算上界与接受校正。本研究的等值匹配使补回一条边的最大增量可直接由两侧标签计数得到。平坦交集的完整成本相图与隐藏位置的混合似然比下界是本轮得到的具体结果。当前文献比对支持将其作为待独立审查的贡献。[Deligiannidis, Doucet & Rubenthaler](https://arxiv.org/abs/2001.09188)

## 复算

在仓库根目录依次运行下列命令。需要 Python、NumPy 与支持 C++17 的编译器。所用输入完全由脚本本地产生，线程数固定为 1。三种方法分别使用独立的可复现伪随机流。配对法由 C++ 运行，另两种由 Python 运行，因此论文成本口径采用两侧 IID 标签查询数。

```sh
python3 experiments/pro_screen/a1/run_bench.py
python3 experiments/pro_screen/a1/two_label_check.py
```

[逐次输出与双侧调用](trials.csv.gz) · [均值、SE、分位数、最大值](costs.csv) · [实际输入票表、种子和运行环境](design.json) · [三法实验入口](../../../experiments/pro_screen/a1/run_bench.py) · [独立配对与标记实现](../../../experiments/pro_screen/a1/baselines.py) · [删边算法](../../../experiments/pro_screen/product_batch/sampler.py)
