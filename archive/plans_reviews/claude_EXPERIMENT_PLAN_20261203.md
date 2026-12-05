# Experiment handoff and stopping rules

## What is already done on M4 CPU

- Synthetic m=128–4096, three β, 128 full trials/arm/size. At α=2.75,m=4096 the original CFTP-plus-independent-Mendo cost over the calibrated full-label gate is 48.77× in logical draws. Original estimate integrates gate repetitions; calibrated full trajectories are observed. Full-vs-asymptotic distinction matters.
- Independent extended variance-reduced estimate m=1024–65536: slopes .242 [.222,.261], .494 [.477,.511], .743 [.726,.759] for β=.25,.50,.75. These are finite-range bootstrap intervals and the extended costs integrate conditional expectations, not measured live GPU times.
- Verified 7B answer pools: AIME60 and MATH500, 64 attempts/question. Raw pmax≤.30, raw top-two≤.40, powered top-two≥.80: 15/60 AIME and 14/500 MATH500; five pass both disjoint 32-draw halves as well. On all 29 candidate questions, exact empirical-table replay has 0/29 wins; best old / new calibrated median .591. The empirical distribution is not the population law. The structural gate warrants an OOD CALM test, not another round of the same math replay.
- Evidence: [slope figure](../../experiments/a1_fractional/evidence/scaling.svg), [scaling estimates](../../experiments/a1_fractional/evidence/rb_summary.json), [screen](../../experiments/a1_fractional/evidence/screen_summary.json), [paired CPU replay](../../experiments/a1_fractional/evidence/replay_summary.json).

## What to run next on an independent A100

Use the frozen [CALM-L protocol](../../experiments/a1_fractional/gpu/README.md): α=2.75; new canary/dev/held-out contexts fixed before running; CFTP+Mendo and direct early rejection both exact, and both new exact arms (joint and calibrated). Match hardware, weights, source generation code, batch-size tuning opportunities and arm order. Do not use the historical integer run to tune or claim victory on the fractional holdout.

- 2 canary contexts (8 cells), 4 dev contexts (128 cells), 24 held-out contexts (768 cells). Tune only after canary; if all eight canaries censor at two seconds, stop rather than open holdout.
- Same physical microbatch 128; compare prefetch 128/256/512/1024 for every arm. All physical and logical source consumption, unused prefetch, counts of completed/censored outputs, and synced wall time must be logged. Resumable per-cell receipts in Drive are mandatory before launching. Keep only derived tables and manifests in Git.
- Primary endpoint: common 2s restricted mean time to first output (RMST) and delivery-rate curve; cluster uncertainty by context and keep censored cells. Compare to both exact baselines, not just the weaker one. No completed-only ratio as a primary metric, and no statement that early retained outputs are themselves exact.
- If verified wins are only in logical draws, report an algorithmic result, not a deployment latency win. If the held-out distribution lacks the measured mechanism, report prevalence/uncertainty, not an extrapolation. Do not interrupt the independent Gemini queue or combine times across GPUs.
