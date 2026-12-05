# Known-law joint fidelity at native budgets

**Question.** At the same paid 65,536 or 131,072 IID labels and M=128 outputs as the CALM head/tail test, can a well-tuned pooled approximation always match the noninteger target? On the tested diffuse law, no: even an oracle choosing the best randomized mixture of six complete baseline procedures still misses at least **0.0998 / 0.0363** joint TV. This is an existence result on specified synthetic laws; neither CALM fidelity, an efficiency win for an exact method at this cap, nor a lower bound on *all* approximations follows from it.

| True label law | Best of six, TV lower bound at 65,536 / 131,072 | Oracle mixture of six, TV lower bound at 65,536 / 131,072 |
|---|---:|---:|
| 65,536 labels, equal-mass tail | .1345 / .0659 | **.0998 / .0363** |
| 65,536 labels, heterogeneous tail | .0447 / .0105 | **.0116 / .0000** |
| 4,096 labels, equal-mass tail | .0000 / .0000 | .0000 / .0000 |
| 64 labels, dense and uniform negative controls | .0000 / .0000 | .0000 / .0000 |

A zero lower bound is failure to separate on this projection, not evidence of zero joint error. The single-arm column uses the maximum of the two nested-event lower bounds (conservative); the oracle column uses all three bins. All reported lower bounds hold simultaneously with 95% Monte Carlo coverage for this fixed roster/procedure. See [individual results](../../result/confirm_joint_tail.json) and [oracle mixtures](../../result/confirm_mixture_floor.json).

## What was tested

* Each model has 32 head labels. Except for the uniform control, the evaluator sets the *true* powered total tail mass to .10 at alpha=2.75. Equal-tail runs vary K while holding this mass constant. In the heterogeneous negative control, one eighth of tail labels are 6x heavier than the remainder. The sampler sees no probabilities, tail flags, or reference draws; tie-breaking for the new comparator uses independent randomization. The evaluator declares the top-32 band, with a fixed choice of 32 in the uniform control.
* Each trial uses four independent banks of n/4 multinomial draws from the actual p (no histogram taken as the model). These four banks are the entire paid n draws and are shared across *competing test arms*. Conditional on its bank, each unsplit approximation returns 128 independent weighted draws; split4 returns 32 from each subpool. Physical decoder calls/invalid model rows and wall time are **not** modeled in this CPU experiment.
* Baselines: empirical power, the native factorial correction, delete-one jackknife, the paid singleton switch, factorial split4 (four disjoint banks), and a stronger structural alternative. The last arm finds 32 candidate heads in the first half, estimates their probabilities and Chao1 tail support in the second half, and samples the remaining tail empirically; no true K, head labels or tail mass are supplied. The non-homogeneous tail breaks its pooling assumption. The factorial/jackknife formulas are checked against the deployed [kernel](../gpu/xl80-v2/kernel.py).
* Two fixed tail-count tests: at least ceil(M times true target tail mass), and one count above the target 90th percentile. The true count is binomial. For each sampled bank the conditional test probabilities are computed analytically (polynomial convolution of the four binomials for split4); the unconditional law averages these probabilities **before** measuring discrepancies. It is not an average of conditional TVs.
* Uncertainty: 4,096 independent trials per source–budget; 5 sources × 2 budgets × 6 arms × 2 tests = 120 simultaneous intervals. For each bounded conditional probability, intersect two-sided Hoeffding and [Maurer–Pontil empirical Bernstein, Theorem 4](https://arxiv.org/html/0907.3740), splitting alpha between the two bounds, both signs and all tested endpoints. This conditions on the fixed spectra, not a population of language tasks. An earlier 128-replicate engineering pilot on four spectra is not pooled into the confirmation. Different worker counts keep logical RNG shards deterministic.
* Oracle mixtures: a fixed but arbitrary mixture weight vector for *each source and budget*; the selector chooses one whole-group algorithm before seeing this bank. The listed data-dependent paid switch is itself one of the laws. No lower bound is claimed for unrestricted switches or mixtures at the level of individual labels. For thresholds k1<k2, if d1,d2 are signed event-probability gaps then projected TV is (|d1|+|d1−d2|+|d2|)/2. Minimize this over all mixture weights and all event gaps in their simultaneous confidence bands, in the direction most favorable to the comparator. Any positive minimum lower-bounds full unconditional M-output TV. A native solver can be certified to beat this class on the *same* source only if its measured unconditional error upper bound (e.g. via its exact-failure coupling) is below that lower bound.

## Reproduce

From the repository root; standard NumPy + SciPy, no downloads, weights, or GPU:

```sh
python3 -W error assistant_workspace/codex_workspace/script/cpu/joint_tail.py --workers 2 --reps 4096 --seed 32510947 --out /tmp/confirm_joint_tail.json
python3 assistant_workspace/codex_workspace/script/cpu/mixture_floor.py /tmp/confirm_joint_tail.json --out /tmp/confirm_mixture_floor.json
(cd assistant_workspace/codex_workspace/script/cpu && python3 -m unittest -v test_joint_tail test_mixture_floor)
```

Air measured **63.1 s** with two CPU workers for the locked confirmation. The independent 32,768-trial G4 confirmation (36 workers, seed 725119) completed in 40.575 s: [raw summary](../../result/known-tail-g4.json), [fixed-mixture bounds](../../result/known-tail-g4-mixture.json). Changing only workers should preserve estimates (not bytewise JSON: it includes runtime).
