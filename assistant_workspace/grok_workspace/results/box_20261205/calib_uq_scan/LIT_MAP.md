# LIT_MAP — LLM / generative-model calibration & UQ, as it touches exact (power) sampling
Compiled 2026-12-05 ~10:30 EST by web search/fetch. Every entry was opened (abstract or full text) unless marked [search-only]. Venue is stated only when the venue page/proceedings was seen. "Sampler" = what the paper draws its samples from.

## A. Semantic entropy family (sample -> cluster -> entropy)
| Paper | Core claim | Sampler assumed | Known weaknesses |
|---|---|---|---|
| Kuhn, Gal, Farquhar, *Semantic Uncertainty* (ICLR 2023) https://arxiv.org/abs/2302.09664 | Entropy over meaning clusters (bidirectional NLI) predicts QA errors better than token entropy. | Multinomial sampling; temperature sweep, best AUROC at T=0.5; top-p/top-k "left to future work" (their §6.2/App. A.3). | Sampler hyper-parameters change AUROC materially (their Fig. 3b); T=1.0 baseline of prior work "significantly weaker". |
| Farquhar et al., *Detecting hallucinations… semantic entropy* (Nature 2024) https://www.nature.com/articles/s41586-024-07421-0 | SE detects "confabulations"; improves QA accuracy via abstention. | 10 samples at T=1 with **top-p 0.9 and top-k 50**; separate T=0.1 "best" answer for correctness. | Fails on systematic (consistent) errors; correctness and uncertainty come from two different samplers. |
| Nikitin, Kossen, Gal, Marttinen, *Kernel Language Entropy* (NeurIPS 2024) https://doi.org/10.52202/079017-0283 | von Neumann entropy of a semantic-similarity kernel; generalises SE. | 10 answers, top-k 50 + top-p 0.9 at T=1 (same as Nature). | Same truncated sampler; kernel choice. |
| Kossen et al., *Semantic Entropy Probes* (arXiv 2406.15927) https://arxiv.org/abs/2406.15927 | Linear probe on hidden states predicts SE from one generation. | Labels = SE from sampled sets. | Inherits any bias of the SE labels; white-box only. |
| Park & Cho, *Diversity-steered sampling* (NeurIPS 2025) https://proceedings.neurips.cc/paper_files/paper/2025/file/2e49934cac6cb8604b0c67cfa0828718-Paper-Conference.pdf | Steer decoding away from semantically redundant outputs, **debias with importance weights** + control variates; AR and masked diffusion. | Deliberately non-p proposal, IS-corrected back to p. | IS correction needs proposal/target likelihoods; variance; NLI on prefixes. Closest prior art to "sampler choice biases UQ and must be corrected". |
| Lamb, Ivanova, Torr, Rudner, *Token-level temperature scaling for semantic UQ* (arXiv 2604.07172) https://arxiv.org/abs/2604.07172 | Fixed-temperature heuristics give miscalibrated semantic confidence; optimising one scalar token temperature improves both calibration (ACE) and AUROC; beats Platt/ATS. Calibration saturates ~10 samples. | Token-level temperature τ fitted on calibration set (Llama-3.1-8B-I, Ministral-8B, Qwen-2.5-7B-I; TriviaQA/NQ/SQuAD). | Only token-level temperature family; **does not consider sequence- or answer-level power p^α** (we grepped the text). |
| Kunitomo-Jacquin et al., *Unobserved sequences in sample-based UQ* (arXiv 2510.04439) https://arxiv.org/abs/2510.04439 | Probability mass of unobserved sequences matters for entropy-based UQ; recommend integrating it. | Plain sampling, white-box probabilities. | Short position paper. |
| *Estimating Semantic Alphabet Size* (arXiv 2509.14478) https://arxiv.org/abs/2509.14478 [search-only] | Plugin SE biased low at small n; coverage-adjusted (Chao–Shen-style) correction. | Plain sampling. | — |
| *Hallucination Detection on a Budget: Bayesian SE* (arXiv 2504.03579) https://arxiv.org/abs/2504.03579 [search-only] | Bayesian SE posterior; adaptive stopping by variance. | Plain sampling. | — |
| Pan et al., *SHADE / Mind the Unseen Mass* (arXiv 2604.19162) https://arxiv.org/abs/2604.19162 | Good–Turing coverage + graph heat-kernel to estimate semantic alphabet at small n, black-box. | Plain sampling. | Heuristic fusion. |
| Yu & Liu, *Rarity determines minimax rates of SE from weak pairwise judgments* (arXiv 2610.17971) https://arxiv.org/abs/2610.17971 | Minimax rates of SE estimation with a noisy pairwise judge are governed by how many meanings are rare. | i.i.d. samples assumed. | Theory only; known channel. **Shows the "small-n SE estimation theory" niche is already being mined.** |
| *The Anatomy of Uncertainty in LLMs* (arXiv 2603.24967) https://arxiv.org/abs/2603.24967 | Decompose input / knowledge / decoding uncertainty; stochastic decoders reveal uncertainty better than greedy/beam. | Compares greedy, beam, T=0.7, top-k 50, top-p 0.9 (N=5). | Very small N; no exact-sampler reference. |
| CoCoA (NeurIPS 2025) https://proceedings.neurips.cc/paper_files/paper/2025/file/98d2006bf15f00e2ff293dfba4acb8b2-Paper-Conference.pdf [search-only] ; Inv-Entropy (NeurIPS 2025) https://proceedings.neurips.cc/paper_files/paper/2025/file/9afca5107064eb89546fabb4abc379a7-Paper-Conference.pdf [search-only] | Confidence+consistency (MBR) ; input-space inverse entropy. | Sampling. | — |

## B. Conformal prediction for LMs
| Paper | Core claim | Sampler | Weaknesses |
|---|---|---|---|
| Quach et al., *Conformal Language Modeling* (ICLR 2024) https://arxiv.org/abs/2306.10193 | Calibrate a sampling **stopping rule** + rejection rule (LTT) so the set contains an admissible answer w.p. ≥1−ε. | Any LM API sampler; toy analysis assumes i.i.d. draws (geometric); authors note samples "are not independent" in practice. | Marginal guarantee only; finite k_max limits achievable ε. |
| Mohri & Hashimoto, *Conformal factuality* (ICML 2024) https://proceedings.mlr.press/v235/mohri24a.html | Back-off sub-claims until correct w.p. ≥1−α. | Black-box; claim scores may use self-consistency over samples. | Marginal; score quality. |
| Cherian, Gibbs, Candès (NeurIPS 2024) https://arxiv.org/abs/2406.09714 | Conditional boosting + level-adaptive conformal for claim filtering. | Same. | — |
| TRON (ICLR 2025) https://proceedings.iclr.cc/paper_files/paper/2025/file/a1722a6bd1023c026a3d6a570fb3af75-Paper-Conference.pdf | Two-step risk control for MLLMs: sampling-count score + self-consistency nonconformity. | Sampling. | — |
| SAFER (arXiv 2510.10193) https://arxiv.org/abs/2510.10193 | Calibrate sampling budget (Clopper–Pearson) then conformal filtering; abstain if cap insufficient. | Sampling, i.i.d. per instance. | — |
| GPS (arXiv 2503.10512) https://arxiv.org/abs/2503.10512 | Conformal regression over the **minimum number of samples** needed for an admissible output. | i.i.d. black-box sampling. | Relies on the law of the first-success time ⇒ sensitive to non-i.i.d. samplers. |
| Ravfogel et al., *Conformal Nucleus Sampling* (ACL Findings 2023) https://aclanthology.org/2023.findings-acl.3.pdf | top-p mass does not match calibrated coverage; conformalise the threshold. | top-p. | Token level. |

**Structural point (adversarial):** split-conformal validity holds for *any fixed* sampling pipeline applied identically at calibration and test time. So "inexact sampler ⇒ coverage breaks" is false in general; inexactness matters only (i) under calibration→deployment sampler shift, (ii) when the score/stopping law relies on i.i.d. structure (CLM toy rule, GPS), (iii) for efficiency (set size / samples).

## C. Self-consistency, sample-based vs verbalized confidence
| Paper | Core claim | Sampler | Weaknesses |
|---|---|---|---|
| Wang et al., *Self-Consistency* (ICLR 2023) https://arxiv.org/abs/2203.11171 | Majority vote over CoT samples. | Temperature sampling. | — |
| Xiong et al., *Can LLMs Express Their Uncertainty?* (ICLR 2024) https://arxiv.org/abs/2306.13063 | Verbalized confidence is overconfident; consistency over 5 samples improves ECE/AUROC. | Sampling. | — |
| Lyu et al., *Calibrating LLMs with Sample Consistency* (arXiv 2402.13904) https://arxiv.org/abs/2402.13904 | Consistency-based confidence beats post-hoc baselines; gains saturate ~15–20 samples. | Sampling. | — |
| Lin, Trivedi, Sun, *Generating with Confidence* (TMLR 2024) https://arxiv.org/abs/2305.19187 | Black-box UQ from pairwise similarity graphs (degree, eigenvalues). | Sampling. | Pairwise agreement = collision-probability (Rényi-2) estimator in disguise. |
| ESC, *Early-stopping self-consistency* (ICLR 2024) https://iclr.cc/virtual/2024/poster/17848 ; Adaptive-Consistency (arXiv 2305.11860) https://arxiv.org/abs/2305.11860 | Stop sampling when window unanimous / Dirichlet posterior confident. | i.i.d. sampling. | Heuristic stopping; no exactness. |
| Ota et al., *CITE: Anytime-valid inference in LLM self-consistency* (arXiv 2605.05873) https://arxiv.org/abs/2605.05873 | Anytime-valid certification that a target answer is the unique mode (e-processes, intersection-union); label-set-free stopping rate with **matching minimax lower bounds**. | i.i.d. sampling. | Certifies the mode, not correctness. |
| *Certified Self-Consistency* (MMC) (arXiv 2510.17472) https://arxiv.org/abs/2510.17472 | Martingale majority certificate: leader vs runner-up e-process tests, Ville's inequality. | i.i.d. sampling. | Mode, not correctness. |
| Agbeyegbe & Agbeyegbe, *Sequential Stopping Rules for LLM Reasoning* (arXiv 2612.04034) https://arxiv.org/abs/2612.04034 | Beta-mixture and betting e-processes for SC certification; LIL-rate optimal. | i.i.d. ±1 votes. | Small GSM8K test (60 problems). |
| RLCR, *Beyond Binary Rewards* (arXiv 2507.16806) https://arxiv.org/abs/2507.16806 | RL with Brier term restores verbalized calibration (HotPotQA ECE 0.37→0.03). | n/a (verbalized). | Needs training. |

## D. Power / sharpening (the area we already work in)
| Paper | Core claim | Sampler | Weaknesses |
|---|---|---|---|
| Karan & Du, *Reasoning with Sampling* (ICLR 2026; arXiv 2510.14901) https://arxiv.org/abs/2510.14901 | Sequence-level p^α (α=4) via MH matches RL reasoning gains; p^α ≠ token temperature. | Approximate MH, block-wise. | Cost; convergence unproven. |
| Ji et al., *Scalable Power Sampling* (ICML 2026, PMLR v306) https://proceedings.mlr.press/v306/ji26j.html | Rollout-based future-value estimate + jackknife; no MCMC; ~10× faster. | Approximate. | Approximation bias. |
| Talwar, Nemeth, Moss, *A Critical Look at Power Sampling* (arXiv 2610.13653) https://arxiv.org/abs/2610.13653 | MCMC/SMC power samplers do **not** converge to π_α at realistic budgets; gains reproduced by Best-of-N; even a faithful fine-tuned π_α gives noisy gains. | Approximate + fine-tuned. | **Direct evidence that "exactness for reasoning accuracy" is a weak selling point.** |
| Yang, Sun, Ma, *More Correct Mass, Worse Answers* (arXiv 2608.14420) https://arxiv.org/abs/2608.14420 | Power sampling raises correct mass but hurts self-consistency by up to 18.5 pp (dose and coverage mismatch); fix = deformation-controlled sharpening. | Approximate. | — |
| Arzhantsev, Sakhi, Chopin, *Self-Consistency via Marginal Sharpening* (arXiv 2605.28142) https://arxiv.org/abs/2605.28142 | Target the **sharpened answer marginal** m(a)^α instead of sequences; integer-K multi-trace representation; approximate parallel decoder; lists "better samplers for the sharpened answer marginal" as future work. | Approximate (drops normaliser). | Integer K only for the representation; approximate. |
| Wang et al., *Decoupled Marginal Sharpening* (arXiv 2610.20483) https://arxiv.org/abs/2610.20483 | Separate exponents for reasoning path vs answer marginal; annealed SMC. | Approximate SMC. | Path collapse mitigated, not eliminated. |
| Huang et al., *Sharpening mechanism* (ICLR 2025 Oral) https://iclr.cc/virtual/2025/oral/31831 | Formal theory of self-improvement as sharpening; SFT vs RLHF sample complexity. | n/a. | — |
| *Sample Where You Struggle* (arXiv 2606.09926) https://arxiv.org/abs/2606.09926 [search-only]; *Power Distribution Bridges Sampling, Self-Reward RL, Self-Distillation* (arXiv 2605.04542) https://arxiv.org/abs/2605.04542 [search-only] | Entropy-guided power sampling; power target ↔ RL/self-distillation. | Approximate. | — |

## E. Calibration ↔ hallucination theory
| Kalai & Vempala, *Calibrated LMs Must Hallucinate* (STOC 2024) https://arxiv.org/abs/2311.14648 | A calibrated LM hallucinates arbitrary facts at ≈ the singleton (Good–Turing) rate. | Model distribution itself (α=1). | Statistical lower bound; arbitrary facts only. |
| Kalai et al., *Why Language Models Hallucinate* (arXiv 2509.04664) https://arxiv.org/abs/2509.04664 | Pretraining stats + guess-rewarding evals sustain hallucination. | — | — |
| PNAS *Hallucination, monofacts, and miscalibration* https://www.pnas.org/doi/10.1073/pnas.2533582123 [search-only; page blocked by bot check] | Search snippet: deliberate miscalibration/upweighting can reduce hallucination. | — | Not opened; do not cite in a paper until read. |

## F. Diffusion / continuous generative calibration (far from our tools)
- Jazbec et al., *Generative Uncertainty in Diffusion Models* (UAI 2025, PMLR v286) https://proceedings.mlr.press/v286/jazbec25a.html — post-hoc Bayesian (Laplace) score of sample quality.
- *Multivariate Latent Recalibration for Conditional Normalizing Flows* (NeurIPS 2025) https://proceedings.neurips.cc/paper_files/paper/2025/file/079923016ab82f373c0a4a080b2f3ee6-Paper-Conference.pdf [search-only]
- *Image Super-Resolution with Guarantees via Conformalized Generative Models* (NeurIPS 2025) https://proceedings.neurips.cc/paper_files/paper/2025/file/c37b07a300a2b7acb1e6d59363617a41-Paper-Conference.pdf [search-only]
Verdict: our sampler (categorical, label-equality, Bernoulli factory) has no natural foothold in continuous diffusion UQ within 6 weeks. Masked-diffusion LMs (Park & Cho) are the only bridge.

## What nobody (that we found) does
1. Exact sampling from the **answer-level / semantic-level** power target m(a)^α for real α, from black-box samples only, with a cost guarantee. (Marginal-sharpening papers are approximate; integer-K only.)
2. Treat α as a **semantic-level temperature** and ask whether the same α gives both higher accuracy and calibrated confidence (Lamb et al. do token-level τ only).
3. Quantify how much approximate power samplers (MH/SMC/marginal-sharpening decoders) distort sample-based UQ (vote share, SE) relative to the exact target, using a joint law over k samples.
