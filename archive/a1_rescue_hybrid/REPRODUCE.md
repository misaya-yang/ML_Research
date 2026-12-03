# 复算与检查点

本机工作树为 `ICML_2027-a1-rescue-20261202`，分支 `a1-rescue-20261202`。基线 `a2af697727783fd80a6131a3badff925d8053cd2`，协议 `d325032`，非均匀输入与主要比较 `a8e34de`。后续的常数、整批下界及私有尺度识别下界是沿同一问题产生的追加推导。所有证书均可只用 CPU 复算。报价单位是模型样本或分数调用，内部随机数和运算的 CPU 时间未计费。

## 有理数核验

以下命令在本机工作树根目录执行。以下合成检查使用 Python 标准库，实际解释器版本为 3.14.2，所有输出写入新临时目录。新程序以独占方式创建回执。

```bash
cd /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-a1-rescue-20261202
proof_tmp="$(mktemp -d)"
proof_code=experiments/a1_rescue
proof_saved=results/local_runs/a1-rescue-20261202
python3 -B "$proof_code/check_hybrid.py" "$proof_tmp/hybrid.json"
python3 -B "$proof_code/frontier.py" "$proof_tmp/frontier_finite.json"
python3 -B "$proof_code/scheduling.py" "$proof_tmp/scheduling_final.json"
python3 -B "$proof_code/clock_sampler.py" "$proof_tmp/clock_checks.json"
python3 -B "$proof_code/sharp_check.py" "$proof_tmp/sharp_checks.json"
python3 -B "$proof_code/answer_scores.py" "$proof_tmp/answer_scores.json"
python3 -B "$proof_saved/theory/check.py" > "$proof_tmp/checks.json"
for receipt in hybrid.json frontier_finite.json scheduling_final.json clock_checks.json sharp_checks.json answer_scores.json; do
    cmp "$proof_tmp/$receipt" "$proof_saved/$receipt" || exit 1
done
cmp "$proof_tmp/checks.json" "$proof_saved/theory/checks.json"
shasum -a 256 -c "$proof_saved/SHA256SUMS"
```

`check_hybrid.py` 枚举的是完整带名吸收链。固定种子的小执行只用于检查接口、私有标度不变性和收费。`frontier.py` 同时用较小的占用数动态规划给有限预期成本向上取界，`scheduling.py` 用积分多项式和有理根区间再做强基线比较。`clock_sampler.py` 在有理分数下逐位比较时刻。它的 16 组小轨迹不能代替分布证明。[终态律证明](HYBRID.md) · [竞赛与私有尺度证明](SCHEDULING.md) · [普适首项常数与有限似然核验](SHARP_UNIVERSAL.md) · [答案级访问边界](ANSWER_SCORES.md)

## 已归档的贝叶斯和模型数据

```bash
proof_python=/Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python
"$proof_python" -B "$proof_code/evidence.py" --part bayes \
    --replay-bayes "$proof_saved/evidence/bayes.json" --out "$proof_tmp/bayes"
cmp "$proof_tmp/bayes/bayes.json" "$proof_saved/evidence/bayes.json"
"$proof_python" -B "$proof_code/evidence.py" --part math --out "$proof_tmp/math"
cmp "$proof_tmp/math/math500_per_problem.json" "$proof_saved/evidence/math500_per_problem.json"
```

贝叶斯代数使用 SymPy 1.14.0。去掉 `--replay-bayes` 会从系统随机源为各个精确生成器抽新比特。模型池入口读取 `~/a1_pools/data/` 的固定题号与 `~/a1_pools/pools/qwen2.5-7b-instruct-4bit/` 的原始和评分文件。数学逐题数表确定；取证时间会随运行变化。AIME 的 `--part aime --out <新目录>` 只读当时自然写入的两份流，须在同一深度完整收齐且有原评分后才计算。[取证哈希与版本](../../results/local_runs/a1-rescue-20261202/evidence/SHA256SUMS) · [论文及运行证据](EXPERIMENTS.md)

调用约定见 [hybrid.py](hybrid.py)。为两个来源提供相互独立的原样本函数，并提供同一来源的准确未归一化分数、一个独立随机比特源和公共锚。每个新输出的成本按冷缓存计算。`sample` 实现均衡首次碰撞，`sample_priced` 实现价格自适应策略，`sample_streamed` 实现按来源成本调度的首次碰撞。[clock_sampler.py](clock_sampler.py) 提供有理非整数权重也无需重启的接口。
