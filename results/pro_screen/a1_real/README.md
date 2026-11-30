# A full-vocabulary product of GPT-2 next-token predictions

The adaptive block sampler used **55.96 source labels per output**, compared with **74.66** for equal-mixture marked CFTP, on 64 distinct WikiText-2 articles. The document-paired ratio of mean queries was **0.750** with a 95% bootstrap interval of **0.723–0.777**. All 64 document-level mean comparisons favored the adaptive sampler. Restricting the analysis to the 60 official test articles gave a ratio of 0.751 (0.724–0.779). [Summary](summary.json) · [Per-document measurements](per_document_methods.csv)

| Sampler | Mean calls | Median | P95 | P99 | Largest observed | Sampling seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair rejection | 111.76 | 28 | 516 | 1,224 | 6,100 | 2.63 |
| Marked CFTP, equal mixture | 74.66 | 34 | 282 | 626 | 2,848 | 5.73 |
| Generic ERS envelope, doubling batches | 414.24 | 62 | 2,046 | 4,094 | 32,766 | 6.25 |
| Adaptive block | 55.96 | 30 | 254 | 510 | 4,094 | 1.93 |

Pair rejection had the lower mean on 20 of 64 articles. Those articles had median overlap $Z=0.263$, compared with 0.024 on the other 44. For *Brock Lesnar*, pair rejection took 4.28 queries per output and the adaptive method took 5.93. Marked CFTP had the lower empirical P95 on three articles and the lower P99 on nine. Its largest observed bill was also smaller. The table pools 1,024 independent outputs per article per method. Each call counts one requested source label, including all labels in rejected trials. [Article-level costs](per_document_methods.csv) · [Exhaustive overlaps](exhaustive_targets.csv)

## Frozen task

One checkpoint supplied both experts. It predicted token 33 of an article paragraph from either the first 32 GPT-2 tokens or the final eight tokens of that same prefix. Both sources used temperature one and all 50,257 output IDs, including EOS. The target was the normalized elementwise product of these two next-token distributions. We used all 60 articles from the official test split and the first four validation articles in file order. Each contributed the first nonheading paragraph with at least 33 tokens. The split describes corpus selection. Overlap with GPT-2 pretraining was unmeasured. [Document manifest](documents.csv) · [Frozen weights, tokenizer, corpus and distribution hashes](frozen_inputs.json) · [GPT-2](https://huggingface.co/openai-community/gpt2/tree/607a30d783dfa663caf39e06633721c8d4cfcd7e) · [WikiText-2](https://huggingface.co/datasets/Salesforce/wikitext/tree/b08601e04326c79dfdd32d625aee71d232d685c3/wikitext-2-raw-v1)

The 128 one-example CPU forward passes took 2.51 seconds. Source table construction for all documents took another 2.22 seconds. The sampling times in the table cover the Python implementation against cached distributions, including random label generation. Each request generated exactly the requested number of fresh labels. Independent random streams supplied each source and each method's auxiliary draws. An integer CDF represents the binary64 softmax weights exactly up to normalization and refines uniform random bits when a 64-bit cell crosses a CDF boundary. [Preparation](../../../experiments/pro_screen/a1_real/prepare.py) · [Label oracle](../../../experiments/pro_screen/a1_real/oracle.py) · [Evaluation driver](../../../experiments/pro_screen/a1_real/evaluate.py)

## Output law

All 262,144 outputs lay on the enumerated target support. The exhaustive mean target masses of the leading 1, 5 and 20 tokens were 59.01%, 87.89% and 96.92%. The adaptive sampler gave 59.11%, 88.02% and 96.86%. A full-vocabulary unbiased squared-$L_2$ diagnostic differed from its exact-target expectation by 1.89 Monte Carlo standard errors. The measured paired-rejection cost was 111.76 against an exact prediction of 112.13. Marked CFTP averaged 3.516 attempts per accepted output against an exact prediction of 3.506. [Exhaustive distributions summary](exhaustive_targets.csv) · [Calibration diagnostics](summary.json)

The observed next token ranked first under the 32-token expert on 19/64 articles, the 8-token expert on 12/64 and the product on 16/64. Their mean negative log likelihoods were 4.15, 5.12 and 6.21 nats. These figures describe the predictive target whose sampling cost was measured. Complete continuations and generation latency require a separate evaluation. [Held-out token scores](summary.json)

## Offline reproduction

From the repository root, with the frozen files already present and the versions in the receipt, run

```sh
python experiments/pro_screen/a1_real/prepare.py
python experiments/pro_screen/a1_real/evaluate.py
```

`prepare.py` accepts `--model-dir` and `--data-dir` for alternate local cache layouts. `evaluate.py` stores fresh per-output traces under the ignored `results/local_runs/pro-a1-real/draws/` directory and reuses completed documents with identical input and implementation hashes.
