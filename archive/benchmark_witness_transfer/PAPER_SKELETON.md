# Do favorable benchmark weights transfer to new questions?

## Abstract

Stress tests of language-model rankings often choose task weights and measure their effect on the same questions. We ask how much of the resulting change in a pairwise accuracy gap survives when the weights are frozen and the questions change. Across 23 published systems and 232 cross-group pairs, the average gain from reweighting falls from 4.28 to 1.31 percentage points on MMLU-Pro and from 6.45 to 3.78 on BIG-Bench Hard. The latter values are exact for the remaining questions in each archive. Among 62 and 93 discovery reversals, the same endpoint reverses the ordering on the remaining pool in 2 and 26 cases, respectively. Simple exchange between discovery panels estimates transferable gain closely in both suites. These findings distinguish how far a task mixture moves a score gap from whether the induced ordering repeats.

## Introduction

A reweighted leaderboard can answer a substantive question about the mix of tasks a user cares about. A different exercise searches for a mix that makes one specified model look best relative to another. Both can produce a large change in the reported gap. The second uses the observed task differences twice, first to select the weights and again to quantify their benefit. A plausible weight vector can therefore capitalize on accidental variation in the questions used to select it.

Our experiment keeps the tasks, systems, prompts, answers, metric and selected weights fixed when it moves from discovery to confirmation. The question is whether favorable task composition captures stable specialization, sampling variation, or both. We also test the stronger claim made by a rank reversal: whether the same admissible composition again changes the sign of the gap.

## Relation to existing work

Benchmark-distribution sensitivity and social-choice analyses establish that changing how performance is aggregated can change model rankings. Family-DIF recomposition evaluates changes across held-out model owners with a shared item bank. We condition on fixed model pairs and hold out questions within task. Contemporary work on adaptive benchmark evaluation motivates the separate selection and confirmation stages. The new evidence is the size of transfer and the frequency of repeated reversals under an explicit evaluation design. [Ailem et al.](https://arxiv.org/abs/2404.16966) · [Zheng and Yang](https://arxiv.org/abs/2609.00482) · [Gordienko et al.](https://arxiv.org/abs/2605.23628) · [Zhang et al.](https://arxiv.org/abs/2605.05973).

## Method

For an oriented fixed pair, let $d_t$ be its paired difference in mean correctness on task $t$, and set $u_t=1/T$. A witness is a task mixture selected for this pair. Its objective is $(w-u)^\top d$ over the simplex subject to $u_t/2\leq w_t\leq 3u_t/2$. The optimizer gives its largest weights to the largest task differences and averages boundary ties. Swapping the two models reflects the optimum about $u$. An ordering changes only when the signed gap crosses zero. A tie is excluded from reversal counts. Averaging each panel’s own optimum is always at least as large as exchanging their weights. The sign of optimism on a disjoint remainder is empirical. The finite-population derivation and the algebra are in [the mathematical appendix](THEORY.md). The distinction between optimizing a sample average and evaluating a frozen decision is classical. [Mak, Morton and Wood](https://doi.org/10.1016/S0167-6377(98)00054-6).

Within each task we reserve a small source-validation probe, create two disjoint discovery panels of 32 items each, freeze both sets of weights, and then open 48 confirmation items. We compute one joint influence per item, preserving correlations from pairs that share models or questions. A stratified finite-population variance with a Welch critical value and a Bonferroni correction gives simultaneous approximate bands over the two suites. Finally we open the reserve and calculate the exact mean over confirmation plus reserve. That census is the conditional target of the interval and contains the confirmation observations.

## Evidence

**Source reproduction.** We reproduced 224 source-grade cells on MMLU-Pro and 384 on BBH using the original model-detail records for both named anchor models. We removed whole duplicate-stimulus classes and resolved items against source prompts before numerical evaluation. Source controls and the finite-population positive and null experiments are documented in the [G0 report](G0_REPORT.md).

| Suite | Discovery | Confirmation [simultaneous band] | Exact residual | Share of discovery gain lost |
|---|---:|---:|---:|---:|
| MMLU-Pro | 4.28 | 1.56 [1.12, 2.01] | 1.31 | 69.33% |
| BBH | 6.45 | 3.47 [3.10, 3.85] | 3.78 | 41.35% |

All entries except shares are percentage points of pairwise gap relative to equal task weights. The lower bounds on optimism are 2.27 points on MMLU-Pro and 2.60 on BBH. Thus a real transferable signal and substantial discovery optimism coexist in both archives.

**Changes in order.** Across 464 pair–panel witnesses per suite, 8 of 62 MMLU-Pro discovery reversals and 20 of 93 BBH discovery reversals repeat on the confirmation panel. The residual census repeats 2 and 26 of the original reversals. These are paired same-endpoint counts across dependent comparisons. Both ends of the symmetric stress set are tested on each evaluation panel.

**Worked pair.** Take the first MMLU-Pro pair by archived identifier that repeats a same-direction reversal in the census. The gap for `YOYO-AI__ZYH-LLM-Qwen2.5-14B-V2-details` relative to `unsloth__phi-4-bnb-4bit-details` goes from 1.56 to -1.23 points on the discovery panel, and from 0.56 to -0.17 points on the full residual pool. This is an illustration selected for exposition after the aggregate counts were fixed.

**Estimating the deployable gain.** Exchanging the two discovery panels yields signed census errors of 0.05 and -0.19 percentage points. Efron correction leaves positive errors of 0.82 and 0.69 points. The tables in the [full report](FINAL_REPORT.md) include out-of-bag estimates, the separately costed pooled fit, a score-independent cyclic reassignment, all prespecified resplits and leave-one-name-group-out ranges.

**Attribution.** On MMLU-Pro the frozen witness outperforms the cyclic reassignment on the remaining questions by only 0.34 points. The corresponding difference on BBH is 4.40 points. This comparison qualifies how much of the observed carryover can be attributed to the choice of task weights.

![Discovery and confirmed gap changes, with same-endpoint ranking reversals](../../results/local_runs/independent_directions_20261128/witness_transfer/figures/witness_transfer.png)

**Figure.** Left, the same weights on discovery questions, confirmation questions, and the residual census. The interval is conditional on the discovery selection. Right, repetition requires a strict reversal at the same endpoint. Confirmation and census share observations. [Vector figure](../../results/local_runs/independent_directions_20261128/witness_transfer/figures/witness_transfer.pdf).

## Limits and discussion

The study samples questions within fixed tasks. Model identifiers define balancing strata and do not establish ancestry. We use the published correctness records and cannot identify training contamination or correct every historical scoring artifact. Shared templates can survive exact-text deduplication. The chosen weight range expresses a particular stress test and each pair receives its own optimal composition. Real domain priorities, different task sets and newly released models require fresh evidence. A prospective use of these results is to report how much movement persists on a reserved panel and to check actual rank reversals separately.

## Evidence for the manuscript

[Preregistration](PREREG_GATES.json) · [Exact input and model roster](../../results/local_runs/independent_directions_20261128/witness_transfer/design/manifest.json) · [All model-level public and macro scores](../../results/local_runs/independent_directions_20261128/witness_transfer/analysis/sensitivity.json) · [Independent audit](../../results/local_runs/independent_directions_20261128/witness_transfer/audit/G1.json) · [Claim registry](claims.json) · [RouterEval paper and public release](https://aclanthology.org/2025.findings-emnlp.208/).
