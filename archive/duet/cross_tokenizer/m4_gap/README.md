# 在 M4 上测跨分词器最优接受率和 SLRS / TLI 的差距

这个实验只回答一个问题：在常见的异分词器小模型对上，最优无损验证器（THEORY.md 定理 2 / 命题 6 的截断贪心）的单步接受率，比现有最好的无损方法（Timor 等的 SLRS、TLI）高多少。只做前向推理，不训练。

我在云端环境里没法跑真模型（没有 torch，也连不上 Hugging Face），所以真模型这一步没跑过。核心计算 `gapcore.py` 已经在 200 个玩具实例上和暴力枚举加 LP 对过，误差 2.2e-16（`selftest.py`）。

## 命令

```bash
cd archive/duet/cross_tokenizer/m4_gap
python3 -m venv .venv && source .venv/bin/activate
pip install torch transformers numpy scipy

python3 selftest.py                      # 约 10 秒，最后打印 selftest OK
python3 measure_gap.py --pair A --prompts 2 --per-prompt 3   # 冒烟测试，几分钟
python3 measure_gap.py --pair A          # 正式：SmolLM2-135M 草稿 → Qwen2.5-0.5B 目标
python3 measure_gap.py --pair B          # pythia-160m → Qwen2.5-1.5B
python3 measure_gap.py --pair C          # gpt2 → SmolLM2-1.7B
```

也可以自选模型：`--draft <hf 名称> --target <hf 名称>`。只支持字节级 BPE 分词器（GPT-2、Pythia/GPT-NeoX、Qwen2/2.5、SmolLM 系列、Llama-3 系列）；Llama-2、Gemma 这类 sentencepiece 分词器会直接报错退出。

## 模型和耗时

| 组 | 草稿 | 目标 | 首次下载约 |
|---|---|---|---|
| A | HuggingFaceTB/SmolLM2-135M | Qwen/Qwen2.5-0.5B | 1.3 GB |
| B | EleutherAI/pythia-160m | Qwen/Qwen2.5-1.5B | 3.5 GB |
| C | gpt2 | HuggingFaceTB/SmolLM2-1.7B | 4 GB |

默认 20 个内置提示 × 每个 10 个位置 = 约 200 个上下文，float32，自动用 MPS。耗时我没实测，粗估每组 10–40 分钟，主要花在草稿模型的前缀概率展开上。脚本在第 1 个和第 5 个上下文后会打印每个上下文的秒数和预计剩余时间；太慢可以减 `--per-prompt`，或者把 `--cover` 从 0.99 降到 0.95。

## 它算了什么

每个上下文：
- `alphaK`：最优无损验证器在原草稿方下的接受率（截断到目标 top-p 质量 `cover` 的 token 集 K；它本身是一个能实现的无损验证器，所以是 α* 的下界，α* ≤ alphaK + tail）。
- `slrs_upper`：SLRS 接受率的上界（只用 K 内子节点算 Q̃，再加上尾部质量）。所以 `alphaK − slrs_upper` 是差距的保守下界。
- `tli`：TLI 的接受率。TLI 把草稿方改成只从共享词表采样，所以它的公平对手是同一个受限草稿方下的最优值 `alphaK_shared`。
- `tail`：K 之外的目标质量；`cut`：剪枝丢掉的草稿概率（这两个都应该很小，否则说明界不紧）。
- `bytes_greedy` / `bytes_slrsK`：每步期望接受的字节数。

## 怎么读结果

最后会打印 `VERDICT` 一行，判据是：
`相对差距 = (max(alphaK, alphaK_shared) − max(slrs_upper, tli)) / max(slrs_upper, tli)`，对所有上下文取平均后再算。

- **≥ 10%**：跨分词器这条线在这组模型上是活的，值得写。
- **< 5%**：满足放弃条件，这组模型上只剩工程意义。
- 5%–10%：灰区。

至少两组模型落在同一档才算数。输出的 JSON（`gap_<草稿>__<目标>.json`）里有每个上下文的明细和三个差距的 95% bootstrap 区间：`gap_vs_SLRS_same_drafter`、`gap_vs_TLI_same_drafter`、`gap_best_vs_best`。跑完把 JSON 发给我就行。

## 已知的近似

- 上下文在目标 token 边界处切开，草稿方对同一段文本用自己的分词重新编码；边界处的分词偏差两种方法都会碰到，不影响比较。
- 这里只比单步接受率。单步接受率不等于吞吐（THEORY.md 例 E3），多 token 块验证的差距要另测。

## 顺便测真实分词器的 b（12-02 增补）

`conj_c/NOTE.md` 证明了逐层最大化离最优有多远由词表量 b 控制（长 token 的真前缀最多被切成几个 token）。这个量只看分词器，不用下载模型权重，一两分钟：

```bash
python3 branch_length.py      # 默认测 Qwen2.5、SmolLM2、pythia、gpt2 四个分词器
```

会写出 `branch_length.json`，和 gap JSON 一起发回来就行。`greedy` 是理论里用的最长匹配，`bpe` 是分词器自己的 BPE；`frac_tokens_with_b_ge_2` 是有前缀会被切成两个以上 token 的词表比例。
