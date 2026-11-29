## 1. First-principles assessment of audit problems #3, #4, #5 (written before any run)

### #3 — Are light (sub-exponential) score-error tails necessary for high-accuracy diffusion sampling?
- **Core problem.** Two ICML'26 Orals (71085, 71132) reach polylog(1/δ) steps, but only if the score error has sub-exponential tails. Real networks have tails nobody has measured.
- **Success would prove** a necessity theorem (heavy tails at matched L2 force poly(1/δ)) plus a first tail audit of learned scores. That turns a theory arms race into a practical verdict.
- **Failure implies** heavy tails cost nothing at matched L2, so the assumption is an artefact of the proof. That is publishable as a note but is not a strong paper.
- **Real bottleneck?** Only partly. In practice diffusion error is dominated by the *size* of the score error, not by δ-accuracy. High-accuracy samplers are not used in practice.
- **Anti-scoop (re-checked 2026-11-27, arXiv API, Jul–Nov 2026).** No diffusion-specific necessity result was found. But **arXiv:2602.14342** already proves "light-tailed stochastic gradients are necessary for high accuracy" for log-concave sampling (Θ(1/δ) under bounded variance). The diffusion case risks being read as a reduction of that result, and the theorem would have to survive that reading.
- **Decision:** not run tonight. It is not ruled out: the open sub-path is "deterministic (non-stochastic) score error with multi-noise-level structure", which 2602.14342 does not cover.

### #4 — Consistency of train-once transformer density/score estimators (DiScoFormer, Oral 1D)
- **Core problem.** An in-context estimator reads n samples and outputs a score. Does it get better without limit as n grows, the way a statistical estimator should, or does it saturate?
- **First-principles observation.** The DiScoFormer architecture (whitening, no positional encodings, softmax attention, token-wise MLP/LN) is a function of the empirical measure only. It cannot see n. With bounded weights it is W1-continuous (2610.07717). So it converges to a fixed population map T(p), and Theorem 1 shows T(p) ≠ ∇log p uniformly: the worst-case floor is ≍ R·L^{-(s-1)/2}.
- **Success would prove** a clean separation, "in-context estimators must be told n (or grow with n) to be consistent", with a one-line fix (Scott-whitening). It applies to the whole TabPFN-style family.
- **Failure implies** the floor sits beyond practical n for realistic model sizes. The theorem stays true but loses practical relevance. That kills only the "practical floor" sub-path.
- **Real bottleneck?** Yes, for this family. "Does more context keep helping" separates estimators from pattern matchers.
- **Anti-scoop (2026-11-27).** No paper proves (in)consistency of measure-only in-context density or score estimators. The closest papers are 2610.07717 (W1 stability, used as input), 2610.05333 (DiT minimax with resources growing with n, which is consistent with Theorem 1 and must be contrasted), 2608.09348 ICED (empirical, no theory) and 2608.20445 (amortized KDE bandwidth: the learned map is to an explicit h, which is n-aware by construction).
- **Decision: CHOSEN.** It has the cleanest theorem and the cheapest decisive control (same model with vs without an n-channel), and it fits a single ~2h dual-T4 run.

### #5 — Provable grokking under label noise (ridge)
- **Core problem.** Extend end-to-end provable grokking (Oral 4F) to non-realizable or noisy targets.
- **Success would prove** that grokking survives noise, with a plateau length ∝ 1/λ.
- **Failure implies** that label noise destroys the delay: a negative result.
- **Real bottleneck?** No. It is a theory extension inside a crowded micro-area.
- **Anti-scoop (2026-11-27).** **2610.18811** "Statistical Vignettes on the Grokking Phenomenon" derives sharp provable grokking conditions and plateau lengths with signal strength, sample size and weight decay. **2609.15047** shows structured features remove the delay. Others: 2607.23967 and 2609.38453. The noisy-ridge case is not explicitly scooped in the abstracts, but the area is saturated.
- **Decision:** not run. This is lowest priority and is not ruled out.
