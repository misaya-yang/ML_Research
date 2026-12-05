# APD 第 0 阶段：先 CPU 筛查，再 GPU 审计（都不训练）

**问题：** 同样每个训练目标只花 B 次教师抽样，精确的答案级 q_α 目标（Wald 门，丢弃的抽样都算成本）能不能比**调过的**便宜目标给学生更好的样本？如果截断后的精确臂赢了，赢的部分来自截断前真正交付的精确样本，还是来自截断后的回退？

**顺序：** 先用现有答卷跑 CPU 筛查（现在就能跑，不用卡）；GPU 阶段生成 1024 条/题的新答卷，格式和打磨线程的 exp5 一样，一份答卷两边都能用。

## 对照臂（同一批 B 次抽样，成对比较）

| 臂 | 做法 |
|---|---|
| A2 | 众数 |
| A3 / A3′ / A3* | 经验幂 count^a；A3 用 a=α；A3′ 在 dev 半边按到 q_α 的 TV 调 a；A3* 在 dev 半边按正确质量调 a（就是"调过温度"的那条） |
| F / F′ / F* | 仓库里的 factorial 目标（`NextCard/word_frontier.py`）：次数 v≥2 时权重 v(v−1)(v−0.5)^0.75，没有答案到 2 次就退回原始次数。这是 α=2.75 的情形；其他 α 按 (v)_k·(v−(k−1)/2)^β 推广，这个推广是我加的。同样调出 F′、F* |
| A4 | 精确 Wald 门，每个输出最多 B 次抽样；超了就回退到同一批 B 次抽样上的经验幂（α） |

门槛对照的是 **dev 上正确质量最高的那条便宜臂**，不再只对 A3′。

## 判定（数据出来前写死）

在 test 半边的难题桶（众数份额 < 0.3），存在某个 B 同时满足：

1. A4 − 最强便宜臂 ≥ 5pp，按题重抽的配对 bootstrap 95% 下界 > 0，且不截断的 A4 平均成本 ≤ B；
2. 这份优势里，**截断前交付的精确样本贡献的部分**，bootstrap 下界 > 0。

- 两条都过：**GO**，精确臂可以进 LoRA。
- 只过 1：**KILL-fallback-only**，优势来自截断后的回退，不能算精确采样的功劳，不训 LoRA。
- 1 不过：**NO-GO**。

报告表里 "before cap" 和 "after cap" 两列就是这两部分，加起来等于 A4 − best。拆分逻辑在 `timeout_split.py`，只用标准库，理论重放可以直接 import：

```python
sys.path.insert(0, ".../Claude_worksapce/APD_audit")
from timeout_split import run_with_timeout, attribute, pooled_attribution
```

## 1. CPU 筛查（M4 上现在就能跑）

`decisions/audit.py` 读的是 M4 上这两份 7B 答卷，每题 64 条。先确认文件在：

```sh
ls ~/a1_pools/pools/qwen2.5-7b-instruct-4bit/
```

取代码（放进 archive/worktrees，不动开发目录）：

```sh
cd ~/paper_project/ICML_2027
git fetch origin claude/apd-audit-20261203
git worktree add ~/paper_project/archive/worktrees/apd-audit FETCH_HEAD
```

一条命令：

```sh
~/miniconda3/envs/aidemo/bin/python ~/paper_project/archive/worktrees/apd-audit/Claude_worksapce/APD_audit/apd_audit.py screen \
  --pool_jsonl ~/a1_pools/pools/qwen2.5-7b-instruct-4bit/aime60_n64.scored.jsonl \
               ~/a1_pools/pools/qwen2.5-7b-instruct-4bit/math500.scored.jsonl \
  --out ~/paper_project/ICML_2027/results/local_runs/apd-screen-7b-20261203
```

- 只吃 CPU，默认 4 个进程，560 题估计几分钟。要用更多核加 `--workers 8`。
- `--out` 必须是新目录，已有内容会拒绝写，不会覆盖旧结果。
- 也能读 exp5 答卷目录：`--pools <exp5 的 OUT>/pools`；只选某一份加 `--tag 7b_math500`。
- 支持的行格式：每行一个生成，有 `pid`，答案在 `label` / `answer` / `extracted_answer` 之一；有逐行 `correct` 就用它，没有就用行里的 `gold` 判对（装了 math-verify 会再做等价判断）。
- 1.5B 的 MATH500 答卷可以另跑一次，换路径和 `--out` 就行。

结果在 `--out` 里：`audit_report.md`（表和判定）、`audit_summary_small.json`（给我看这个就够）、`audit_summary.json`（含逐题数字）。

**64 条/题的局限：** 难题的长尾大半看不到，Wald 成本会被低估、精确目标会显得更好拿。所以筛查出 KILL 或 NO-GO 基本就能下结论；筛查出 GO 还要用 1024 条/题的 GPU 答卷确认。

## 2. GPU 阶段（Colab，和打磨线程并行）

两边写到 Drive 上**同一个根目录**下的不同子目录，互不覆盖：

- APD：`<ROOT>/pools/apd_math7b_mathtrain/`（Qwen2.5-Math-7B，MATH 训练集 L3–5 共 300 题，每题 1024 条，保留全文，以后做 SFT 直接用）
- 打磨线程：`<ROOT>/pools/7b_math500/` 等（exp5 自己的生成脚本）

格式和 exp5 完全一样：每题一个 `<sha256(pid)前20位>.jsonl.gz`，每行 `{pid, idx, seed, finish_reason, n_tokens, label, boxed_tail, text}`，第 0 行带 `gold`；种子用 exp5 的 `seed_for(model, pid, idx)`；标签函数是 exp5 的 `answer_label.py`（这里有一份原样拷贝 `exp5_answer_label.py`，来源 commit bc5fcfb；checkout 里有原文件时优先用原文件）。所以 `exp5_llm_replay.py --pools <ROOT>/pools` 不用改就能读 APD 的答卷，APD 的 `screen --pools <ROOT>/pools --tag 7b_math500` 也能读打磨线程的答卷。

**步骤（APD 这一张卡）：**

```python
from google.colab import drive
drive.mount('/content/drive')
ROOT = "/content/drive/MyDrive/<你自己填一个文件夹>"   # ← 两边填同一个
import os; os.makedirs(ROOT, exist_ok=True); os.environ["ROOT"] = ROOT
```

```python
!git clone --depth 1 --branch claude/apd-audit-20261203 https://github.com/misaya-yang/ml_research.git /content/ml_research
!pip install -q -U vllm math-verify datasets
!python /content/ml_research/Claude_worksapce/APD_audit/apd_audit.py all --out "$ROOT"
```

- 断了就开新会话，重复上面三步，同一个 ROOT 再跑一次，做完的题自动跳过。默认 10 小时自动停。
- 每组题跑完会打印 tok/s 和 ETA。
- 分析结果写在 `<ROOT>/audit_apd_math7b_mathtrain/`，文件同上。

**另一张卡** 跑打磨线程的 exp5 生成，命令以那个分支的 README 为准；要和 APD 共用，就用同一个 ROOT，池子大小设成 1024 并保留全文（exp5 的参数是 `--pool 1024 --keep_text`）。

## 本地测试（不需要 GPU）

```sh
python3 -B -m unittest Claude_worksapce/APD_audit/test_apd_audit.py
```

mock 测试只验证代码：factorial 和仓库公式一致、拆分的两部分加起来等于总优势、只在回退里赢会被判 KILL、Wald 的蒙特卡洛和解析 q_α 一致、两种答卷格式都能读。不代表真实结果。

## 已知局限

- 池子重放：真实长尾比池子里看到的长，分散题上精确成本是低估。
- exp5 标签只做字符串规范化，等价写法可能被拆成不同答案（判对时会用 math-verify 补一下，但不合并计数，和打磨线程的重放保持一致）。
- 截断或没有 `\boxed{}` 的回答共用一个错误标签 `<none>`，不丢弃。
