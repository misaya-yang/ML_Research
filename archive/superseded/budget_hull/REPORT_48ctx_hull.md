# CALM CPU gate · 2026-12-04

**No-go for claiming a meaningful unrestricted integer-hull gap on this panel. Yes-go for the budget-dependent theorem.** Access to threefold collisions is the cliff, not universal failure of inexpensive approximation. No new GPU experiment launched.

## Existing CALM-L 48-context word holdout, alpha 2.75

Each of 48 context ZIP records matched its stored SHA-256 and the manifest. Two independent reference halves of 32,768 raw draws per context. Original validation arms: 96 outputs per arm and context; missed deliveries included. Intervals below are paired context bootstrap, 4,999 replicates, conditional on the recorded reference halves.

| Quantity | Mean [95% CI] |
|---|---:|
| Oracle distance using only orders 1–2, top64+rest | .1711 [.1544,.1867] |
| Oracle distance through order 3 (same with tested orders up to 48 and infinity), top64+rest | .00924 [.00791,.01059] |
| Cross-half adjacent integer mix, full label space | .04768 [.03910,.05657] |
| Reference split disagreement, full label space | .04506 [.03673,.05360] |
| Wald empirical TV benefit over the original factorial-640 GPU arm | .03256 [.01948,.04611] |
| Powered mass outside the training-half top16 | .00916 [.00613,.01352] |
| Oracle head+tail improves cross-half TV over integer hull (top64+rest) | .00277 [.00231,.00327] |

Adjacent q2/q3 oracle fit (full-label TV) also gave .00924 in-sample. The full empirical reference halves are noisy, not a certified lower bound. **0/48** contexts had a hull gap above both .03 and the paired reference reproducibility benchmark in both halves (descriptive interval for 0/48: exact binomial 95% [0, .0740], under an IID-context interpretation). The gap ranked prior Wald gains with Spearman .448 [.215,.637]. That is interesting post-hoc rank association, not an independently pre-registered prediction or evidence that this small miss caused the measured hardware gain.

## Fixed 640-draw replay and decision

Replay pulls multinomial batches from one archived raw half (counts include invalid draws); it then scores the outcome law against the powered reference in the other half. The fixed factorial mixtures use empirical factorial counts, not exact integer samplers. The head-tail arm pays for its 160-draw pilot within the same physical budget. Across contexts the trial-integrated TV values were about .176 for the empirical power plug-in, .073 for the .25/.75 factorial order-2/3 mixture, and .080 for the simple head-tail arm. Head-tail minus factorial mix: +.0071 [-.0005,+.0177]. This is not a deployed latency or p95 comparison. Held-out truth is approximated by the finite reference. Analytically averaging many replay outcomes cannot be compared directly with TV of only 96 observed hardware draws.

Keep the [budget-dependent theorem](../../../experiments/a1_fractional/budget_hull/THEOREM.md), including the arbitrary-head version. Do not cite CALM as a real-world universal separation at tolerance .03. If further CALM application work is approved, compare the very strongest inexpensive order-2/3 baseline at a matched latency and output count, rather than sweeping more Wald variants. At present the stated positive-gap gate failed.

## Reproduce on the M4 checkout

```sh
cd ~/paper_project/ICML_2027
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  ~/miniconda3/envs/aidemo/bin/python -B experiments/a1_fractional/budget_hull/replay.py \
  results/local_runs/a1-a100hm-20261203/word_frontier_holdout \
  /tmp/calm_budget_hull_replay.json
```

Run receipts: `results/local_runs/a1-budget-hull-20261204/`. Inputs preserved. Initiating a G4 CPU run from the M4 was blocked at the network access layer; completed with M4 CPU only. No GPU process, card lifecycle or main Git state changed.

### Equal-output-count sensitivity
Repeat the replay with 256 independent multinomial draws of 96 outputs from each integrated replay law, matching the observed arms' reporting sample count. Estimated empirical TV is .12170 [.10568,.13715] for the new factorial mix and .12644 [.10612,.14768] for head-tail, vs old measured factorial .12033 and Wald .08777. The cheap replay shows no new observed win after this adjustment; it still cannot substitute for same-hardware data. `precision_matched_result.json` SHA-256: `897c7a890d1ce726834f4461fe69e55cc0532a35e7c6775b01d87e1ac3041797`. Initial replay: `result.json`, SHA-256 `f42e0245bb088bb1e7a3629d3a0bf2842f08195213dcc0b4ed216527d6759274`.
