# The resolution law of test-time steering

**Weekend verdict · K3, atlas precision stop.** The same diffusion model resolves different terminal events at different stages of computation. This matched-path contrast and the action-specific theory survive the registered atlas stop.

On the same 1024 CIFAR diffusion roots, the signed-area classification was above the compute diagonal for luminance and below it for red–green variability. Changing from luminance to red–green variability shifted the signed area by -0.24302 (paired 95% interval [-0.36854, -0.10793]). [Paired event comparison](../../results/local_runs/resolution_law_20261128/analysis/atlas/paired_condition_contrasts.json)

The original dev banks identified 8 profiles. Of these, 2 met the registered precision criterion. [Primary G1 calculation](../../results/local_runs/resolution_law_20261128/analysis/gates/G1_pending_extension.json)

After the fixed precision extension, 2 of 8 identifiable profiles met the signed-area precision criterion, against a preregistered requirement of 6. G1 returned **KILL_ATLAS**. [Final G1 calculation](../../results/local_runs/resolution_law_20261128/analysis/gates/G1.json)

The plan requires at least 4 classified cells after the extension to open even a reduced blind prediction test. The completed atlas fell below that floor. K3 closed the freeze, held-out generation and allocator evaluation. [Registered decision tree](../../WEEKEND_MASTER_PLAN.md)

## Gate decisions

| Gate | Decision | Evidence |
|---|---|---|
| G0 | AMENDED-PASS | [Gate receipt](../../results/local_runs/resolution_law_20261128/analysis/gates/G0.json) · [Raw-row audit](../../results/local_runs/resolution_law_20261128/reviews/auditor/G0.json) |
| G1 | KILL_ATLAS | [Gate receipt](../../results/local_runs/resolution_law_20261128/analysis/gates/G1.json) · [Raw-row audit](../../results/local_runs/resolution_law_20261128/reviews/auditor/G1.json) |
| G2 | Closed by the atlas stop before held-out acquisition | [G1 decision](../../results/local_runs/resolution_law_20261128/analysis/gates/G1.json) |
| G3 | Closed by the atlas stop before held-out acquisition | [G1 decision](../../results/local_runs/resolution_law_20261128/analysis/gates/G1.json) |

## Claims and measurement evidence

| Cell and outcome | Dev problems or roots | Signed area | Paired 95% interval | Registered class |
|---|---:|---:|---|---|
| D1.E1 · CIFAR · luminance | 1024 | 0.098873 | [0.00091983, 0.20002] | above |
| D1.E2 · CIFAR · red–green variability | 1024 | -0.14415 | [-0.23951, -0.042208] | below |
| D2.E1 · Butterflies · luminance | 352 | 0.23338 | [0.01223, 0.46067] | unclassified |
| L1 · QM15 · MATH | 96 | 0.11699 | [-0.041518, 0.28306] | unclassified |
| L2 · Q3 · MATH, thinking | 31 | -0.36596 | [-1.0091, 0.043679] | unclassified |
| L3 · Countdown · direct answer | 138 | 0.22549 | [0.080317, 0.37464] | unclassified |
| L3b · Countdown · short reasoning | 113 | unidentified | unidentified | unclassified |
| L4 · Q3 · MBPP | 81 | -0.033673 | [-0.80839, 0.35137] | unclassified |
| L5 · Q3 · MATH, non-thinking | 48 | -0.14393 | [-0.31818, 0.021245] | unclassified |

Each row uses the enrolled live cohort. Diffusion uncertainty resamples registered blocks of roots. The shaded bands in the figure show pointwise profile uncertainty. [Atlas estimates and sealed inputs](../../results/local_runs/resolution_law_20261128/analysis/atlas/atlas.json)

Butterfly luminance and direct-answer Countdown both had positive signed-area intervals. Each interval remained wider than the registered precision limit, so neither cell earned an above-diagonal classification. [Original and final intervals](../../results/local_runs/resolution_law_20261128/analysis/figures/atlas_precision.png)

| Within-model change | Common problems or roots | Change in signed area | Paired 95% interval |
|---|---:|---:|---|
| CIFAR, mean luminance to red–green variability | 1024 | -0.24302 | [-0.36854, -0.10793] |
| Q3 math, non-thinking to thinking | 31 | -0.2296 | [-1.0264, 0.26354] |
| Countdown, direct answer to short reasoning | 113 | unidentified | unidentified |

The CIFAR contrast uses the same simulated paths. Event prevalence and the measured feature both change. The language contrasts pair common problems and model weights, while prompt, temperature and output cap can change together. [Paired contrasts and condition specifications](../../results/local_runs/resolution_law_20261128/analysis/atlas/paired_condition_contrasts.json)

Moving from Q3 non-thinking to thinking on 31 common math problems changed signed area by -0.2296 (paired 95% interval [-1.0264, 0.26354]). The interval includes zero. The contrast includes the registered changes in prompt, temperature and cap. [Common-problem comparison](../../results/local_runs/resolution_law_20261128/analysis/atlas/paired_condition_contrasts.json)

In the final Q3 thinking bank, the independent-sample cap-hit fraction was 0.53548 (95% interval [0.38056, 0.69355]) at 4096 generated tokens. The terminal success rate includes those capped generations. [Thinking-mode control](../../results/local_runs/resolution_law_20261128/analysis/baselines/L2_dev.json)
At the primary bank’s earliest positive cut, the estimated rate of joint success was lower in shared-prefix pairs than in independent pairs. Their signed difference explains the negative empirical resolution estimate in this bank. [Original moment decomposition](../../results/local_runs/resolution_law_20261128/analysis/atlas/pre_extension/L2_dev_moments.json)

The short-reasoning Countdown bank had 0 successes in 1356 independent outputs. Of these outputs, 1348 omitted the required `Equation:` marker and 8 supplied a malformed expression. Re-decoding reproduced every recorded endpoint. The comparison with direct answering therefore lacked an identifiable variance denominator. [Frozen-format diagnostic](../../results/local_runs/resolution_law_20261128/analysis/diagnostics/L3b_bank_dev_extension_v1_format.json)

On MBPP, 76 of 80 published dev reference programs passed every assertion in the restricted local execution environment. The original tasks and assertions remain in the evaluation. Its success rate measures compliance with this execution contract. [Reference-program diagnostic](../../results/local_runs/resolution_law_20261128/analysis/bootstrap/mbpp_reference.json)

## Precision purchased by the extension

| Cell | Original units | Added, planned / sealed | Extra allowance | Booked with retry reserve | Settled / unsettled debit | Unused allowance |
|---|---:|---:|---:|---:|---:|---:|
| D2 · image-NFE | 256 | 96 / 96 | 80000 | 61250 | 60000 / 0 | 20000 |
| L1 · generated tokens | 80 | 16 / 16 | 2086110 | 2011968 | 743433 / 0 | 1342677 |
| L2 · generated tokens | 24 | 7 / 7 | 1918000 | 1917144 | 1000780 / 0 | 917220 |
| L3 · generated tokens | 120 | 18 / 18 | 161825 | 156160 | 45728 / 0 | 116097 |
| L3b · generated tokens | 80 | 33 / 33 | 1052683 | 1043840 | 884580 / 0 | 168103 |
| L4 · generated tokens | 80 | 1 / 1 | 251731 | 204960 | 5494 / 0 | 246237 |
| L5 · generated tokens | 40 | 8 / 8 | 954264 | 921920 | 403936 / 0 | 550328 |

Charged extra work ranged from 1.1% of the original bank on L4 to 42.0% on L3b. Eligibility followed primary precision. Membership and worst-case costs were fixed before generation, and every original observation remains in the combined estimate. The verdict applies to the attained cohorts. [Per-bank extension accounting](../../results/local_runs/resolution_law_20261128/analysis/gates/G1_extension_accounting.json)

## What the measurements compare

Within each language problem, the terminal label comes from a fixed math, arithmetic or code grader under the frozen generation cap. Diffusion uses a fixed feature threshold on a final image. The horizontal coordinate is the expected amount of work spent reaching a causal cut, divided by the mean fresh-trajectory cost. The vertical coordinate pools estimated within-problem resolved variance before dividing by pooled Bernoulli variance. Directly pooling successes across easy and hard problems would introduce an unrelated difficulty signal.

Signed area integrates the gap from the diagonal over compute fractions 0.1 to 0.9. A cell must have a 95% interval with half-width at most 0.1 to receive a class. The atlas used 2000 bootstrap replicates, resampling whole language problems or blocks of 32 diffusion roots. [Registered rules and units](../../results/local_runs/resolution_law_20261128/analysis/reporting/protocol.json)
Between measured depths the curve is linearly interpolated. Outside the measured grid, the integral uses the nearest measured value. The same resampled indices apply across depths, costs and policies. Negative finite-bank variance estimates remain visible.

Intervention gain compares the probability of at least one success with independent sampling at the same expected budget. The replay spends generated tokens for language or image network evaluations for diffusion. A fractional number of independent policy units interpolates between whole repeats. Prompt prefill and wall time are separate measurements. Checked math answers use an oracle verifier. The prefix, discarded lanes and any pilot count toward the applicable cost.

The Thought Anchors consistency diagnostic reproduced its archived statistic, but retrospective chunk construction, string replacement, character-based costs and new suffix caps change the conditional experiment. The Prefix Consistency cuts also depend on realized final length. Both archives describe regeneration behavior. The prospective gate counts use the live banks. [Thought Anchors audit](../../results/local_runs/resolution_law_20261128/analysis/archives/thought_anchors.json) · [Prefix Consistency audit](../../results/local_runs/resolution_law_20261128/analysis/archives/prefix_consistency.json)

## Independent sampling controls

| Cell | Independent success and 95% interval | Work per fresh sample and 95% interval | Cap-hit fraction and 95% interval |
|---|---|---|---|
| [D1.E1](../../results/local_runs/resolution_law_20261128/analysis/baselines/D1.E1_dev.json) | 0.077436 [0.073298, 0.081916] | 25 [25, 25] image-NFE | fixed horizon |
| [D1.E2](../../results/local_runs/resolution_law_20261128/analysis/baselines/D1.E2_dev.json) | 0.030676 [0.028837, 0.032686] | 25 [25, 25] image-NFE | fixed horizon |
| [D2.E1](../../results/local_runs/resolution_law_20261128/analysis/baselines/D2.E1_dev.json) | 0.17045 [0.15688, 0.18624] | 25 [25, 25] image-NFE | fixed horizon |
| [L1](../../results/local_runs/resolution_law_20261128/analysis/baselines/L1_dev.json) | 0.6467 [0.57292, 0.71877] | 579.32 [532.77, 625.39] generated tokens | 0.1059 [0.063368, 0.15538] |
| [L2](../../results/local_runs/resolution_law_20261128/analysis/baselines/L2_dev.json) | 0.45484 [0.29677, 0.60968] | 3298.3 [2964.7, 3629.6] generated tokens | 0.53548 [0.38056, 0.69355] |
| [L3](../../results/local_runs/resolution_law_20261128/analysis/baselines/L3_dev.json) | 0.05933 [0.038949, 0.084239] | 13.053 [12.581, 13.54] generated tokens | 0.12545 [0.11051, 0.1413] |
| [L3b](../../results/local_runs/resolution_law_20261128/analysis/baselines/L3b_dev.json) | 0 [0, 0] | 355.96 [349.55, 361.67] generated tokens | 0.74189 [0.6969, 0.78466] |
| [L4](../../results/local_runs/resolution_law_20261128/analysis/baselines/L4_dev.json) | 0.36317 [0.2644, 0.46193] | 66.968 [57.804, 76.122] generated tokens | 0.0020576 [0, 0.005144] |
| [L5](../../results/local_runs/resolution_law_20261128/analysis/baselines/L5_dev.json) | 0.53993 [0.41667, 0.65278] | 653.04 [575.3, 734.52] generated tokens | 0.27257 [0.18056, 0.37504] |

A fresh sample uses the same sampler, grader and cap as its intervention. Each linked control receipt also gives a subset estimate of independent pass-at-k, matched-budget independent success, and the separate prompt-prefill measurement where applicable.

## Diffusion resampling calibration

For CIFAR E1, the fixed dev rule selected FK strength 4 using 4 particles on 512 roots.
For CIFAR E2, the fixed dev rule selected FK strength 4 using 4 particles on 512 roots.

The sealed strength grid used 512000 image-NFE. The receipt includes every strength and its interval. It also records the earlier failed device-cast attempt and its submitted work separately. Moving the unchanged log weights to CPU before the double-precision cast allowed the registered resampling computation to complete. [Calibration and cost receipt](../../results/local_runs/resolution_law_20261128/analysis/diagnostics/D1_lambda_choice.json)

## What the theory establishes

The theory file contains 10 results marked proved and checked. Each has a numerical check and an independent theory-review memo. [Proofs and check scripts](../../theory/proofs/resolution_law.md)

Let V be the probability of eventual success given the current state and remaining horizon, and let p be the fresh success probability. Within a problem, the normalized variance of V measures how much the trajectory has already disclosed. Nested continuations estimate that variance and the higher failure moments without fitting a reward model.

A freshly sampled continuation of a checked failure succeeds with probability p(1−g). Its efficiency depends on the expected cost of the new continuation under failure selection. A pair of sibling continuations has joint failure probability (1−p)² + Var(V). At finite p, the exact sharing threshold lies below the compute diagonal. The diagonal is its rare-event limit.

Two exact prefix laws share p = 1/10, g = 2/5 and c = 1/2. Their triple-branch failure probabilities are 19881/25000 and 20421/25000. The equal-cost independent sampler fails with probability 81/100, between those values. Choosing a sibling count therefore requires higher moments.

Two constructed problem mixtures have the same pooled resolution G = 1/2 at the intermediate cut. Their pair-branch gains are 6463/6880 and 7399/6880, on opposite sides of independent sampling. The forecasts retain problem-level cost and success before averaging.

For two coupled lanes whose suffixes use the original conditional kernels independently, the coverage gain equals the negative covariance of their frontier values. The variance is an upper bound and the attainable maximum depends on the value distribution. A selection rule also needs the upper tail of that distribution and its permitted actions. Multistage FK resampling has its own envelope.

Exact checks used 2000 core instances and 2000 extended instances. The maximum absolute discrepancies were 0 and 0, respectively. [Exact checks and counterexamples](../../results/local_runs/resolution_law_20261128/analysis/theory/exact.json)

## Integrity of the smoke decision

G0 received **AMENDED-PASS** under D01. Both original language-model duplicate-string controls failed. The original receipt is preserved alongside the decision. [Original smoke result](../../results/local_runs/resolution_law_20261128/analysis/gates/G0_unadjudicated.json)

| Smoke cell | Sibling excess over fresh strings | Upper limit against a same-prefix continuation | Original tolerance |
|---|---:|---:|---:|
| L1 | 0.060313 | 0.003216 | 0.05 |
| L3 | 0.1982 | 0.02488 | 0.05 |

Independent suffixes can return identical strings because they inherit the same prefix. The original control compared them against samples from fresh starts. The amended control compares siblings with a separately seeded continuation of that same prefix, using the upper confidence limit. The decision to promote this control followed the original misses. [Original and amended G0 comparisons](../../results/local_runs/resolution_law_20261128/analysis/gates/G0.json)

The diagnostic rationale was recorded before a smoke bank sealed. Its promotion to a gate criterion occurred after the original failures were visible. R1 independently reproduced both calculations. [Independent G0 audit](../../results/local_runs/resolution_law_20261128/reviews/auditor/G0.json) · [Amendments and engineering repairs](DEVIATIONS.md)

## Interpretation

The matched CIFAR paths establish that resolution timing can change with the terminal event even when generation cost stays fixed. The theory explains which additional quantities are needed to turn a measured profile into a policy comparison. A confidence interval wider than the registered precision target leaves the regime open. The calibrated FK strengths and synthetic pilot checks are development artifacts. Empirical support for transfer to blind problems and for a charged allocation rule would require a separately frozen study.

## Figures

- Resolution curves. Each live panel shows the measured curve against the compute diagonal. The archive panels use reasoning characters and are explicitly descriptive. [Figure](../../results/local_runs/resolution_law_20261128/analysis/figures/atlas_dev.png)
- Precision of the regime assignments. The original and combined intervals make visible which additional cohorts changed precision and which comparisons remain unidentified. [Figure](../../results/local_runs/resolution_law_20261128/analysis/figures/atlas_precision.png)
- What regeneration inherits. Paired archive contrasts distinguish repeating the original wrong answer from reaching a correct one. [Figure](../../results/local_runs/resolution_law_20261128/analysis/figures/archive_prefix_consistency.png)

## Reproduction and artifacts

Run this command from the repository root with its recorded local environment. It re-derives the accepted numerical artifacts from sealed inputs, compares them with the published JSON and verifies the claims register.

```sh
env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader nice -n 10 python3 -B experiments/resolution_law/src/reproduce.py --through G1
```

[Claim-to-source register](claims.json) · [Frozen gate definitions](PREREG_GATES.json) · [Acquisition and decision ledger](LEDGER.md) · [Analysis conventions](ASSUMPTIONS.md) · [Protocol changes](DEVIATIONS.md) · [Verified proofs](../../theory/proofs/resolution_law.md) · [Independent atlas audit](../../results/local_runs/resolution_law_20261128/reviews/auditor/G1.json) · [Primary literature records](../../results/local_runs/resolution_law_20261128/reviews/prior_art/occupied_sources.json) · [Final independent sign-off](../../results/local_runs/resolution_law_20261128/reviews/auditor/FINAL_SIGNOFF.json)
