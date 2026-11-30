# C1 synthetic memory screen

The attention-only checkpoint reproduced a split-position effect on answer margins. The 64-document accuracy contrast remained uncertain. The trained hybrid checkpoint still requires its complete local weight shard to establish whether changing log retention recovers retrieval.

## Frozen attention-only control

Each synthetic directory maps two-word keys to one of eight colors. A random memo is printed identically on both sides of the target entry. One copy receives alternate two-piece tokenizations at a fixed subset of words. Moving the splits preserves all bytes, the complete multiset of token IDs, and the absolute readout position. It shifts the distance from the stored value to the query. Blanking just the target value measures how much the readout depends on that evidence.

The development grid used 16 documents per difficulty. Choice used only native and blanked accuracy. The selected task had 64 entries and 64 memo words in each copy. The held-out seed, sample size, code hashes and selection rule were fixed before examining those comparisons. All 64 held-out pairs had 584 tokens with 32 additional tokens after the value in the post-split arm.

| Condition | Eight-color accuracy | Unrestricted next token equals gold | Mean gold minus strongest incorrect logit |
| --- | ---: | ---: | ---: |
| Native encoding | 44/64 (68.75%) | 41/64 (64.06%) | 0.742 |
| Blank target value | 9/64 (14.06%) | 0/64 | −1.638 |
| Split before target | 43/64 (67.19%) | 38/64 (59.38%) | 0.592 |
| Split after target | 40/64 (62.50%) | 35/64 (54.69%) | 0.346 |

The paired accuracy difference was **+4.69 percentage points** with a 95% document-bootstrap interval of **−3.13 to +12.50**. Five pairs were correct only with the earlier split and two only with the later split. The mean paired margin difference was **+0.246 logits**, interval **+0.066 to +0.424**. Native accuracy exceeded the blank-value condition by **54.69 percentage points**, interval **42.19 to 67.19**. These observations identify a competing explanation that does not require a gated recurrence. Cross-checkpoint comparison alone cannot estimate a gate contribution.

The checkpoint was `mlx-community/Qwen3-1.7B-4bit`, revision `3b1b1768f8f8cf8351c712464f906e86c2b8269e`, group size 64. The local run used an Apple M4 Max with 36 GiB unified memory, MLX 0.32.5 and MLX-LM 0.32.2. Development took 19.17 seconds. Held-out inference took 47.72 seconds including model load, with peak MLX allocation of 1,771,761,032 bytes. Receipts are in [the development selection](attention_control_dev.json), [the frozen protocol](attention_control_lock.json), [the paired results](attention_control_test.json), and [the per-document logits](attention_control_test.jsonl).

## Target hybrid checkpoint

The pinned target is `Qwen/Qwen3.5-0.8B` revision `2fc06364715b967f1860aea9cf38778875588b17`. Its canonical weight shard is `model.safetensors-00001-of-00001.safetensors`, 1,746,942,600 bytes, SHA-256 `04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696`. The local tokenizer and config are complete. At this screen the shard had 101 of 417 saved ranges and download processes had stopped. No trained hybrid behavioral or natural-task score is measured here. [Official checkpoint](https://huggingface.co/Qwen/Qwen3.5-0.8B/tree/2fc06364715b967f1860aea9cf38778875588b17)

The official tokenizer produced 128 independent matched pairs, 16 for each correct answer. Each pair has 309 tokens, with the same 24 extra updates moved across the stored value. Each arm independently round-tripped to the exact original UTF-8 bytes. The fixtures use a fixed 24-entry directory for verification. Target-model difficulty selection still uses native and blanked development scores. [Input checks](qwen35_input_checks.json) and [exact prompts and both ID sequences](qwen35_input_pairs.jsonl.gz)

The adapter changes only the scalar log-retention coefficient supplied to the Gated DeltaNet recurrence. It leaves the upstream computation graph in place. Controls can match the actual integrated log retention of the aligned run per sample, layer, and head on the whole prompt or just inside the split span. Shuffling permutes coefficients inside that span to preserve their timing relative to the stored value. Ten deterministic inputs passed whole-logit identity on a randomly initialized four-layer Qwen3.5 graph, across every token position and every vocabulary column. Maximum relative mismatch of the per-head totals was `1.85e-7` for the whole-prompt control and `1.39e-7` for the span control. These checks validate the implementation before the corresponding test on trained weights. [Numerical checks](gate_path_random_initialization_4_layers.json) and [pinned MLX recurrence](https://github.com/ml-explore/mlx-lm/blob/93e6d4a6447b3080861985947f0820e76fcb957d/mlx_lm/models/gated_delta.py)

## Offline reproduction

From the repository root, the already installed MLX environment runs every command below. The scripts open only local checkpoint paths.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
c1_python=results/local_runs/ancestry-budget-20261125/mlx_env/bin/python
c1_scripts=experiments/pro_screen/c1
"$c1_python" "$c1_scripts/checks.py" pairs
"$c1_python" "$c1_scripts/checks.py" gates
"$c1_python" "$c1_scripts/run.py" attention_control dev
"$c1_python" "$c1_scripts/run.py" attention_control test
```

For a complete official checkpoint at a local directory, use the same interpreter for the full-parameter identity test followed by the frozen development and held-out procedures.

```sh
"$c1_python" "$c1_scripts/checks.py" gates --checkpoint "$c1_checkpoint"
"$c1_python" "$c1_scripts/run.py" qwen35 dev --model-dir "$c1_checkpoint"
"$c1_python" "$c1_scripts/run.py" qwen35 test --model-dir "$c1_checkpoint"
```
