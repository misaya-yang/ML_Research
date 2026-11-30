# The resolution law of test-time steering

## Abstract

Reusing a generated prefix saves work. When success probabilities vary across prefix states, two continuations from the same state fail together more often than two fresh trajectories. The probability of eventual success at an intermediate state connects these effects. Its within-problem variance, normalized by terminal outcome variance, traces how much the trajectory has disclosed at each fraction of expected compute. For a pair of continuations, that variance and the fresh success rate give the exact break-even condition under matched expected cost. Larger branches require higher moments. Early coupling has a covariance bound whose attainability depends on the joint sampler.
On the same 1024 CIFAR diffusion roots, the signed-area classification was above the compute diagonal for luminance and below it for red–green variability. Changing from luminance to red–green variability shifted the signed area by -0.24302 (paired 95% interval [-0.36854, -0.10793]). [Paired event comparison](../../results/local_runs/resolution_law_20261128/analysis/atlas/paired_condition_contrasts.json)
After the fixed precision extension, 2 of 8 identifiable profiles met the signed-area precision criterion, against a preregistered requirement of 6. G1 returned **KILL_ATLAS**. [Final G1 calculation](../../results/local_runs/resolution_law_20261128/analysis/gates/G1.json)
The resulting measurement study locates a within-generator reversal and specifies the precision needed before a cross-task policy prediction can be tested.

## Scientific argument

### When does a shared prefix pay for itself?

Fix a problem, a sampler, a cap and a terminal event. Two suffixes sampled independently given the common state buy another chance at success without paying again for the prefix. Dependence enters through the variance of the conditional success probability. For checked failure, the cost comparison also depends on the expected remaining length of a newly sampled suffix selected by failure. This gives a concrete role to the compute diagonal and an exact finite-success correction for pair branching. [Identities and counterexamples](../../theory/proofs/resolution_law.md)

### Does a sampler have a single resolution regime?

The strongest controlled comparison changes the event on the same CIFAR paths. The weights, noise, diffusion horizon and network-evaluation cost all agree across the two measurements. The sign reversal makes the terminal event part of the definition of a regime. Each event also has a different prevalence, so the paired experiment identifies their joint change.

### Which interventions require information beyond a variance curve?

A larger sibling group depends on the probability that every conditional continuation fails. Early coupling depends on the covariance of the two frontier values. Selection depends on their upper tail, the number of suffixes that can be purchased, and whether the selection rule may replicate a state. Contrasting these quantities explains how two problems with the same pooled profile can favor different policies. Retain the per-problem moments and costs until the final aggregation.

### When can a measured profile support a decision?

Nest independently seeded suffixes at causal stopping times and count an already terminated trace as absorbed. Estimate a shared-prefix success pair and an independent success pair separately. Their difference estimates resolved variance. A finite bank can reverse their order, and a degenerate terminal outcome can make normalization undefined. The atlas shows the full signed estimates and uncertainty. Its precision rule determines when a cell can support the next prediction test.

## Figures

- Resolution curves. Each live panel shows the measured curve against the compute diagonal. The archive panels use reasoning characters and are explicitly descriptive. [Figure](../../results/local_runs/resolution_law_20261128/analysis/figures/atlas_dev.png)
- Precision of the regime assignments. The original and combined intervals make visible which additional cohorts changed precision and which comparisons remain unidentified. [Figure](../../results/local_runs/resolution_law_20261128/analysis/figures/atlas_precision.png)
- What regeneration inherits. Paired archive contrasts distinguish repeating the original wrong answer from reaching a correct one. [Figure](../../results/local_runs/resolution_law_20261128/analysis/figures/archive_prefix_consistency.png)

## Related work

**Resolution, restart and splitting.** Murphy’s resolution term and Tjur’s discrimination coefficient already quantify variation in calibrated event probabilities. Classical splitting and nested conditional Monte Carlo allocate work between a common prefix and independent continuations to control estimation error. Here the comparison concerns the chance of at least one verified success at a matched expected generation cost. Bulut’s matched-token restart curves provide a direct language baseline. The conditional cost after a checked failure enters the present identity. [Murphy](https://journals.ametsoc.org/view/journals/apme/12/4/1520-0450_1973_012_0595_anvpot_2_0_co_2.xml) · [Tjur](https://doi.org/10.1198/tast.2009.08210) · [Glasserman et al.](https://pubsonline.informs.org/doi/10.1287/opre.47.4.585) · [Dickmann and Schweizer](https://arxiv.org/abs/1402.0243) · [Bulut](https://arxiv.org/html/2609.03436v1)

**Language interventions.** Thought Anchors and Thought Branches use regenerated continuations to localize consequential reasoning steps or study their conditional outcome distributions. Cinquin et al. compare process-reward tree search with terminal-score best-of-N on mathematical reasoning. QuasiMoTTo constructs coordinated samples with the correct marginal distribution and evaluates coverage on short symbolic outputs. These comparisons motivate the separate treatment of resampling, scored search and marginal-preserving coupling. [Thought Anchors](https://arxiv.org/html/2506.19143v4) · [Thought Branches](https://arxiv.org/html/2510.27484v2) · [Cinquin et al.](https://arxiv.org/html/2510.20272v1) · [QuasiMoTTo](https://arxiv.org/html/2607.01179v1)

**Likelihood sharpening.** Sequence-level power sampling changes the target distribution. Suffix Metropolis–Hastings, future-aware proposal correction, particle resampling and query-dependent sharpening are distinct implementations. Evaluations of their finite-compute accuracy have separated target fidelity, correct-answer mass and majority-vote performance. The continuation values used here refer to the original conditional sampler and a stated terminal success event. [Karan and Du](https://arxiv.org/html/2510.14901v1) · [Ji et al.](https://arxiv.org/html/2601.21590v2) · [Power-SMC](https://arxiv.org/html/2602.10273v3) · [Xiao et al.](https://arxiv.org/html/2610.08563v1) · [Malkani Talwar et al.](https://arxiv.org/html/2610.13653v1) · [Yang et al.](https://arxiv.org/html/2608.14420v1)

**Selection and diffusion.** DireSMC studies rare-event probability estimation. PATHS examines how tempering at initialization changes exploration. VASR allocates offspring to reduce estimator variance, Strasman et al. analyze approximation to a conditional target, and interacting particle guidance uses transport to steer a generative prior. A matched-budget any-hit comparison has to retain both the number of purchased particles and their dependence after selection. [DireSMC](https://arxiv.org/html/2610.08652v2) · [PATHS](https://arxiv.org/html/2605.30991v1) · [VASR](https://arxiv.org/html/2604.06779v2) · [Strasman et al.](https://arxiv.org/html/2607.04780v2) · [Interacting particle guidance](https://arxiv.org/html/2609.37227v1)

Existing prefix-guided selection and FK steering already rank intermediate states or resample using terminal-reward proxies. The committor also supplies a classical rare-event ranking score. The derivations here specify which upper-tail quantity controls a single selection step, how replication changes the oracle and when a multistage bound can be informative. [PreG](https://arxiv.org/html/2611.14965v2) · [Thought Pruning](https://arxiv.org/html/2610.31667v1) · [FK steering](https://arxiv.org/html/2501.06848v5) · [Lucente et al.](https://arxiv.org/abs/2110.05050)

The bibliographic register records the checked versions, relevant passages and confirmed conference or workshop records. [Verified source register](../../results/local_runs/resolution_law_20261128/reviews/prior_art/occupied_sources.json)
