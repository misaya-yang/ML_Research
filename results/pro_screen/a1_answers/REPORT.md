# Exact sampling of complete two-digit MATH-500 answers

Simple paired rejection required **40.01 source answers** per product-law output. The adaptive block sampler required **45.45**, a **13.6% increase** with a paired 95% interval of **8.5% to 18.9%**. Against marked CFTP and generic ERS, adaptive blocks reduced mean source calls on all 64 questions. For this direct-answer setting, paired rejection had the lowest mean cost.

| Exact sampler | Outputs | Mean source answers | Pooled p95 | Pooled p99 | Adaptive / comparator, paired 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| Paired rejection | 65,536 | 40.01 | 150 | 314 | 1.136 [1.085, 1.189] |
| Marked CFTP | 65,536 | 72.02 | 270 | 560 | 0.631 [0.615, 0.648] |
| Generic ERS | 65,536 | 137.13 | 510 | 1,022 | 0.331 [0.315, 0.351] |
| Adaptive blocks | 65,536 | 45.45 | 126 | 510 | 1.000 |

Adaptive blocks used fewer source calls than paired rejection on 10 of 64 questions. The adaptive-to-paired mean ratio stayed between 1.116 and 1.144 after leaving out each question in turn. Exact pair-rejection expectation averaged 40.273 calls. The table reports means across equally weighted questions. Intervals resample the 64 questions together across methods. Tail quantiles pool the 65,536 outputs per method.

## What was sampled

The official MATH-500 test file contains 500 distinct problems. Exactly 236 answer strings were literal decimal integers from 0 through 99. Before inference, the first 64 eligible IDs in ascending SHA-256 order were locked. The panel includes all seven subject categories. Both frozen 4-bit checkpoints received the original problem and an instruction to give exactly two decimal digits, with a leading zero when needed. Each used its stored chat template with thinking disabled. [Prospective protocol](../../../experiments/pro_screen/a1_answers/protocol.json) and [selection receipt](panel_lock.json)

The ten ASCII digits had identical single-token encodings under both native tokenizers. For each question and each model, the first digit was normalized over ten logits at temperature one, and the second digit was normalized separately for each of the ten possible first digits. Multiplying the two probabilities gave the source law for the complete answer from 00 through 99, with termination after digit two. The product target multiplies the two **complete-answer probabilities** and normalizes across the 100 possibilities. Gold answers were used for eligibility and scoring. The inference function received only the problem text.

All entries in both 64 × 100 source tables were positive. The largest absolute normalization error was 5.56 × 10⁻¹⁶. First-digit logits agreed exactly across all ten later branches. The overlap sum ranged from 0.01128 to 0.76619. An exact categorical oracle generated fresh independent answer labels from the frozen binary64 weights. The four samplers saw only those labels and their own independent random streams. Every source answer, including answers consumed by rejected proposals, counted as one query. The recorded method costs are label counts and CPU simulation time. [Frozen inference and model hashes](frozen_inputs.json), [full answer trees](full_answer_laws.jsonl.gz), and [normalized product laws](normalized_product_laws.jsonl.gz)

## Gold answers and sampling checks

| Distribution | Gold argmax count | Mean probability assigned to gold | Mean gold NLL, nats |
| --- | ---: | ---: | ---: |
| Qwen2.5-Math-1.5B-Instruct-4bit | 2/64 | 2.71% | 8.41 |
| Qwen3-1.7B-4bit | 1/64 | 2.67% | 8.49 |
| Normalized product | 3/64 | 4.66% | 14.28 |

The direct-answer protocol yielded low solving accuracy. All four samplers targeted the same product law. Their full-law squared-L2 diagnostics were within 1.42 null Monte Carlo standard errors of the exhaustive targets. Per-sampler raw outputs include every returned complete answer and both source call counts. [Full query and law diagnostics](summary.json), [gold diagnostics](complete_answer_summary.json), and [raw traces](sampler_traces.tar.gz)

The run used an Apple M4 Max with 36 GiB unified memory, MLX 0.32.5, MLX-LM 0.32.2 and 4-bit group-size 64 weights. Enumerating the two sources took 36.80 and 25.51 seconds. Sampling the 262,144 outputs took 7.96 seconds in CPU sampling loops. These timings use precomputed source laws and exclude repeated model serving costs. [Per-question, per-method results](per_document_methods.csv)

## Reproduction

The following commands use the fully local weights and data, with the repository root as the working directory.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
answer_python=results/local_runs/ancestry-budget-20261125/mlx_env/bin/python
answer_code=experiments/pro_screen/a1_answers
answer_out=results/pro_screen/a1_answers
answer_cache=results/local_runs/pro-a1-answers
"$answer_python" "$answer_code/prepare.py" freeze
"$answer_python" "$answer_code/prepare.py" enumerate
"$answer_python" experiments/pro_screen/a1_real/evaluate.py --laws "$answer_cache/distributions.npz" --documents "$answer_out/documents.csv" --draw-dir "$answer_cache/draws" --out "$answer_out" --reps 1024 --seed 20261127
"$answer_python" "$answer_code/finish.py"
```
