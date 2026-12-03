# A1 理论验证实验包（2026-12-03）

**一句话：** 七个实验，每个对应论文里一条可证伪的预测；CPU 部分只要 numpy，GPU 部分只用来重新生成 ICLR'27 的 Qwen 答案池。全部可以随时杀掉、用同一条命令续跑。

采样器全部直接导入仓库里的参考实现，没有改写：
`Claude_worksapce/A_STAR_Long/calm_quality/{fractional_power,collision_power,calibrated_power}.py`、
`experiments/pro_screen/theory_review_20261130/exact_monomial_sampler.py`。
唯一的新实现是 `common.batch_sample`：与仓库倍增批次采样器相同，只是用哈希计数代替线性扫描（`test_smoke.py` 里与参考实现做了对照）。成本一律是 oracle 调用数（含所有被拒的尝试）。

## 快速开始

```bash
cd Claude_worksapce/a1_theory_exps
python -m pip install numpy matplotlib      # matplotlib 只用来画图，可不装
python test_smoke.py                        # 约 30 秒：闭式公式、蒙特卡洛、精确性、对照组
python run_all_cpu.py --quick --out out/quick   # 约 3 分钟：所有 CPU 实验的小网格
python run_all_cpu.py --out ~/a1_runs/full --max_hours 10   # 完整网格；停了就再跑同一条
```

每个实验写到 `OUT/<实验名>/`：`cells.jsonl`（每格一行，带 git 版本号，断点续跑靠它）、`SUMMARY.md`（表格和预先写好的判定）、`*.png`。只想重新出表：加 `--summarize_only`。

完整网格的耗时**没有实测过**。快速版在本机（云端 CPU）的实测：exp1 约 70 秒、exp2 约 40 秒、exp3 约 10 秒、exp4 约 5 秒、exp6 约 4 秒。完整版的网格大约大 1–2 个数量级，建议放在 M4 上过夜跑；每格的预测抽样数超过 `--budget`（默认 3e8）时只记闭式值、不做蒙特卡洛，表里会标 `skipped`。

## 七个实验：各自证实或推翻什么

| 实验 | 检验的理论 | 证实的样子 | 推翻的样子 |
|---|---|---|---|
| **exp1 分数分离** `exp1_fractional_separation.py` | Wald 门 Θ(R)；ICLR'27 两阶段方案（他们 rebuttal 里"每个实数幂都精确"的做法，r.606–627）在两头加长尾族上 Θ(m^{1+β})、均匀上 max(N^{1+β−1/k}, N) | 两头加长尾族上两阶段斜率 − Wald 斜率 ≥ β/2；Wald 的 cost/R 不随 m 增长；直接蒙特卡洛与成本恒等式的 z 值大多在 ±2 内 | 斜率差 < β/2（在已到渐近区的规模上），或 Wald 斜率明显 > 1，或恒等式与蒙特卡洛系统性不符 |
| **exp2 固定阶指数 η** `exp2_eta_exponent.py` | r<⌊α⌋ 时最坏成本 Θ(R^{1+η})，η=β(α−1−r)/[r(α−2)]；r≥⌊α⌋ 时 Θ(R) | r<k 的拟合 η 与公式差 ≤0.05（看大 R 的局部斜率列）；r≥k 的 η≈0 | r≥k 出现明显正斜率，或 r<k 在大 R 处斜率≈0 |
| **exp3 k 依赖** `exp3_k_dependence.py` | 整数全 k 定理：倍增批次成本 / F_k 落在 [log2/12, 720] 且不随 k 增长；ICLR'27 的 CFTP 在公平硬币上按 2^{k−1} 增长 | 批次的 cost/F_k 在 k 较大的一半网格上对数斜率 < 0.3；CFTP 的 cost/F_k 明显上升 | 批次 cost/F_k 随 k 增长或跑出区间 |
| **exp4 精确性** `exp4_exactness.py` | 所有精确方法（含分数 α）输出分布恰为 q_α、相邻输出独立 | Holm 校正后无精确格被拒，且两个有偏对照组（首次碰撞、经验频率求幂）全部被拒 | 某精确方法在 n=10⁶ 下换种子仍被拒；或对照组通过（说明检验没功效，要加大 `--n`） |
| **exp5 LLM 答案池** `exp5_llm_generate.py`（GPU）+ `exp5_llm_replay.py`（CPU） | A：复现 ICLR'27 Table 3（k=2–5，CFTP 与早停拒绝）；B：同一批池上分数 α（Wald vs 两阶段）和 k 到 8（批次 vs CFTP），按弥散/集中分组 | A 与原文数字相差在 10–20% 内；B 的弥散组里 Wald/两阶段中位比 < 1 | A 差得远（协议或代码不对）；B 的弥散组 Wald 也不占优（理论成立，但对真实答案分布用处小，要如实写） |
| **exp7 常数差** `exp7_constant_gap.py` | Wald 门上界与 (1−β)R 下界之间的常数（打磨计划 P1.2，目标把约 50× 写成数字） | 按 R 分档报最坏比值；大 R 档的比值随 R 增大趋于稳定（这就是要写进论文的常数） | 大 R 档比值随 R 持续增长（说明 Θ(R) 的常数里还藏着对 R 的依赖，或代码错） |
| **exp6 整数性相图** `exp6_phase_diagram.py` | 均匀 N 上整数 α 的成本指数是 1−1/k，任何非整数都是 1；两阶段在 β>1/k 时超线性 | 拟合指数在整数点掉到 1−1/k，非整数处 Wald≈1 | 非整数处出现明显 <1 的指数（与下界矛盾，说明代码有错） |

注意两点：
- exp2 的收敛很慢（见打磨计划第 2 节），全局拟合会低估 η，判定看 `fit_last3` 列。
- exp4 在快速版（n=3000）里偶尔会有一格被拒：卡方近似在小样本下不准。我们把那一格换 200 个种子复查，p<10⁻³ 的比例为 0。完整版用 `--n 100000` 或 `--n 1000000`（对方用的是 10⁶）。

## GPU：在 Colab 上重新生成 Qwen 答案池

协议照抄 ICLR'27 App F.1（系统提示、用户提示、温度 1、MATH500 最多 2048 token、AIME 4096、每次生成单独种子）。池大小：7B MATH500 每题 87、7B AIME 每题 64、1.5B MATH500 每题 328。输出写到云盘，每题一个文件、原子写入，断线最多丢正在算的一组（默认 16 题）。

```python
# 单元 1：挂云盘、取代码
from google.colab import drive; drive.mount('/content/drive')
!git clone -b claude/polish-plan-20261203 https://github.com/misaya-yang/ML_Research.git /content/repo   # 私有仓库需带 token
%cd /content/repo/Claude_worksapce/a1_theory_exps
!pip -q install vllm==0.12.0 transformers==4.57.3 datasets   # 与 experiments/a1_colab/requirements.txt 的版本一致
OUT = "/content/drive/MyDrive/a1_theory_exps"
```

```python
# 单元 2：先确认数据集字段对得上（数据集 ID 是常见的 HF 副本，我没法在这里联网核对）
!python exp5_llm_generate.py --preset 7b_math500 --out {OUT} --list
!python exp5_llm_generate.py --preset 7b_aime    --out {OUT} --list
# 冒烟：4 道题
!python exp5_llm_generate.py --preset 7b_math500 --out {OUT} --limit 4
```

```python
# 单元 3：正式生成（断了就重跑同一行）
!python exp5_llm_generate.py --preset 7b_math500   --out {OUT}
!python exp5_llm_generate.py --preset 7b_aime      --out {OUT}
!python exp5_llm_generate.py --preset 1.5b_math500 --out {OUT}
```

```python
# 单元 4：回放（CPU，可以在 Colab 上跑，也可以把云盘目录拉到本机跑）
!python exp5_llm_replay.py --pools {OUT}/pools --out {OUT} --export_laws {OUT}/diffuse_laws.jsonl
!python exp3_k_dependence.py --out {OUT} --pools {OUT}/diffuse_laws.jsonl     # 把最弥散的 20 个真实答案分布加进 k 依赖实验
```

生成量：7B 约 4.7 万次、1.5B 约 16.4 万次生成，与原文一致。单题 AIME 的 AIME 2025 数据集 ID（`opencompass/AIME2025`，两个子集 I/II）和 AIME 2024（`Maxwell-Jia/AIME_2024`）都是**未核实**的常见副本；`--list` 会打印列名，对不上就改 `exp5_llm_generate.py` 顶部的 `DATASETS`。

已有答案池也能直接用：`--pool_jsonl FILE`，每行含 `pid` 和 `label`（或 `answer`）字段。比如仓库笔记里提到的 7B 每题 64 次的 AIME60/MATH500 池，若还在 M4 本地，可以先拿它跑一遍回放。

## 极限档（先把事情做到极致）

所有 CPU 实验加 `--extreme` 就是最大网格；GPU 部分用清单把 1024 次/题的生成分给几台 Colab 并行跑。

### 规模

| 部分 | 极限档做什么 | 对比对方 |
|---|---|---|
| exp1 | α ∈ {17/8, 9/4, 5/2, 11/4, 7/2, 15/4, 9/2}；两头加长尾族 m 到 2¹⁴；均匀与 Zipf 到 2²⁰；每格 1000 次 | 对方没有分数实验 |
| exp2 | 7 个 α、r=1..k+1、R 到 10⁷、16 个 R 档 | 无 |
| exp3 | k = 2..32 每个整数；对方 App E 的全部族（均匀 3..2²⁰、Zipf s∈{0.5,1,1.5,2}×{64,10⁴}、几何） | 对方 k≤8 |
| exp4 | 5 个分布 × 12 个 α（到 6，含分数）× 每格 **10⁶** 输出，多进程 | 对方 16 格 × 10⁶ |
| exp6 | 均匀 N 从 2⁸ 到 2²³ 再加 **10⁷**，α 步长 1/40 | 对方均匀到 2²⁰，只有整数 |
| exp7 | 2 万个随机分布 + 硬币、单头长尾、双头长尾族，α=k+j/8（k=2..5），局部搜索，再对最坏候选做蒙特卡洛 | 无 |
| exp5 生成 | 4 个模型 × 6 个数据集 × **1024 次/题** | 对方 2 个模型 × 2 个数据集 × 64–328 次 |
| exp5 回放 | k = 2..12、14、16、20、24、28、32；α = k+j/8（k=2..7，共 42 个）；精确性代价表 | 对方 k=2..5 |

模型：Qwen2.5-7B-Instruct、Qwen2.5-1.5B-Instruct、Qwen2.5-Math-7B-Instruct、IBM Granite-3.3-8B-Instruct（非 Qwen；Apache 2.0，仓库以前用过）。
数据集：MATH500、AIME 2024、AIME 2025 I/II、AMC23、GPQA-Diamond（四选一，标签是字母）。

几点要先知道：
- **GPQA 在 Hugging Face 上是受限数据集**：要你自己在网页上同意它的条款，再在 Colab 里 `huggingface-cli login`。它的条款要求不公开题目，所以 GPQA 的池只存答案标签，不存模型输出文本。不想同意就把 `gpqa_diamond` 从清单里去掉（改 `exp5_llm_generate.py` 里的 `PLANS`）。
- 除 MATH-500 外，数据集 ID 都是常见副本，**未核实**。正式跑前每个都用 `--list` 看一眼题数对不对（期望 500/30/15/15/40/198）。
- Qwen2.5-Math-7B-Instruct 上下文只有 4096，AIME 的生成上限会被压到约 3800 token，和对方协议不完全一样，写论文时要注明。
- 生成按每题 128 个一块。第 idx 次生成的种子只取决于（模型、题、idx），所以 1024 池的前 87 个就是对方规模的 87 池。回放用 `--subsample paper` 切回对方的 87/64/328。

### GPU 小时估算（A100 40GB）

下表来自 `python exp5_llm_generate.py --out OUT --plan extreme`。吞吐和平均输出长度是**假设**（7B 约 3000 token/秒、1.5B 约 9000、Granite 约 2700；MATH500 平均 650 token、AIME 1600、AMC 1000、GPQA 900），误差可能有两倍。跑完第一个任务后再跑一次 `--plan`，它会改用实测吞吐（写在 `pools/<模型>/THROUGHPUT.*.jsonl`）和实测长度重算。

| 模型 | MATH500 | AIME（三个合计） | AMC23 | GPQA-D | 合计 |
|---|---|---|---|---|---|
| Qwen2.5-7B | 30.8 | 9.0 | 3.8 | 16.9 | 60.5 |
| Qwen2.5-1.5B | 10.2 | 2.9 | 1.3 | 5.6 | 20.0 |
| Qwen2.5-Math-7B | 30.8 | 9.0 | 3.8 | 16.9 | 60.5 |
| Granite-3.3-8B | 34.2 | 10.2 | 4.2 | 18.8 | 67.4 |
| **总计** | | | | | **约 209 A100 小时** |

其中复现对方规模的部分（清单 `paper`：7B 的 MATH500+AIME 各 128 次、1.5B MATH500 384 次）约 9 小时，已经包含在总计里。4 张卡并行大约 52 小时，也就是每张卡 5 个左右 11 小时的会话。

### 运行顺序

1. **现在，M4：** CPU 极限档全部一起跑，互不依赖：
   ```bash
   python run_all_cpu.py --extreme --out ~/a1_runs/extreme --parallel --workers 2
   ```
   6 个实验各 2 个进程，约 12 核；日志在 `~/a1_runs/extreme/<实验>.log`。完整耗时**没有实测**，按天计；随时停，同一条命令续跑。exp7 的第一阶段每个 α 要几分钟，不能中途停，停了只丢正在算的那个 α。
2. **第一张卡（门槛）：** 跑 `paper` 清单（约 9 小时），然后在 CPU 上 `exp5_llm_replay.py --subsample paper` 对照对方 Table 3。**对不上就先停**，查协议或标签抽取，不要花剩下的 200 小时。
3. **对上了：** `extreme` 清单分给几张卡并行（`--worker i --workers N`）。`paper` 清单里已经生成的块会自动跳过。
4. **回放：** 池生成到哪一步都可以先回放（不完整的块不影响已完成的题）。极限网格的回放计算量大，可以按 `--shard i --nshards n` 分给 M4 和几台 Colab CPU，最后 `--summarize_only` 合并。
5. **最后：** 把最弥散的 20 个真实答案分布导出，喂给 exp3 的 k=2..32。

### Colab 单元（极限档）

```python
# 单元 1：同上面单元 1（挂云盘、取代码、装 vllm），然后：
OUT = "/content/drive/MyDrive/a1_theory_exps"
!python exp5_llm_generate.py --out {OUT} --plan paper
!python exp5_llm_generate.py --out {OUT} --plan extreme      # 打印 GPU 小时并写 OUT/manifest_extreme.json
```

```python
# 单元 2：检查数据集（每个一次）
!python exp5_llm_generate.py --out {OUT} --model qwen7b --datasets math500 aime2024 aime2025-I aime2025-II amc23 --list
!huggingface-cli login            # 只在你同意了 GPQA 条款之后
!python exp5_llm_generate.py --out {OUT} --model qwen7b --datasets gpqa_diamond --list
!python exp5_llm_generate.py --out {OUT} --model qwen7b --datasets math500 gpqa_diamond --limit 2   # 冒烟
```

```python
# 单元 3：第一张卡先跑复现部分；之后每张卡用不同的 WORKER（0..N-1），N 张卡同时跑
!python exp5_llm_generate.py --out {OUT} --manifest {OUT}/manifest_paper.json
WORKER, N = 0, 4
!python exp5_llm_generate.py --out {OUT} --manifest {OUT}/manifest_extreme.json --worker {WORKER} --workers {N}
# 会话断了：重开后原样再跑这一行。某张卡跑完了，可以把它的 WORKER 换成还没跑完的那个编号帮忙（已写的文件会跳过）。
```

```python
# 单元 4：回放（CPU）。复现对方 Table 3，然后极限网格（可分片）
!python exp5_llm_replay.py --pools {OUT}/pools --out {OUT} --subsample paper --grid paper
!python exp5_llm_replay.py --pools {OUT}/pools --out {OUT} --grid extreme --shard 0 --nshards 4
!python exp5_llm_replay.py --pools {OUT}/pools --out {OUT} --grid extreme --summarize_only --export_laws {OUT}/diffuse_laws.jsonl
!python exp3_k_dependence.py --out {OUT} --extreme --pools {OUT}/diffuse_laws.jsonl
```

两张卡同时写一个云盘目录是安全的：每个任务写自己的文件（每题每块一个），吞吐日志按主机名分文件，`_claims/` 里记录谁在跑什么（只用来查看，不加锁）。

## 文件

| 文件 | 内容 |
|---|---|
| `common.py` | 向量化 oracle、分布族、闭式量（Z_s、R、μ_r 泊松化积分、F_k、成本恒等式）、采样器调度、断点存储、卡方检验（无 scipy） |
| `answer_label.py` | 最后一个 `\boxed{}` 的抽取与规范化（自带测试：`python answer_label.py`） |
| `test_smoke.py` | 约 30 秒的正确性检查，长任务前先跑 |
| `run_all_cpu.py` | 先跑 smoke，再依次（或 `--parallel` 同时）跑 exp1–4、exp6、exp7 |
| `exp7_constant_gap.py` | 最坏族搜索：Wald 门与下界之间的常数，按 R 分档 |
| `exp1…exp6` | 见上表 |

## 诚信约定

- 数字一律来自 `cells.jsonl`，表格由 `--summarize_only` 从原始记录重算。
- 新的完整运行请写到新的 `--out` 目录，不要覆盖已有结果。
- 快速版的数字只用来确认代码能跑，不能进论文。
