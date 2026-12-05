# Powered Thompson batches: a real use, not evidence of higher revenue

**Decision: keep as a CPU application/boundary and an exact-routing example. Do not book a GPU to claim commercial uplift.** With a hard cap of 256 underlying winner draws, the best of the *fixed* 32-customer controls misstates the chance of assigning at most a quarter of traffic to either arm by **0.0177 percentage points on average**. None of the 18 segments has a 1 pp error for this control. In this task, exactness is a specification for a known policy, not an observed material gain over every approximation. The result is not a customer deployment or an online regret trial.

## This is an existing policy, not a new bandit algorithm

[Ha, §1.2, original formula (2017)](https://arxiv.org/pdf/1710.02174) defines h-Thompson sampling by raising the *posterior probability that each arm is best* to h, then normalizing. This is different from raising a posterior density to a power. That paper explicitly considers calculating beta superiority probabilities directly. Independently, [Kemper & Rostam-Afschar §2.1, 2026](https://doi.org/10.1177/1536867X261477558) describe allocating individual experimental units in a batch using the past batch's history; a fresh pair of posterior draws and its winner implements one unit of ordinary TS. These sources motivate our **combination**: neither says their actual study used our powered implementation or our chosen exponents.

For a frozen history H, an independent winner-of-two-arm simulator is a Bernoulli(p) oracle. A cohort of m independently randomized assignments under the existing powered policy is exactly the product of m Bernoulli(q) labels, q=p^h/(p^h+(1-p)^h). This means one sample per arriving person, not one sampled winner copied across all arrivals. If the policy updates its posterior between batches, exact equality of each transition conditional on H implies equality of the entire adaptive history law by induction (with identical conditional outcome mechanisms). It does **not** make sharpening a better policy. A preview cannot be used to revise already delivered mail or already observed rewards: only commit final labels if exact randomization is required.

The proper cheap alternative is not just a pilot used to estimate p and a shared plug-in q. That plug-in makes the batch overdispersed: with qbar=E[qhat], its variance is m*qbar*(1-qbar)+m*(m-1)*Var(qhat). The pinned count kernels in the table are stronger. Where transparent posterior integrals or an inspectable probability table are available, compute p and draw a binomial count plus a uniform ordering directly. For a finite exposed ensemble, one scan can be amortized across all future requests at the same history. We do not present that setting as requiring our black-box technique.

## Prespecified CPU pilot (design relayed before seeing the sector results)

- Real data: [Hillstrom's original randomized email experiment](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html). The original experiment randomly assigned 64,000 customers to three arms. Use the two active mail arms, variable **observed 2-week dollar spending**, and all 18 disjoint channel × ZIP class × new-customer segments (preserve the dataset spelling of the ZIP categories). No demographic choice made using outcomes. These are **18 strata from one trial**, not 18 independent trials or a representative sample of all online experiments. We do not reconstruct what policy the original field experiment ran.
- Deterministically hash original row index to split each customer into posterior construction or downstream outcome evaluation. Under a Bayesian bootstrap for each arm's spending distribution, draw normalized independent exponential weights, select the arm with larger weighted mean, toss a fair coin on an exact tie. Weights are independent across repetitions and arms (not MCMC). Zero-spend rows can be aggregated as one independent gamma weight without changing the law.
- Primary finite reference: 65,536 such posterior comparisons per segment. An oracle returning a uniformly sampled stored winner **with replacement** has p known by exact enumeration *to the evaluator*, not to any policy. A second independent set of 65,536 comparisons per segment provides simultaneous Clopper–Pearson intervals for the underlying continuous-bootstrap p. The receipt propagates those to intervals for the macro primary endpoint via a grid with a derivative-based remainder, not a bootstrap of 18 fictitious independent trials.
- Primary operational event declared before computing the comparison: **one arm receives no more than one quarter of its cohort**. We report absolute error in the probability of this event relative to ideal h-TS; the ideal itself can intentionally concentrate allocations. Auxiliary: TV of the full ordered allocation law (identical to count TV here by exchangeability); expected number allocated to each arm; evaluation-half dollar difference vs ideal allocation, with a normal 95% interval conditional on the train panel and fixed strata (exploratory with sparse, heavy-tailed spend). The latter is NOT realized incremental revenue or adaptive multi-period regret.
- Frozen comparison: h=2.75, m=32, hard cap 256 winner queries (bursts of 64); h=1.5, m=128, cap 320. Numeric h=2.75 competitors include the 6j baseline and the newer adaptive-first and Joint90 tables, not just a naïve estimator. Compare **first responses** on the same maximum; report different mean costs honestly; eventual exact confirmation is a separate no-deadline service. Budget counts posterior-winner queries, not milliseconds or GPU occupancy.

### Results (fixed 18-segment macro means)

Risk error and its interval are **percentage points**. Interval only covers uncertainty estimating continuous-bootstrap p on this fixed panel; it is not population-level uncertainty about other experiments. Raw-cost unit is charged queries; means account for adaptive stopping.

| h / m | method | risk error [simultaneous-reference 95% outer interval] | largest stratum error | mean first cost | whole-group TV |
|---|---|---:|---:|---:|---:|
| 2.75 / 32 | shared plug-in | 1.322 [1.111, 1.497] | 7.064 | 256 | .0456 |
| | fixed shape-256 | **0.0177 [0.0070, 0.0373]** | 0.1312 | 256 | .0438 |
| | adaptive, first only | 0.0823 [0.0691, 0.1081] | 0.8001 | **99.73** | .3919 |
| | 6j provisional first | 0.1855 [0.1625, 0.2291] | 1.1737 | 235.76 | .0461 |
| | Joint90 first | 0.1415 [0.1103, 0.1827] | 0.8519 | 147.44 | .4586 |
| 1.5 / 128 | shared plug-in | 1.599 [1.418, 1.829] | 6.564 | 320 | .0945 |
| | fixed skew-320 | **0.0034 [0, 0.0317]** | 0.0300 | 320 | .00223 |
| | provisional-294 (320 physically) | 0.506 [0.438, 0.715] | 4.830 | 320 | .4171 |

Four of 18 independently checked strata are inside [.33,.67]; one is inside [.45,.55]. In the four h=2.75 certified-range strata, risk errors are **0.0790 pp** (fixed shape), **0.3164 pp** (adaptive first with mean 190.36 queries), **0.5838 pp** (Joint90 first with mean 222.31 queries), and **0.8257 pp** (6j first). A small risk error for one event does **not** imply small joint TV, particularly on skewed sources outside the guarantee. At h=2.75 the fixed strong policy's dollar difference vs ideal is **−$0.003 per 32-person batch**, 95% [−$0.040, +$0.034]; at h=1.5 the fixed control's difference is +$0.002 per 128-person batch [−$0.003, +$0.007]. Equal weighting of these fixed segments; no claim of positive or negative causal payoff.

## Secondary extension: exact routing without purchasing a pilot

This extension was designed **after** seeing that the source population is mostly outside the paper's favorable band. It is not an independently held-out population win. For a cohort of 128 at h=2.75, draw four independent 32-label groups. Use the global direct scalar exact compiler for the first group, which always needs at least 96 raw queries. Save its first 64 raw winners. Route the three later groups to the compiled exact policy only when a two-sided 95% Clopper–Pearson interval on those 64 labels lies entirely inside the already proved [.33,.67] cost band (raw count 30,…,34); otherwise use the scalar. There is **no extra pilot draw**. Given the entire observed past and chosen route, fresh input to either selected exact kernel has the same target product law, so all 128 outputs remain jointly IID. No assertion of conditional exactness on an execution deadline.

For one 32-label exact group the incurred bounds are informative: on the four in-band segments the compiled mean charged cost is at most **243.60**, below the pinned direct scalar mean lower bound **256.99**. Across all 18, direct is provably cheaper than always compiling on **13**, compiling is provably cheaper on **4**, one unresolved by these envelopes (numerically evaluated analytical inequalities, not a claim about every exact kernel). Hence routing is not cosmetic.

Across all 18 frozen empirical-ensemble histories at h=2.75, the conservative no-extra-pilot router costs **666.640** logical draws vs **668.891** always-direct per 128 final assignments: **0.3365%** saved on this panel. For actual 64-row billing with one FIFO across all 128 outputs (no padding recharged per block), a numerically evaluated analytic envelope gives **1.086 to 3.415 paid queries saved per cohort on average**, not four times a per-block saving. It integrates over the characteristic functions of future independent exact suffix costs and brackets the correlation between the initial block's end residue and its route. This is a genuine exact mechanism but a **small** panel effect; no commercial/GPU speedup claim.

## Reproduce

The CPU script reads an in-memory release of the public data ([loader provenance](https://github.com/maks-sh/scikit-uplift/blob/master/sklift/datasets/datasets.py)), checks its SHA-256, never sends email, and never persists customer records. Existing NumPy/SciPy, no model or accelerators.

```sh
cd experiments/a1_fractional/budget_hull/hthompson
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 -B run_hillstrom_cpu.py --out /tmp/hillstrom_recheck.json
python3 -B -c "import json, sys; a,b=(json.load(open(p)) for p in sys.argv[1:]); print(a['panels']['2.75']['methods']['joint90_first']['all18_primary_max'], b['panels']['2.75']['methods']['joint90_first']['all18_primary_max'])" HILLSTROM_CPU_RECEIPT.json /tmp/hillstrom_recheck.json
```

Optional `--data /path/to/hillstorm_no_indices.csv.gz` if offline. The per-stratum sufficient statistics, primary, secondary, costs, intervals and SHA-256 data digest are in the JSON. Reproducing floats bitwise across different NumPy/SciPy versions is not a scientific requirement.
