# Slack-Wald: should the regularized gate earn a new GPU run?

**Decision: do not queue a standalone Slack-Wald GPU job.** At TV ≤ 0.01, allowing free, distribution-aware per-context oracle tuning did not uncover a meaningful reduction in sample cost or p95. The 640-draw cap and fallback, not the new regularized gate, explain the large reduction on CALM. A zero-slack deadline method, calibrated delivery certificates, and matched-compute/sequence service remain distinct hypotheses; this experiment does not kill them.

## Two different evidence levels, not one blended statistic

* **Qwen:** full hidden logits from 16 development and 32 previously inspected holdout Vietnam-Wikipedia contexts. Evaluation uses the stored logits as the categorical IID law, which allows ground truth on the whole vocabulary. The tested samplers only see successive labels. Costs are CPU-replay raw label counts, **not observed generation wall time**. Cross-document/domain generalization has not been tested.
* **CALM-L:** 16 development and 48 previously inspected LAMBADA holdout contexts; pool both reference halves (32,768 raw draws apiece), retain the observed invalid-word rate and charge rejected raw labels. This measures behavior on the finite **empirical** word laws. It does not identify the latent CALM distribution, real timing, unknown tails, or certify the approximation error on the model itself. All archived per-context digests are checked; the standalone Qwen panel has 32 holdout IDs, NOT 48.

## Upper bound, independent of Monte Carlo cost noise

For k=2, beta=3/4, T the first duplicate, mu=E[T], C the mean cost of the unchanged CFTP proposal, u_x=mu p_x/2 and v_x=delta+(1-delta)u_x, define A=E_{q2}[v^beta], h=(1-delta)E_{q2}[v^(beta-1)]. The uncapped output law is q2(x)v_x^beta/A. Within-round Wald stopping and renewal across complete independent attempts give E[raw valid labels per output]=(C+mu*h)/A. An invalid fraction simply scales the mean by 1/valid. Even if proposal cost correlates with its candidate label, renewal does not require within-attempt reward/cost independence. Because C>=mu, h_delta<=h0, the speed ratio is bounded by (A/A0)(1+h0)/(1+h_delta). Larger delta increases mean speedup; TV from q2.75 is nondecreasing via monotone-likelihood-ratio ordering in p_x (threshold downsets attain TV). We allow the oracle max delta at TV=.01 for **each** context; this is not an implementable estimator. Mu calculated by integrating exp(-t) prod_x(1+t p_x); numerical integration, not a symbolic certificate.

| Holdout | Median oracle ceiling on mean speedup | Largest single-context ceiling | Simulated mean speedup [95%] | Simulated p95 speedup [95%] |
|---|---:|---:|---:|---:|
| Qwen, 32 | 1.0545x | 1.1350x | 1.0446 [1.0411,1.0486] | 1.0505 [1.0440,1.0570] |
| CALM empirical, 48 | 1.0674x | 2.0354x | 1.0472 [1.0420,1.0533] | 1.0409 [1.0360,1.0454] |

Speedup rows = ratio of panel mean costs / mean within-context nearest-rank p95, not a global pooled p95. Brackets are paired context bootstraps on these reused panels (4,096 draws); they do not account for CALM spectrum-estimation error. The original conservative certificate delta^.75/A <=.01 gives median ceilings of only 1.0025x/1.0058x (Qwen/CALM). The improved 1−A0/A certificate gives 1.0213x/1.0303x. The 3x empirical hypothesis did not materialize; the synthetic-family claim is a different statement. A fresh pilot of 32 whole independent attempts before generating one output multiplies expected cost by 1+32A, averaging **17.43x Qwen / 17.08x CALM** at oracle delta. This is one explicit calibration scheme, not a lower bound on every possible certificate. Dev-only global delta tuned at 0.01 still breaches 0.01 on 5/32 Qwen and 1/48 CALM held-out contexts (uncapped analytic-law TV).

## Where the short-deadline benefit actually comes from

Alpha 2.75, cap 640 **raw** calls, independent seeds, 16,384 replications per arm per context. The JK comparator is a dev-frozen randomized mixture of adaptive thresholds 6/12 using the same leave-one-out correction as the archived strong baseline, matched to the candidate's dev mean cost. Holdout means are measured, not assumed equal. TV is a full-vocabulary marginal plugin; MC noise is quantified separately. Analytic q_delta and continued exact samples form a zero-mean control variate for hard-timeout laws (see below).

| Holdout | Method | Mean raw | Average of within-context p95 | Full marginal TV estimate |
|---|---|---:|---:|---:|
| Qwen | Wald + JK fallback (zero slack) | 88.24 | 235.84 | .00072 |
| Qwen | dev-fixed Slack + JK fallback | 85.69 | 227.66 | .00551 |
| Qwen | matched Adaptive-JK | 82.37 | 138.00 | .00872 |
| CALM empirical | Wald + JK fallback (zero slack) | 319.17 | 516.40 | .01563 |
| CALM empirical | dev-fixed Slack + JK fallback | 316.59 | 514.98 | .01830 |
| CALM empirical | matched Adaptive-JK | 323.74 | 485.33 | .01457 |

See mc_r16384_locked.json for exact means. Setting the two methods to the **same** hard cap, the added slack reduces average within-context p95 by just 8.19 [4.73,12.27] calls on Qwen and 1.42 [.46,2.52] on CALM. Uncapped reference p95: 236.53, 1297.60 respectively. Strong Adaptive-JK uses 7.15 more raw labels on CALM than fixed Slack, so do not assert strict dominance: it has lower p95 and lower risk, but not lower mean. Independent-half unbiased squared-L2 difference (Adaptive-JK minus Slack) is −.0001873 [−.0002885,−.0000987] on CALM; it is +.0000588 [+.0000238,+.0000988] on Qwen. One model is a tradeoff; the other does not support the regularization story.

**A decision not a p-value.** On Qwen's 32 fixed laws, simultaneously independent simulator replicates and Jensen's inequality plus McDiarmid give mean true TV(Adaptive-JK,q) ≤ mean plugin full TV + sqrt(log(100)/(2*32*16384)) = **.010814**, with 99% one-sided MC confidence. Each Rao-Blackwellized policy output is a probability vector, so replacing one replicate changes the panel statistic by at most 1/(32*16384). This is a finite-panel Monte Carlo guarantee, not a claim about future prompts. This admissible baseline costs 82.37 raw calls on average, within a 96–160 mean-budget ceiling; even zero TV cannot beat this comparator by the proposed absolute .015. A context equal-cost test at 128 uniform calls also has a smaller ceiling. The analogous conditional-on-the-empirical-spectrum upper bound on CALM in this higher-mean experiment is .01628, insufficient by itself to rule out .015. Negative kill for Slack does not make p95 information-theoretically unimprovable.

**Numerical method.** For a capped hybrid let Y be the continued uncapped Slack output from the SAME prefix, F its timeout, and J be the vector of conditional probabilities of the fallback. Estimate the law by q_delta + mean[1_F(J−onehot(Y))]. This is unbiased for the marginal returned by the capped hybrid despite completion-selection bias. For adaptive/fixed JK we average the conditional probability vectors, not random returned labels. Cross-half inner products give unbiased squared L2; plugin TV is not declared an unbiased estimator. A separate 9-cell check (100k direct-label outputs per cell) verifies the closed-form output and mean-cost predictions; largest empirical output-law discrepancy .00256. The online algorithms never receive q_delta or logits.

## Reproduce

From ML_Research on M4, without installs or GPU:
```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PY=~/miniconda3/envs/ai_gateway/bin/python
S=experiments/a1_fractional/budget_hull/slack_wald_ceiling.py
D=results/local_runs/a1-slack-ceiling-20261204
nice -n 12 "$PY" "$S" --stage smoke
nice -n 12 "$PY" "$S" --stage all --reps 2048
nice -n 12 "$PY" "$S" --stage mc --reps 16384 --lock "$D/mc_r2048.json"
nice -n 12 "$PY" "$S" --stage lowbudget --reps 8192
```
Source arrays, context-level estimates and fold results are mirrored in the indicated inputs and local JSON/JSONL. Context checkpoints skip completed IDs on rerun. The 112-context ×16,384 confirmation took 125 s single-core CPU (roughly 14,700 context-replicates/sec, multiple paired arms per replicate). This is simulation throughput, not model inference speed. Every simulation either extends to an uncensored terminal label or fails explicitly at a 4M-call guard; no censored terminal outputs are dropped. The low-cap sensitivity has a distinct dev lock and is not a fresh blind model test.

## CALM: direct test inside 96–160 mean-budget range

With a common 192-raw-call hard cap, 16 dev locks then 48 reused holdout empirical laws, 8,192 replications per arm per context: Adaptive-JK threshold mix (3/6) spent **147.21** calls vs **149.39** for Slack+JK192; average within-context p95 **166.67 vs 176.08**, full TV plugin **.10430 vs .10910**. Zero-slack Wald+JK192 spent 149.81 with p95 176.10 and plugin TV .10740. With fixed JK (163.08 raw) the conclusion misleadingly looks positive: its plugin TV is .13369. At 192 calls both methods bear substantial bias on these difficult word laws; this is genuine room for another method, not a positive result for Slack. Adaptive minus Slack squared-L2 difference −.000156 [−.000546,+.000287], so do not claim its superiority on that loss.

**Fixed-panel upper on attainable gain:** for this deployable candidate vs Adaptive-JK, mean true **TV(JK)−TV(Slack) ≤ 0.00956** with one-sided MC confidence 99.75%, below .015. Jensen + bounded differences gives TV(JK)≤0.10730. A top-16+other sign witness learned on independent half A, scored on B (and vice versa), lower-bounds true TV(Slack); each validating replicate's test functional has range at most 2 due to the signed continuation control variate. Two Hoeffding lower bounds and a union bound with baseline UCB give TV(Slack)≥0.09774. This uses fixed dev choices, cannot establish the same population bound on an unseen CALM law, and does not exclude *other* algorithms from improving by .015. Artifacts: calm_low192_r8192.json, low192_devlock.json, low192_gain_boundary.json.
