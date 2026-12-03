# APD 第 0 阶段：目标审计（不训练，一个 Colab 会话）

**要回答的问题：** 在每个训练目标花同样多次抽样（B=16/64/256）时，精确的答案级 q_α 目标（Wald 门，所有被丢弃的抽样都算成本）比便宜的经验幂目标多带多少"正确答案质量"？结果决定 APD 训练计划里精确臂留不留。

- 模型：`Qwen/Qwen2.5-Math-7B`，bf16，温度 1、top_p 1（必须从模型原分布 p 里抽，不能截断）。
- 题目：MATH 训练集 300 题，Level 3/4/5 约 27%/33%/40%，按题面哈希固定抽取。
- 每题生成 512 个回答，作为该题的"总体"；各臂在这个池子里有放回地重放。
- 对比：A1 原始、A2 众数、A3 经验幂（α=2.75）、A3′（α′ 在 dev 半边按到 q_α 的 TV 调）、A4 精确 Wald（截断在 B，超出就回退到同一批前 B 次抽样上的经验幂）。
- 判定（数据出来前已写死）：在 test 半边的难题桶（众数份额 <0.3），存在某个 B 使得 A4 − A3′ ≥ 5pp，配对 bootstrap 95% 下界 >0，且 A4 平均成本 ≤ B，才 **GO**；否则 **NO-GO**，精确臂进附录。

**40GB 够用，不用换模型。** 7B 权重约 15GB，剩下的显存放 KV cache；G4（96GB）只会更快。粗估生成约 9 千万 token，A100 上大约 3–5 小时，第一片跑完会打印实测速度和 ETA。默认 8 小时自动停，已完成的分片照样能分析。

## Colab 步骤

**0. 选卡。** 运行时类型选 A100 或 G4，然后连接。

**1. 挂载你的 Drive，填输出目录（必须自己填）：**

```python
from google.colab import drive
drive.mount('/content/drive')
OUT = "/content/drive/MyDrive/<你自己填一个文件夹>/apd-audit-v1"   # ← 改这里
import os; os.makedirs(OUT, exist_ok=True); os.environ["OUT"] = OUT
```

**2. 拉代码。** 如果仓库是私有的，git 会要密码，用你的 GitHub token 当密码。

```python
!git clone --depth 1 --branch claude/apd-audit-20261203 https://github.com/misaya-yang/ml_research.git /content/ml_research
```

**3. 装依赖（vLLM 会自带合适的 torch，装完不用重启）：**

```python
!pip install -q -U vllm math-verify datasets
```

**4. 一条命令跑完生成和分析：**

```python
!python /content/ml_research/Claude_worksapce/APD_audit/apd_audit.py all --out "$OUT"
```

- 断线或会话被收回：重开一个会话，重复步骤 1–3，再跑同一条命令（**同一个 OUT**），已完成的分片会自动跳过。
- 只想重算分析：把 `all` 换成 `analyze`。
- 第一片的 ETA 如果明显超过 8 小时，加 `--n-questions 200`，换一个新的 OUT 重新开始。

**5. 看结果，发给我。** 结束时会直接打印报告。三个小文件在 `OUT` 里：`audit_report.md`、`audit_summary_small.json`、`generation_receipt.json`。把前两个发给我，或者按你平常的方式同步到 GitHub 分支（不要推 main）。

## 输出位置

| 文件 | 大小 | 去处 |
|---|---|---|
| `shards/shard_*.jsonl.gz` 原始回答全文 | 约几百 MB | 只放 Drive，以后做 SFT 还能复用 |
| `questions.jsonl`、`pools_extracted.json`、`audit_summary.json` | 小到中 | Drive |
| `audit_report.md`、`audit_summary_small.json`、`generation_receipt.json`（含每片 sha256、GPU、vLLM 版本） | 小 | Drive，加 GitHub 分支 |

## 本地检查（不需要 GPU）

```sh
python3 -B -m unittest Claude_worksapce/APD_audit/test_apd_audit.py
```

mock 测试只验证分析代码能跑通，以及 Wald 的蒙特卡洛结果和解析 q_α 一致，不代表真实结果。

## 已知局限

- 这是池子重放：难题的真实长尾比 512 个样本看到的更长，所以对分散题的精确成本是低估。
- 答案先做字符串规范化，再用 math-verify 并入最常见的 30 个答案簇；没并上的等价写法会被拆成不同答案。
- 截断或没有 `\boxed{}` 的回答各算一个错误标签，不丢弃。
