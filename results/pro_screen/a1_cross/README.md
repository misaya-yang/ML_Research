# A1 on two frozen language models

## One-token byte agreement

The frozen distributions cover all 64 articles. All four samplers completed 1,024 outputs apiece on 63 articles (59 test, four validation). Sampling on *Nerva* stopped at the user's request to release resources. This leaves 258,048 recorded outputs. The leave-two-out comparison below uses only completed articles. No measured full-panel cost or official-test mean is reported.

The two sources are GPT-2 and Qwen2.5-Math-1.5B. For a fixed prompt, let $p(x)$ and $q(x)$ be the probabilities that each model's next token emits exactly the byte string $x$. The sampled law gives $x$ probability $p(x)q(x)/\sum_y p(y)q(y)$. It describes agreement on an entire one-token byte string. Tokenizations that reach the same text through different numbers of tokens concern a different sequence-level question.

The 64 WikiText-2 article prompts use all 60 test articles and the first four validation articles in the companion experiment. The first 32 GPT-2 tokens set a common Unicode prefix. In *Temnospondyli* the 32nd token ends mid-character, so the predeclared rule retained 31 tokens for that article. NFC changed zero prompts. Both tokenizations reconstructed the exact input bytes on all 64 articles. Qwen read between 25 and 50 tokens. Both base models received plain text with no added BOS or chat template. [Prompt manifest](documents.csv) · [Frozen protocol](../../../experiments/pro_screen/a1_cross/protocol.json)

GPT-2 supplies 50,257 output rows and Qwen supplies 151,936. Their union has 159,937 labels and their intersection has 42,256 ordinary byte strings. Inverting the two tokenizers' byte alphabets preserves invalid UTF-8 fragments as distinct events. The union also retains GPT-2's one special ID, Qwen's 14 special IDs and its 271 unallocated output rows as source-specific events. Its eight added tokens marked nonspecial by the tokenizer supply their literal UTF-8 strings. All 256 single-byte events match across the models. [Vocabulary and native ID mapping](vocabulary.tsv.gz)

Of the shared states, 300 are byte fragments that do not decode to a complete UTF-8 string on their own. Reading the aligned arrays back through their native-ID maps reproduced both original probability matrices bit for bit. The largest discrepancy between a row sum before and after alignment was $5.55\times10^{-16}$. [Frozen input receipt](frozen_inputs.json)

The two smallest collision probabilities illustrate how token boundaries affect this task. On the *Nerva* prefix ending in “from 96 to”, GPT-2 assigned 18.91% to a space followed by “98” in one token. Qwen assigned 99.04% to a standalone space. On *Tatwine*, ending in “from 731 to”, GPT-2 assigned 60.97% to a space followed by “7”, while Qwen assigned 98.58% to a standalone space. The models can continue the same year at different token boundaries. Their one-token overlaps were $1.0095\times10^{-5}$ and $4.3592\times10^{-5}$, respectively. Together they account for 94.20% of the analytic paired-rejection query cost across the 64 prompts. Enlarging a Qwen batch mostly repeats the same space. A match to that label still requires a GPT-2 space, whose probabilities on these two prompts were $6.47\times10^{-6}$ and $2.38\times10^{-5}$.

As a sensitivity check, removing those two articles leaves 62. The adaptive method averaged 290.79 source labels per output, paired rejection averaged 239.74, and marked CFTP averaged 421.56. The adaptive-to-paired mean ratio was 1.213 (95% document-bootstrap interval 0.642–1.452), with fewer labels on 28 of 62 articles. Against marked CFTP the ratio was 0.690 (0.615–0.830), with fewer labels on 61 of 62. The full native-token laws also support a no-inference intervention on the output resolution. [First-byte control](../byte_resolution/README.md)

## Reproduction

For a low-memory analysis of all 64 frozen inputs, `nice -n 19 python3 experiments/pro_screen/product_batch/query_floor.py` streams one document at a time. It computes the analytic limits on possible query savings without loading a model or running the samplers. [Cost ceilings and measured resource use](../product_batch/query_floor_summary.json)

The commands below describe the original full-sampling protocol, whose largest document was stopped.

Run from the repository root with the recorded Python environment, cached checkpoint snapshots and WikiText parquet files. The companion preparation creates the reference article manifest if it is absent. Forwards use two CPU threads, float32 GPT-2 parameters and the complete BF16 Qwen checkpoint. Each source's logits go through the same temperature-one, binary64 softmax with an accurately summed full denominator. The sampler consumes independent labels drawn from the resulting immutable arrays.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python experiments/pro_screen/a1_cross/prepare.py
python experiments/pro_screen/a1_real/evaluate.py \
  --laws results/local_runs/pro-a1-cross/distributions.npz \
  --documents results/pro_screen/a1_cross/documents.csv \
  --draw-dir results/local_runs/pro-a1-cross/draws \
  --out results/pro_screen/a1_cross --reps 1024 --skip-observed
python experiments/pro_screen/a1_cross/sensitivity.py
```

The preparation receipt records model, tokenizer, data, label map and array digests. The checkpoint revisions correspond to [GPT-2](https://huggingface.co/openai-community/gpt2/tree/607a30d783dfa663caf39e06633721c8d4cfcd7e) and [Qwen2.5-Math-1.5B](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B/tree/4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2). [Frozen input receipt](frozen_inputs.json)
