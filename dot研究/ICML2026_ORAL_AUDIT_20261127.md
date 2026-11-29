# ICML 2026 Oral Audit — Low-Compute Open Problems for ICML 2027
Generated 2026-11-27 (America/New_York) on the box only. No M4, no Kaggle GPU, no git operations.
Raw data: `/workspace/icml_audit/icml2026_orals/`. Catalog: `orals_catalog.json`. Novelty-search dumps: `novelty/*.json`.

## 0. Data provenance and what failed (read this first)
- **Official oral list: icml.cc virtual-site data** `https://icml.cc/static/virtual/data/icml-2026-orals-posters.json` (saved as `op.json`; 6,797 events). It has **169 events with `eventtype=Oral`**. 168 of them sit in the 42 oral sessions ("Oral 1A" to "Oral 6G", **4 papers per session**). The 169th is a workshop container ("Failure Modes in Agentic AI…") and is excluded. **Total: 168 ICML 2026 Orals** (159 main-track + 9 position-track). All 168 are marked `Accept (spotlight)` in the icml.cc data, and each links to an OpenReview forum id.
- **Second source: PMLR v306** (`https://proceedings.mlr.press/v306/`, published 29 Sep 2026, 6,552 papers). **165/168 oral titles match exactly after normalization.** The other 3 are title-formatting mismatches (two position papers with quotes/punctuation, plus "A Random Matrix Perspective on the Consistency of Diffusion Models"). PMLR does not mark which papers are orals, so the oral label comes only from icml.cc.
- **OpenReview API v2 (and v1, the forum pages and PDFs) returned 403 `ChallengeRequiredError`**, a browser-verification widget, for every `notes` query, including `content.venue=ICML 2026 Oral` and `forum=`. Only the `groups` endpoint worked. It shows `accept_decision_options = ["Accept (oral)", "Accept (spotlight)", "Accept (regular)"]`. I did **not** bypass the challenge. ⇒ **No OpenReview reviews, meta-reviews or scores could be fetched.** `review_scores` and `tldr` are `null` throughout. Every gap below is backed by **verbatim paper text**, not reviewer quotes.
- **Full text:** arXiv title search matched **139/168** (5 by fuzzy match >0.88, noted in `arxiv_matches.json`). arXiv PDFs were downloaded for all 139, plus **26 PMLR PDFs** for orals not on arXiv ⇒ **165/168 orals have full text** in `txt/`.
- **Compute tier** is my estimate from the abstract, refined from the PDF for the papers I read closely. It is not an official label.

## 1. Landscape (quantitative)
- **168 Orals**: 42 sessions × 4. 9 are position papers.
- **Open source:** **66/168 (39.3%)** have ≥1 GitHub repo verified HTTP 200 (`github_urls`). Sources: abstract URLs (24 orals), arXiv comments, PDF body near "code available"-type phrases, plus 3 added by hand from WebSearch. Treat this as a **lower bound**: pdftotext breaks URLs across lines, and 3 extracted URLs returned 404.
- **Compute tiers:** L0 = **42** (25%), L1 = **79** (47%), L2 = **47** (28%). Repo rate by tier: L0 10/42, L1 40/79, L2 16/47.

| Area | Orals | L0 | L1 | L2 | Verified repo |
|---|---|---|---|---|---|
| Theory / Optimization / Statistics / Game theory | 37 | 29 | 8 | 0 | 11 |
| LLM reasoning / training / inference / agents | 17 | 0 | 4 | 13 | 7 |
| Evaluation / benchmarks / data | 15 | 2 | 10 | 3 | 6 |
| AI for Science | 15 | 0 | 11 | 4 | 4 |
| Vision / multimodal | 14 | 0 | 6 | 8 | 6 |
| RL (non-LLM) / control / robotics | 13 | 1 | 7 | 5 | 2 |
| Alignment / safety / privacy | 13 | 0 | 10 | 3 | 8 |
| Architecture / representation / interpretability | 12 | 0 | 9 | 3 | 6 |
| Diffusion / sampling / generative | 10 | 0 | 6 | 4 | 6 |
| Systems / efficiency | 10 | 1 | 5 | 4 | 5 |
| Position papers | 9 | 9 | 0 | 0 | 0 |
| Graph / federated | 3 | 0 | 3 | 0 | 1 |

**Takeaway:** 121/168 orals (72%) are L0/L1. LLM reasoning/RL orals are 13/17 L2, so heavy compute is the norm there. The low-compute route to an oral is mostly theory, sampling and measurement science.

### Most instructive low-compute orals (all read in full text; links verified)
| # | Oral (session) | Tier | arXiv | OpenReview | Verified repo |
|---|---|---|---|---|---|
| 1 | How Many Different Outputs Can a Transformer Generate? (2G) | L1 | [2605.22223](https://arxiv.org/abs/2605.22223) | [forum](https://openreview.net/forum?id=x4xOtzoYa6) | https://github.com/mario-michelessa/transformers_accessibility |
| 2 | Rare Event Analysis of Large Language Models (5D) | L1 | [2602.06791](https://arxiv.org/abs/2602.06791) | [forum](https://openreview.net/forum?id=2RJN5vDHG0) | https://github.com/MLiS-Research/rea_of_llms_supplementary_code |
| 3 | To Grok Grokking: Provable Grokking in Ridge Regression (4F) | L0 | [2601.19791](https://arxiv.org/abs/2601.19791) | [forum](https://openreview.net/forum?id=5nNNVY8NW4) | https://github.com/raymondmyxu/to-grok-grokking |
| 4 | High-accuracy and dimension-free sampling with diffusions (3A) | L0 | [2601.10708](https://arxiv.org/abs/2601.10708) | [forum](https://openreview.net/forum?id=YA9jB86LDw) | — |
| 5 | High-Accuracy Sampling for Diffusion Models and Log-Concave Distributions (4F) | L0 | [2602.01338](https://arxiv.org/abs/2602.01338) | [forum](https://openreview.net/forum?id=GW3umRqsZZ) | — |
| 6 | Non-Euclidean Gradient Descent Operates at the Edge of Stability (5E) | L1 | [2603.05002](https://arxiv.org/abs/2603.05002) | [forum](https://openreview.net/forum?id=piWlEHb4Db) | — |
| 7 | DiScoFormer: Plug-In Density and Score Estimation with Transformers (1D) | L1 | [2511.05924](https://arxiv.org/abs/2511.05924) | [forum](https://openreview.net/forum?id=gyOWJpP8cQ) | — |
| 8 | Maximum Likelihood Reinforcement Learning (2E) | L1 | [2602.02710](https://arxiv.org/abs/2602.02710) | [forum](https://openreview.net/forum?id=EeuLO2BjFN) | https://github.com/tajwarfahim/maxrl |
| 9 | Compositional Generalization Requires Linear, Orthogonal Representations in Vision Embedding Models (5E) | L1 | [2602.24264](https://arxiv.org/abs/2602.24264) | [forum](https://openreview.net/forum?id=AQZZWVp6XA) | https://github.com/oshapio/necessary-compositionality |
| 10 | Expressivity-Efficiency Tradeoffs for Hybrid Sequence Models (6A) | L1 | [2603.08859](https://arxiv.org/abs/2603.08859) | [forum](https://openreview.net/forum?id=82EJxJzG6r) | — |
| 11 | Equivalence of Context and Parameter Updates in Modern Transformer Blocks (6G) | L0 | [2511.17864](https://arxiv.org/abs/2511.17864) | [forum](https://openreview.net/forum?id=aZ5Di8Ii4X) | — |
| 12 | Which Algorithms Can Graph Neural Networks Learn? (6G) | L0 | [2602.13106](https://arxiv.org/abs/2602.13106) | [forum](https://openreview.net/forum?id=GnmuZIlvxw) | — |
| 13 | Focus and Dilution: The Multi-stage Learning Process of Attention (6G) | L0 | [2605.01199](https://arxiv.org/abs/2605.01199) | [forum](https://openreview.net/forum?id=LF4YsCYfrf) | — |
| 14 | On Minimum Depth and Width of Floating-Point Neural Networks for Representing Floating-Point Functions (2G) | L0 | — | [forum](https://openreview.net/forum?id=8IxY2DUiBi) | — |
| 15 | Chebyshev Policies and the Mountain Car Problem: Reinforcement Learning for Low-Dimensional Control Tasks (2E) | L0 | [2605.22305](https://arxiv.org/abs/2605.22305) | [forum](https://openreview.net/forum?id=aNWIVNjocB) | — |
| 16 | SVRG and Beyond via Posterior Correction (3G) | L1 | [2512.01930](https://arxiv.org/abs/2512.01930) | [forum](https://openreview.net/forum?id=3NQSeJOfkz) | — |
| 17 | DPO Unchained: Your Training Algorithm is Secretly Disentangled in Human Choice Theory (and Its Loss' Convexity is Dispensable) (4F) | L0 | [2507.07855](https://arxiv.org/abs/2507.07855) | [forum](https://openreview.net/forum?id=j4c3i3a5kH) | — |
| 18 | Markov Chain Monte Carlo without Evaluating the Target: an Auxiliary Variable Approach (4G) | L0 | [2406.05242](https://arxiv.org/abs/2406.05242) | [forum](https://openreview.net/forum?id=dDkl5ZcyTl) | https://github.com/ywwes26/Auxiliary-MCMC |
| 19 | Are VLMs Seeing or Just Saying? Uncovering the Illusion of Visual Re-examination (1F) | L1 | [2605.15864](https://arxiv.org/abs/2605.15864) | [forum](https://openreview.net/forum?id=DdU1o2ZvWi) | — |
| 20 | Monitoring Monitorability (2C) | L1 | [2512.18311](https://arxiv.org/abs/2512.18311) | [forum](https://openreview.net/forum?id=b82fgbMVpz) | — |
| 21 | On the Role of Computation in Reinforcement Learning (5C) | L1 | [2602.05999](https://arxiv.org/abs/2602.05999) | [forum](https://openreview.net/forum?id=HKzMnBX5B2) | — |
| 22 | On the Difficulty of Learning a Meta-network for Training Data Selection (5B) | L1 | [2606.00571](https://arxiv.org/abs/2606.00571) | [forum](https://openreview.net/forum?id=RzgNmKi5Hw) | https://github.com/ZILIN003/MTS |
| 23 | On the Convergence Rate of LoRA Gradient Descent (1G) | L0 | [2512.18248](https://arxiv.org/abs/2512.18248) | [forum](https://openreview.net/forum?id=9GRlBVAXq8) | https://github.com/siqiaomu/lora |
| 24 | Joint Learning in the Gaussian Single Index Model (3G) | L0 | [2505.21336](https://arxiv.org/abs/2505.21336) | [forum](https://openreview.net/forum?id=xf1OYJfvqj) | — |
| 25 | Prescriptive Scaling Reveals the Evolution of Language Model Capabilities (6A) | L0 | [2602.15327](https://arxiv.org/abs/2602.15327) | [forum](https://openreview.net/forum?id=IkjsHRpuYY) | — |

## 2. How ICML 2026 Orals actually win (patterns seen in the 168)
1. **A sharp, general characterization of a familiar object, plus small-scale tightness checks.** Examples: "How Many Different Outputs Can a Transformer Generate?" (upper bound, tight to <10× on Pythia/Qwen); "Which Algorithms Can GNNs Learn?"; "Compositional Generalization *Requires* Linear, Orthogonal Representations"; "Non-Euclidean GD Operates at the EoS"; "Equivalence of Context and Parameter Updates". 10 oral titles are questions and 15 use Provable/Optimal/Minimax/Exact/Identifiability/Requires/Limits wording.
2. **Closing a named long-standing gap.** Chebyshev Policies (abstract: "closing a gap after 36 years" on Mountain Car); SVRG via posterior correction ("over a decade"); first end-to-end *provable* grokking.
3. **Exponential improvements in a clean theory metric.** *Two separate* orals reach polylog(1/δ) high-accuracy diffusion sampling (71085, 71132). Neither has experiments; 71132 says implementation is "left for future work".
4. **A surprising negative or empirical finding with a crisp diagnostic.** "Do We Need Adam?" (SGD suffices for RLVR); "The Flexibility Trap"; "VLAs Are Surprisingly Resistant to Forgetting"; "Are VLMs Seeing or Just Saying?" (an image-swap test shows reflection is purely textual).
5. **Measurement science for LLMs.** Memorization capacity, monitorability, rare-event probabilities, TokSuite, prescriptive scaling. A new estimator plus careful error bars counts as a contribution.
Low-compute winners share one structure: **one theorem or identity, one falsifiable prediction, and a 2–4-figure small-model check, often with explicit "Open questions" in the conclusion that the next paper can take.**

## 3. Ranked low-compute open problems (after late-2026 novelty filtering)
Method: verbatim gap from the downloaded PDF → arXiv API search restricted to `submittedDate:[2026-07-01 TO 2026-11-27]` plus WebSearch. **Dropped as scooped or crowded:**
- MaxRL → continuous rewards (71072, p.12 "Generalizing MaxRL to continuous rewards…"): already done by **TailRL arXiv:2609.02987** and doubleAI's **ArgMaxRL**. Also RL2ML arXiv:2605.30154.
- Non-Euclidean EoS → stochastic/momentum (71156, p.11): **arXiv:2609.34915** (stochastic Muon EoS, 22M–1B), **2610.24305** (Muon beyond EoS), **2610.15223** (many edges of stability).

### #1 — Accessibility beyond transformers: do SSMs/hybrids escape the finite-output bound, and is the bound tight from below?
- **Anchor Oral:** *How Many Different Outputs Can a Transformer Generate?* (Oral 2G). OpenReview https://openreview.net/forum?id=x4xOtzoYa6 · arXiv 2605.22223 · code https://github.com/mario-michelessa/transformers_accessibility (HTTP 200). The paper proves every finite-precision transformer can output only finitely many sequences. The maximal accessible length grows linearly in prompt length, and beyond a threshold the accessible fraction decays exponentially. Its slope bound is within 5–10× of soft-prompt "cramming" measurements on Pythia/Qwen/Llama/Gemma (Table 1).
- **Verified gap (verbatim):** p.2: "This may include state-space models such as Mamba … However, the possibility of diverging hidden states (Lu et al., 2026) makes the analysis more challenging, and we leave this direction for future work." p.9: "we leave an empirical evaluation of Theorem 4.10, as well as the derivation of theoretical lower bounds, to future work."
- **Novelty check (Jul–Nov 2026):** arXiv queries on accessible sequences / cramming / SSM finite outputs found no follow-up. Closest: **arXiv:2607.21231 "Progressive Cramming"** (transformers only, empirical, no bound). WebSearch confirms no lower bound or SSM extension. Related oral 71167 (hybrid expressivity, worst-case functions) does not cover accessibility. **Open.**
- **Why it can be an oral and not a patch:** it is an architecture-level *separation-or-universality* question. If unbounded-state SSMs/hybrids provably reach super-linear or unbounded accessible length, that is a new expressivity separation with a clean, testable signature. If they don't (bounded states in practice), a matching Ω(·) lower bound makes the original upper bound tight and turns a 5–10× empirical gap into a theorem. Either outcome follows the winning pattern #1.
- **Compute and 48h kill-gate:** 1×T4 ≤2h, or CPU. Use the authors' soft-prompt cramming code with Pythia-160M vs `state-spaces/mamba-130m-hf` (HF slow path, no custom CUDA kernels needed); random targets n∈{8…256}, prompt length m∈{1,2,4,8}, about 1k Adam steps. Measure n50(m) and hidden-state norms. **Kill** if Mamba's n50/m slope is within 2× of Pythia's, its states stay bounded, *and* no Ω(m) lower-bound construction is drafted within 48h. **Go** if the slope is clearly larger or state norms grow with m, which is the separation story.

### #2 — Rare-event estimation of the RLVR "reasoning boundary": measuring pass probabilities ≪ 1/n
- **Anchor Oral:** *Rare Event Analysis of Large Language Models* (Oral 5D). https://openreview.net/forum?id=2RJN5vDHG0 · arXiv 2602.06791 · code https://github.com/MLiS-Research/rea_of_llms_supplementary_code (HTTP 200). The paper is an end-to-end framework (exponentially tilted proposals, umbrella sampling, MBAR, error analysis) for estimating completion probabilities far below what direct sampling can see, shown on small open-weight LLMs.
- **Verified gap (verbatim, p.9):** "the choice and construction of biasing functions will be a major consideration … particularly important for REA when the properties of interest are sparsely non-zero. In those cases, effective REA requires constructing smoothly varying proxies that correlate well with the property of interest". Verifier correctness (0/1) is exactly such a sparse property.
- **Novelty check:** Late-2026 LLM rare-event work is **crowded on methods but all targets safety/agent failures:** Weighted Ensemble **2610.19202** (internal-representation prefix signals, safety tasks), Iterative Unalignment **2609.24969** (agent risk), Potentials **2610.11399**, SPB loss **2607.18454**. The demand side is open: **2609.09245** proves pass@k for k>n is *not identifiable* from fixed-n counts; **2607.20543** (pass@k inversion, "boundary prompts") and **2609.22547** (crossovers rarely significant) are stuck at n≤256. **No paper found that estimates base vs RLVR per-prompt p(x)≪1/n with a verifier and a smooth proxy.** Open, but method novelty alone will not carry the paper.
- **Why it can win:** it settles the hot "does RLVR shrink the reasoning boundary?" debate with a quantity that 2609.09245 shows count-based evaluation *cannot* identify: per-prompt success probability down to 1e-8, with confidence intervals. The proxy is our existing ARMD answer readout (Phase 1 measured readout-gradient coherence 19.29× path coherence). That reuses today's negative result as a measurement tool instead of a training method.
- **Compute and 48h kill-gate:** 1×T4 ≤2h (Qwen2.5-Math-1.5B, or 0.5B on CPU). (a) Calibration: 10 problems with brute-force p∈[1e-2,5e-2] from 1,024 samples. The tilted/MBAR estimator with the readout proxy must recover p within the 95% CI using ≤10% of the samples. (b) Apply it to 20 problems with 0/1,024 base solves. **Kill** if calibration bias >2× or the CIs on (b) span >3 orders of magnitude.

### #3 — Are light (sub-exponential) score-error tails *necessary* for high-accuracy diffusion sampling, and do real models have them?
- **Anchor Orals:** *High-accuracy and dimension-free sampling with diffusions* (Oral 3A), https://openreview.net/forum?id=YA9jB86LDw, arXiv 2601.10708. *High-Accuracy Sampling for Diffusion Models and Log-Concave Distributions* (Oral 4F), https://openreview.net/forum?id=GW3umRqsZZ, arXiv 2602.01338. Both get polylog(1/δ) steps; neither has code or experiments.
- **Verified gaps (verbatim):** 71085 p.13: "is the assumption that the score errors have sub-exponential tails truly necessary for achieving high-accuracy guarantees for sampling given score access?" 71132 p.12: "we are working toward implementation and experimental evaluation, which will be left for future work."
- **Novelty check:** No diffusion-score necessity result found (Jul–Nov 2026 queries returned only an α-stable SGM paper, **2610.19773**). **Risk:** **arXiv:2602.14342** (Feb 2026) already proves "light-tailed stochastic gradients are necessary for high accuracy" for *log-concave* sampling (Θ(1/δ) under bounded variance). **2604.10857** gives Ω̃(√d) query lower bounds. Reviewers will ask whether the diffusion case is a direct reduction, so the paper must exploit the multi-noise-level structure and add the empirical tail audit.
- **Why it can win:** It turns a theory-only arms race (two orals) into a practical verdict: *does high-accuracy sampling matter for real learned scores?* The deliverable is a necessity theorem plus the first measurement of score-error tails in trained models, using the exact empirical-distribution score on a small training subset as ground truth.
- **Compute and 48h kill-gate:** CPU, plus optional T4 <1h. On 1–10D GMMs with exact scores, inject matched-L2 errors (Gaussian vs Student-t/Pareto) into a corrector-based sampler and DDPM, and measure W2/TV against steps. **Kill** if heavy tails at matched L2 cause no error floor and no poly(1/δ) scaling.

### #4 — Consistency (or provable inconsistency) of "train-once" transformer density/score estimators
- **Anchor Oral:** *DiScoFormer: Plug-In Density and Score Estimation with Transformers* (Oral 1D). https://openreview.net/forum?id=gyOWJpP8cQ · arXiv 2511.05924 · no repo found (WebSearch; Ai2 blog only). The paper proves one attention layer exactly represents the KDE score. Its ~800K-parameter model beats KDE across dimensions and sample sizes (single L40S).
- **Verified gap (verbatim, p.10):** "Unlike KDE with a well-chosen bandwidth, DiScoFormer has no proven asymptotic guarantees; closing this gap is an interesting open question." Also from the Limitations: trained only on GMMs ≤10 modes, so "distributions far from GMMs require retraining".
- **Novelty check:** arXiv (attention ∧ kernel density ∧ consistency/minimax, Jul–Nov 2026): **0 hits**. Closest: **2610.07717** (Wasserstein stability of measure-to-measure transformers, no density consistency). **Open, low crowding**, but a niche audience.
- **Why it can win:** "in-context estimators" are a growing family. A minimax-rate theorem, or a sharp counterexample showing a family-trained estimator is inconsistent off-family, is a clean statistics result that is checkable on CPU.
- **Compute and 48h kill-gate:** CPU / T4 <2h. Retrain a small DiScoFormer on GMMs, evaluate off-family targets (Laplace mixtures, heavy tails) as n grows over 2^8…2^16. **Kill** if both directions turn out to follow trivially from the attention=KDE construction plus standard bandwidth selection, because that would make it incremental.

### #5 (conditional) — Provable grokking under label noise / non-realizable targets
- **Anchor Oral:** *To Grok Grokking: Provable Grokking in Ridge Regression* (Oral 4F). https://openreview.net/forum?id=5nNNVY8NW4 · arXiv 2601.19791 · code https://github.com/raymondmyxu/to-grok-grokking (HTTP 200).
- **Verified gap (verbatim, p.8):** "can we show end-to-end provable grokking results for non-realizable ridge regression? This includes the special case of ridge regression with label noise … choosing an arbitrarily small weight decay parameter in the agnostic learning setting may impede generalization entirely. This suggests that new tools … might be required." The second open question (lazy→rich) is **partly addressed by 2609.26679**.
- **Novelty check:** The field is **crowded** Jul–Nov 2026: 2610.18811 (provable grokking conditions incl. signal strength), 2607.23967 (linear models, heavy-ball), 2609.38453 (noiseless min-norm), 2609.15047 (structured features). No exact label-noise ridge result was found, but 2610.18811 must be read in full before committing.
- **Compute and kill-gate:** CPU/numpy only. Run GD+weight decay with label noise σ∈{0,0.1,0.3}. **Kill** if 2610.18811 already covers noisy targets, or if no delayed-generalization regime with t2∝1/λ survives σ>0.

## 4. Bottom line
- The most defensible low-compute bets are **#1 (accessibility for SSMs + lower bounds)** and **#2 (rare-event estimation of the reasoning boundary)**. #2 directly reuses our ARMD readout and Kaggle pipeline, but needs a strong empirical finding because the rare-event *method* space filled up in Sep–Oct 2026.
- #3 and #4 are pure theory with CPU checks. #5 is only worth it if the 2610.18811 check comes back clean.
- Limitation of this audit: no OpenReview reviews (403 challenge). Compute tiers are estimates. The repo count is a lower bound.
