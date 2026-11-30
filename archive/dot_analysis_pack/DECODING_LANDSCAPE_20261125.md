# LLM decoding and inference-time sampling: a landscape map, 2024 to late 2026

Prepared 2026-11-25 (America/New_York) to position the ICML 2027 project. This is a local working file and must not be posted anywhere.

## 0. Method, sources and how to read the scores

- **ICLR 2027 corpus on the box.**
  - Paper Copilot snapshot from 2026-11-21: 42,789 submissions with titles, abstracts and ratings.
  - Full-text parquet: 42,344 papers. All of them were regex-scanned.
  - About 1,520 LLM-decoding-related hits; 65 papers explicitly cite *Reasoning with Sampling* (Karan & Du).
  - Current scores and review text for about 70 key papers come from the public acceptodds.com mirror of OpenReview, read 2026-11-25. OpenReview itself returned HTTP 403 to every automated fetch.
- **ICLR 2027 rating scale is 1–4.** Across all reviews in the snapshot: 1 → 21.7k, 2 → 60.6k, 3 → 39.6k, 4 → 3.8k. So:
  - a mean of 3.33 is roughly the top 3% of submissions;
  - a mean of 3.67 is the top ~1% (acceptodds labels these ">99th percentile");
  - 2.33 is the median for this topic.
  - "(+1)" marks a score raised after rebuttal.
- **ICLR 2026 decisions** come from the program file on the box (447 orals). ICLR 2025 reviews and metareviews come from the parquet on the box. ICLR 2026 review text could not be fetched, so any statement about *why* an ICLR 2026 paper became an oral is inferred from the paper, not from reviews.
- **Web verification.** Every paper below was checked to exist through arXiv, PMLR, ACL Anthology, the conference virtual site, or the OpenReview id plus its acceptodds mirror. Items whose venue or status could not be confirmed say **[unverified: …]**.
- **Search hygiene.** Web searches used only public titles and topic keywords. No project ideas, numbers or repo details were sent anywhere.

Link conventions: `arXiv:XXXX` = https://arxiv.org/abs/XXXX; `OR:id` = https://openreview.net/forum?id=id; `AO:n` = https://acceptodds.com/papers/iclr2027-n.

---

## 1. Executive summary

1. **Power sampling is the hottest sub-area, and it is crowded and polarising.** Karan & Du was an ICLR 2026 oral. It has produced at least 30 ICLR 2027 follow-ups:
   - **Acceleration:** PreSTO, RSPS, PPT, SMC variants, PoBS.
   - **Amortisation:** OPPD, Tomihari & Sato.
   - **Skepticism:** A Critical Look, Irony, Closer Look, More Correct Mass, Zenn & Geiping, Mittal et al.

   Most score 2.0–2.67. Only papers with a *clean exact theorem* reach ≥3.33:
   - MH-dominates-SIR: 3.67;
   - collision-scale powering: 3.67;
   - PPT: 3.33, for its truncation-bias diagnosis plus parallel tempering.
2. **The user's exact-acceleration mechanisms are classical.**
   - Exact early rejection of MH (draw the uniform first, stop once a monotone bound proves rejection) is **Solonen et al. 2012**.
   - Factorised delayed acceptance combined with prefetching is **Banterle, Grazian & Robert 2014**.
   - Prefetching is **Brockwell 2006** and **Angelino et al. 2014**.
   - Inside LLM power sampling, **PreSTO** already does exact prefetching (kernel unchanged, 1.7–2.3× median).
   - **RSPS** already states *tokenwise early rejection with one uniform threshold against the running product ∏C_α*, for its rejection-sampling variant.

   A paper whose headline is "exact early rejection for PowerMH" therefore has thin novelty and must win on accounting and theory.
3. **Reviewers in this area consistently punish:**
   - speedups at batch size 1, or speedups counted as model calls or FLOPs without wall-clock (PreSTO, RSPS, SPEAR);
   - exactness claims that do not hold for the deployed implementation: block resets, truncation at EOS, envelope violations (RSPS, OPPD, PPT's critique of Karan & Du, Closer Look);
   - accuracy gains that are really voting or budget confounds;
   - overlap with classical Monte Carlo (Dice Enterprise, arithmetic sampling, report-noisy-max, Gumbel-max).
4. **Reviewers reward:**
   - matching upper and lower bounds in a crisp oracle model;
   - short, general proofs (MH ≥ SIR for every budget and every f-divergence was called "short and insightful");
   - a surprising reframing (RL ≈ sharpening; base models match RL);
   - simple methods with demonstrated adoption (min-p).
5. **Theory competitors for a query lower bound:**
   - Yin et al. 2024: unbiased rejection-based speculative decoding is optimal, with expected rejections equal to the sum of TVs.
   - Speed-of-Light SD bounds: accepted tokens grow ≤ O(log P) in parallel capacity P.
   - Golowich, Moitra & Rohatgi 2026: quadratic query lower bound for sampling with approximate oracles.
   - Botta et al. 2025: query complexity of verifier-assisted generation.
   - Huang et al. 2025: sharpening minimax.
   - Collision-scale powering: Θ(n^{1−1/k}) with matching lower bound.

   No one has a matching lower bound for exact *sequence-level* power sampling, i.e. p^α over whole generations with prefix/token oracles. That is open.
6. **The correlated/coupled sampling line (line H) has active direct competitors.**
   - QuasiMoTTo (arXiv 2607): matches IID pass@k with 25–47% fewer samples; unbiased estimator; upper bound for marginal-preserving samplers.
   - Arithmetic sampling (ICML 2023) and Amballa et al. (ICLR 2025 workshop).
   - Three ICLR 2027 submissions: Designing Coupled Samplers 2.67; Coupled AR Decoding 2.33; Let the Model Choose 3.00.

   Their consistent weaknesses: novelty vs Vilnis/Amballa, no gains on math reasoning, gains vanishing on long chains-of-thought, and float precision limits.

---

## 2. Taxonomy

```
A. Target-changing samplers (what distribution we sample)
   A1 Local truncation/temperature: top-k/p, typical, min-p, top-nσ, p-less, tilted temperature
   A2 Global sharpening p^α (sequence level): Karan&Du MH, Power-SMC, Scalable Power Sampling,
      PoBS, OPPD (distilled), marginal/answer-level sharpening (Arzhantsev; collision powering)
   A3 Reward-tilted / constrained: twisted SMC, SMC control, QAlign, Rollout Roulette, policy composition
B. Exact acceleration of a fixed target (same law, less compute)
   B1 Speculative decoding (draft–verify; single/multi-draft, block/tree verification)
   B2 MCMC acceleration: early rejection, delayed acceptance, prefetching, lazy/firefly evaluation
      -> LLM instances: PreSTO (prefetch), RSPS (rejection + early reject), ASMC (cache-coherent SMC)
   B3 Kernel-level exact sampling (FlashSampling, Gumbel-max fusion)
C. Test-time scaling policies (how many samples, when to stop, how to select)
   C1 BoN / SC / weighted voting; C2 adaptive early stopping (ESC, CGES, SANE, Certified SC, Blend-ASC)
   C3 Tree / beam / backtracking / restart (Stochastic Backtracking, ReTrail, Where-to-Recompute, PreG)
   C4 Correlated / QMC / coupled multi-sample (arithmetic, Amballa, QuasiMoTTo, coupled samplers)
D. Theory
   D1 Lower bounds on decoding/verification queries (Yin; Speed-of-Light; Botta; Golowich-Moitra-Rohatgi;
      Arnon; collision powering; dLLM parallelism separations)
   D2 Why sharpening/RL helps (Huang sharpening; Foster coverage; Yue RL-vs-base; Tomihari & Sato)
   D3 Fidelity vs correctness (Irony; Zenn & Geiping; Mittal; More Correct Mass; Critical Look)
```

---

## 3. Per-paper tables

### 3.1 Power sampling and global sharpening (A2/B2/D3)

| Paper | Idea | Venue / status (ICLR'27 mean, 1–4) | Key result | Link |
|---|---|---|---|---|
| **Reasoning with Sampling** (Karan & Du) | MH over p^α with random-suffix resampling, α=4 | **ICLR 2026 Oral** | Training-free base model matches or beats GRPO on MATH500, HumanEval, GPQA | arXiv:2510.14901; https://iclr.cc/virtual/2026/oral/10009094 |
| **Power-SMC** (Azizi et al.) | SMC on the Feynman–Kac prefix flow; τ=1/α proposal | arXiv 2026-02. **[unverified venue; an author CV lists NeurIPS 2026 under review]** | Matches or beats MH; latency falls from 16–28× to 1.4–3.3× baseline decoding; τ=1/α is the unique zero-variance prefix proposal | arXiv:2602.10273 |
| **Scalable Power Sampling** (Ji et al.) | Token-level p_pow ∝ p^α·ζ, with ζ from MC rollouts and jackknife correction | **ICML 2026** (PMLR v306) | More than 10× lower latency than MCMC; matches GRPO | arXiv:2601.21590; https://proceedings.mlr.press/v306/ji26j.html |
| **PreSTO** | Exact predictive subtree prefetching of MH proposals; kernel unchanged | ICLR'27 **2.33** (3,2,2) | Median 1.71× (PowerMH), 1.91× (EntropyCut), 2.33× (MultiTryMH); 3.9× fewer sequential calls, each about 2.1× longer | arXiv:2610.13171; OR:V8fDfFSXFI; AO:24013 |
| **RSPS**: Exact Power Sampling with Reusable Exploration | Exact adaptive rejection sampling with prefix-tree envelopes; one uniform threshold per attempt; tokenwise early rejection on the running product of C_α | ICLR'27 **2.33** (2,3↑,2) | 27.8–42.3× greedy FLOPs vs 40.9–64.8× for Power-SMC, but latency **not** better than Power-SMC; blockwise variant is exact only per block | OR:YFdKramdAe; AO:40882 (no arXiv found) |
| **EntropyCut**: RwS: Cutting at Decision Points | Resample suffixes at entropy-jump positions instead of uniform cut points | arXiv 2026-05 | Fewer wasted MH proposals | arXiv:2605.30327 |
| **EGPS**: Sample Where You Struggle | Entropy-guided multi-try MH for power sampling | **EMNLP 2026 main** | Large speedups over MH at similar accuracy | arXiv:2606.09926; https://aclanthology.org/2026.emnlp-main.761/ |
| **ASMC**: Cache-Coherent Resampling | SMC power sampling with KV-cache-aware resampling | **ICML 2026** (PMLR v306) | System-level speedups for SMC resampling | https://proceedings.mlr.press/v306/wang26kb.html |
| **PPT**: Explore Broadly, Reason Sharply | Parallel tempering over α; fixed horizon with post-EOS padding | ICLR'27 **3.33** (3,3,4) | Shows a truncation bias in the early-stopped Karan & Du implementation; small models approach the frontier | arXiv:2609.38104; OR:SkFyGhpyIr; AO:45180 |
| **A Critical Look at Power Sampling** | Diagnoses mixing of MH and Power-SMC under practical budgets | ICLR'27 withdrawn (2.00) | Chains do not converge at practical budgets; BoN matches | arXiv:2610.13653; OR:smtz9CPY2l |
| **The Irony of Power Sampling** | Fidelity vs task accuracy; SIR finite-sample analysis | ICLR'27 **3.00** (3,3,3,3↑) | Higher fidelity to p^α can *hurt*, e.g. empty or early-stop responses | OR:3rkw0BZlYN; AO:27897 |
| **A Closer Look at Power Sampling** | Analyses the power distribution itself | ICLR'27 **2.33** | p^α concentrates near beam-search outputs; a reviewer found an envelope violation in App. K.1 | OR:vKE6fzFcrj; AO:50787 |
| **More Correct Mass, Worse Answers** | Why power sampling fails; reweighting fix | ICLR'27 **2.00** | Mass moves to correct-but-unvoted answers | arXiv:2608.14420; OR:z2TIignYIq |
| **Sharpen Without Search (OPPD)** | On-policy distillation of p^α into the model | ICLR'27 **3.00** (all ↑) | One-shot generation close to 64-candidate power sampling; block-reset weights do not match the stated objective | arXiv:2610.06804; OR:jRJJKlciJo; AO:18948 |
| **Power Distribution Bridges Sampling, Self-Reward RL and Self-Distillation** (Tomihari & Sato) | p^α is the optimum of KL-regularised RL with self-reward | **NeurIPS 2026** | Unifies sampling, RL and distillation views | arXiv:2605.04542 |
| **Adaptive Power Sampling** | Per-instance α | ICLR'27 **2.00** | Thm 1 overlaps Tomihari & Sato; no latency report | arXiv:2610.08563; OR:134djIoGkW |
| **Is Sharper Always Better? (ACE)** | Adaptive sharpness | ICLR'27 **2.33** | Voting and budget confounds flagged | OR:Q2rbXKhxBA; AO:28941 |
| **PoBS**: Sequence-Level Power Sampling by Stochastic Beam Search | Stochastic beam search for p^α | ICLR'27 **2.75** (1,3,4,3↑) | Reviewer called Thm 2 incorrect; unfair voting comparison | OR:TSD5fQ0qJP; AO:37893 |
| **Surprising Effectiveness of Unsurprising Sampling** | Minimum-surprisal sampling plus a lower bound | ICLR'27 **2.67** | Lower-bound argument criticised | OR:C2FeOFeSia; AO:48587 |
| **ReSight-SMC** | Two-stage island SMC (multimodal) | ICLR'27 2.33 | — | OR:RHYFQk2vwr |
| **Depth-Entropy Guided Sampling** | Heuristic guided MH | ICLR'27 1.67 | — | OR:DdhbWIufn7 |
| **Rethinking Power Sampling** | Sharpening–loss theory plus marginal rescaling | ICLR'27 withdrawn (1.33) | — | OR:IcVK1gDJUj |
| **Safety after Sharpening** | Certified risk bounds under p^α | ICLR'27 2.00 | — | OR:1kOT1OdO66 |
| **Sharpening Tax in Post-Training** | Measures diversity loss from sharpening | ICLR'27 2.67 | — | OR:bEYxPWtTNk |
| **Annealed Predictor-Corrector Sampling** | Annealing plus MCMC correction for test-time scaling | ICLR'27 2.67 | — | OR:1Qq8yrS6QI |
| **Stochastic Backtracking (SPS / PB-SMC)** | Persistent prefix pool; powered-PRM SMC with replacement | ICLR'27 **3.00** (4↑,2,3) | 36.7–49.4% fewer tokens | arXiv:2605.25143; OR:BYc0nnzEwy |
| **Self-Consistency via Marginal Sharpening** (Arzhantsev et al.) | Sharpen the *answer* marginal | ICLR'27 2.33 | — | arXiv:2605.28142; OR:b7X20dSlMM |
| **Decoupled Marginal Sharpening** | Answer-level sharpening, decoupled from reasoning traces | ICLR'27 2.33 | — | arXiv:2610.20483; OR:cPwTtPFsmw |
| **When are likely answers right?** (Zenn & Geiping) | Sequence probability vs correctness | ICLR'27 1.67 | Likelihood is a weak correctness proxy | arXiv:2606.27359; OR:tQQqUunucD |
| **Beyond Distribution Sharpening** (Mittal et al.) | Task rewards are needed beyond sharpening | arXiv 2026-04 | Sharpening alone is insufficient | arXiv:2604.16259 |
| **Chopthin-Consensus Power Sampling** | Chopthin resampling for power SMC | arXiv 2026-09 | — | arXiv:2609.12243 |
| **Free Lunch Uncertainty** | Uncertainty estimates from the power-sampling normaliser | arXiv 2026-11 | — | arXiv:2611.13414 |
| **MH Dominates Importance Resampling for Policy Composition** | Independence MH vs SIR on the same pool | ICLR'27 **3.67** (4,3↑,4) | For every rollout budget and every convex f-divergence, MH ≤ SIR divergence; proof by priority-sampling / exponential-race coupling; downstream gains tiny | arXiv:2610.03480; OR:d7pIOjGLTu; AO:47052 |
| **Exact Probability Powering from Samples Alone at the Collision Scale** | Collision-map CFTP: exact p_i^k from samples only | ICLR'27 **3.67** (4↑,4↑,3↑), top 1% | Θ(n^{1−1/k}) samples vs Θ(n^{k−1}) for rejection; matching lower bound up to a k-factor; Lean 4 proofs; rebuttal reports 16–384× fewer oracle calls than exact rejection on MATH500 at k=4 | OR:KegWkHURAG; AO:31517 |
| **Stochastic Estimation of Transduced LMs** | MC estimation of transduced (e.g. character-level) LM probabilities | ICLR'27 3.33 | — | OR:NFRnhbCokv |

### 3.2 Classical MCMC acceleration (prior art for B2)

| Paper | Idea | Venue | Key point for us | Link |
|---|---|---|---|---|
| **Solonen et al. 2012**, Parallel adaptive chains and early rejection | Draw u first; stop evaluating once the posterior bound guarantees rejection; **exact** | Bayesian Analysis 7(3), 2012 | The exact-early-rejection mechanism itself; ~19% CPU saved | https://doi.org/10.1214/12-BA724 |
| **Banterle, Grazian, Lee & Robert**, Delayed acceptance | Factorised acceptance, each factor tested against its own uniform; first rejection stops | Foundations of Data Science, 2019 | Changes the kernel (product of mins) but stays reversible for the target | arXiv:1503.00996 |
| **Banterle, Grazian & Robert 2014**, DA with prefetching | Delayed acceptance **combined with prefetching** | arXiv 2014 | Direct prior art for "early stopping + prefetch" | arXiv:1406.2660 |
| **Brockwell 2006**, Parallel MCMC via pre-fetching | Speculatively evaluate the accept/reject tree | J. Comput. Graph. Stat. 15(1) | Prefetching theory; speedup ~log₂(#workers) | https://doi.org/10.1198/106186006X100579 |
| **Angelino, Kohler, Waterland, Seltzer & Adams 2014**, Predictive prefetching | Predict accept/reject to prioritise branches | UAI 2014 | Cited by PreSTO | arXiv:1403.7265 |
| **Firefly Monte Carlo** (Maclaurin & Adams) | Exact MCMC with lazily evaluated data via auxiliary bounds | UAI 2014 | Lazy exact evaluation | arXiv:1403.5693 |
| **Lazy ABC** (Prangle) | Stop expensive simulations early with reweighting; exact | Stat. & Computing 2016 | Exact early termination by random stopping | arXiv:1405.7867 |
| **Austerity in MCMC Land** (Korattikara, Chen & Welling) | Approximate MH test with subsampling | ICML 2014 (PMLR v32) | The approximate counterpart; reviewers will ask for the exact vs approximate distinction | https://proceedings.mlr.press/v32/korattikara14.html |
| **Clock Monte Carlo** | Factorised Metropolis with thinning / Poisson clocks, O(1) per update | arXiv 2017 | Prior art for thinning-style exact acceptance tests | arXiv:1706.10261 |

### 3.3 Inference-time SMC and reward-tilted sampling (A3)

| Paper | Idea | Venue | Key result | Link |
|---|---|---|---|---|
| **Probabilistic Inference in LMs via Twisted SMC** (Zhao et al.) | Learned twists for SMC | **ICML 2024 Best Paper** | Bidirectional SMC bounds for evaluating inference | arXiv:2404.17546; https://proceedings.mlr.press/v235/zhao24c.html |
| **Syntactic and Semantic Control via SMC** (Loula et al.) | SMC with grammar and potential constraints | **ICLR 2025 Oral** (8,8,8,8) | Small models beat larger ones across 4 domains | arXiv:2504.13139 |
| **Rollout Roulette** (Puri et al.) | Particle filtering with PRM for test-time scaling | NeurIPS 2025 | Particle filtering outperforms search-based test-time scaling at equal budget | arXiv:2502.01618 |
| **QAlign**: Sample, Don't Search | MCMC toward reward-tilted target at test time | arXiv 2025 **[unverified venue]** | Beats BoN and majority voting as compute grows | arXiv:2504.03790 |
| **SMC-SD**: Faster LLM Inference via SMC | SMC replaces SD's rejection step (approximate) | ICLR'27 1.67 | Up to 2.36× over SGLang SD; reviewers punished approximate law and unclear baselines | arXiv:2604.15672; OR:G5Ax2k2mjo |
| **Execution Contract for Row Eviction in Verifier-Guided SMC** | Law-preserving eviction of SMC rows | ICLR'27 2.00 | — | OR:ZX3cNETrTB |
| **BranchWeave** | Device-wide batching for verifier-guided tree search | ICLR'27 3.20 (four ↑) | Systems-aware test-time scaling, rewarded after rebuttal | OR:BJf5pf9906 |

### 3.4 Speculative decoding (B1)

| Paper | Idea | Venue | Key result | Link |
|---|---|---|---|---|
| Leviathan, Kalman & Matias, Fast Inference via Speculative Decoding | Draft–verify with exact rejection | **ICML 2023 Oral** | 2–3× exact | https://proceedings.mlr.press/v202/leviathan23a.html |
| SpecTr | Multi-draft verification via optimal transport | NeurIPS 2023 | OT view of multi-draft acceptance | arXiv:2310.15141 |
| Yin et al., A Theoretical Perspective for Speculative Decoding | Markov-chain abstraction | NeurIPS 2024 | Expected rejections = Σ TV; speculative decoding optimal among unbiased rejection-based algorithms | arXiv:2411.00841 |
| Speed-of-Light lower bounds for SD | Branching random walk | EACL 2026 | Accepted tokens per step ≤ O(log P) in parallel capacity P | arXiv:2512.11718 |
| Multi-Draft SD: Canonical Decomposition | Optimal multi-draft acceptance | **ICLR 2025 Spotlight** (8,8,8,6) | Characterises optimal acceptance; tractable computation | arXiv:2410.18234 |
| Towards Optimal Multi-draft SD | Computes the optimal acceptance rate | ICLR 2025 poster (8,3,5,5) | — | arXiv:2502.18779 |
| Block Verification | Jointly verify a draft block | ICLR 2025 poster (6,6,8,6) | Metareview: gains modest (5–8%) but provably optimal | arXiv:2403.10444 |
| Medusa; EAGLE; EAGLE-3 | Draft heads / feature-level drafting | ICML 2024; ICML 2024; NeurIPS 2025 | De facto systems baselines | arXiv:2401.10774; arXiv:2401.15077; arXiv:2503.01840 |
| Lookahead Decoding | Jacobi / n-gram parallel decoding | ICML 2024 | — | arXiv:2402.02057 |
| Lookahead Reasoning | Step-level speculation for reasoning | NeurIPS 2025 **[oral status unverified]** | — | arXiv:2506.19830 |
| Lossless SD for heterogeneous vocabularies (Timor et al.) | Cross-tokenizer exact SD | **ICML 2025 Oral** | — | https://proceedings.mlr.press/v267/timor25a.html |
| Hierarchical Speculative Decoding | Multi-level drafts | **ICLR 2026 Oral** | — | arXiv:2601.05724 |
| Global Resolution (multi-draft) | Global optimal multi-draft resolution | **ICLR 2026 Oral** | — | arXiv:2511.15898 |
| Speculative Actions | Speculation for agent actions | **ICLR 2026 Oral** | — | arXiv:2510.04371 |
| ECHO | Speculative decoding (system) | **ICML 2026 Oral** **[arXiv id unverified]** | — | https://icml.cc/virtual/2026/oral/71057 |
| Attaining and Surpassing the IID Ceiling in Multi-Draft SD | Correlated drafts beat the IID ceiling | ICLR'27 **3.33** | Theory valued even though end-to-end gain was only 1.0092× | OR:NC6BzYy1m0; AO:45938 |
| D-cut | Adaptive verification depth for **batched** SD | ICLR'27 **3.67** (4↑,3↑,4) | Rewarded for realistic batched GPU evaluation | OR:CacgTMv4l5; AO:39610 |
| Directly Maximizing On-policy Expected Accepted Length | Train drafter on expected accepted length | ICLR'27 3.33 | — | OR:B0oyr1Zdjv |
| Greedy Multi-Path Block Verification | Multi-path block verification | ICLR'27 3.00 | Inconsistent wall-clock flagged | OR:v1m4YAnbyI |
| SPEAR | Exact self-speculation for dLLM AR-order policy | ICLR'27 2.33 | Forward-pass savings without GPU-time savings punished | OR:lueiowOZZ7 |
| Nucleus SD / Revisiting Lossy Verification | Relaxed (lossy) verification | ICLR'27 1.75 / withdrawn | Lossy acceptance punished or self-refuted | OR:bYMAQx3bhc; OR:FFeFbTdmFb |
| FlashSampling | Exact fused Gumbel-max sampling kernel | ICLR'27 2.67 | Seen as "an MLSys paper"; novelty vs Gumbel-max | OR:Oyda560aPn |
| Sampling-Centric Framework for Tree SD | Tree SD as sampling | ICLR'27 2.67 | — | OR:Hxdi4f7oMh |

### 3.5 Test-time scaling: BoN, self-consistency, early stopping, restarts (C)

| Paper | Idea | Venue | Key result | Link |
|---|---|---|---|---|
| Snell et al., Scaling Test-Time Compute Optimally | Compute-optimal allocation | **ICLR 2025 Oral** (8,6,8,8) | Test-time compute can beat a 14× larger model | arXiv:2408.03314 |
| Inference Scaling Laws (Wu et al.) | Compute-optimal inference | ICLR 2025 poster | — | arXiv:2408.00724 |
| Large Language Monkeys | Coverage scales log-linearly with samples | arXiv 2024 **[venue unverified]** | — | arXiv:2407.21787 |
| ESC: Early-Stopping Self-Consistency | Window-based stopping | ICLR 2024 | Large sample savings at the same accuracy | arXiv:2401.10480 |
| CGES | Confidence-guided early stopping | arXiv 2025 | — | arXiv:2511.02603 |
| Certified Self-Consistency | Anytime-valid stopping for SC | arXiv 2025 | — | arXiv:2510.17472 |
| Optimal Self-Consistency (Blend-ASC) | Optimal adaptive SC sample allocation | ICML 2026 | — | arXiv:2511.12309 |
| DeepConf | Confidence-filtered voting and early stop | arXiv 2025 | — | arXiv:2508.15260 |
| s1: Simple test-time scaling | Budget forcing | EMNLP 2025 | — | arXiv:2501.19393 |
| Self-Certainty (Kang et al.) | Reward-free BoN selection | NeurIPS 2025 | — | arXiv:2502.18581 |
| Is Best-of-N the Best of Them? (Huang et al.) | Coverage-based minimax for inference-time alignment | ICML 2025 | BoN suboptimal; InferenceTimePessimism | arXiv:2503.21878 |
| Fast BoN via Speculative Rejection | Early rejection of low-reward partial generations (approximate) | NeurIPS 2024 | 16–32× compute savings | arXiv:2410.20290 |
| Prefix Consistency | Agreement of short prefixes predicts the answer | arXiv 2026-05 | — | arXiv:2605.07654 |
| PreG: Early Signals, Strong Decisions | Prefix-guided early decisions | arXiv 2026-11 | — | arXiv:2611.14965 |
| Thought Anchors | Resampling-based importance of reasoning sentences | arXiv 2025 | Basis for "where to restart" | arXiv:2506.19143 |
| SANE: nonparametric early stopping | Selector-agnostic stopping | ICLR'27 2.00 | Savings not established on held-out data | OR:X7X1K0xfZe |
| ExpBoN | Exponential-noise BoN | ICLR'27 3.00 | Overlap with report-noisy-max raised | OR:ziJBgdjfFh |
| Efficient BoN Policy Evaluation | Off-policy evaluation of BoN policies | ICLR'27 **3.67** | — | OR:S2wu8zXYWH |
| Compare to Correct (PGLA) | Pairwise-guided logit adjustment | ICLR'27 3.67 | Score high despite "gains within variance" | OR:3jRtNUf9T6 |
| TTS-Route | Query-adaptive test-time-scaling graphs | ICLR'27 3.67 | — | OR:1nVm6m48DD |
| Where to Recompute | Learned recoverability for restarts | ICLR'27 2.67 | Direct competitor for prefix restart | OR:Ryn0lyyByh |
| ReTrail | Hesitation-guided backtracking | ICLR'27 2.67 | Direct competitor for prefix restart | OR:49qOted6gS |

### 3.6 Correlated, coupled and QMC multi-sample decoding (C4; line H competitors)

| Paper | Idea | Venue | Key result | Link |
|---|---|---|---|---|
| Arithmetic Sampling (Vilnis et al.) | Code-book/lattice of uniforms; parallel diverse samples with preserved marginals | ICML 2023 | Unbiased, embarrassingly parallel diverse decoding | arXiv:2210.15458 |
| Amballa et al., Quasi-random Multi-Sample Inference | Lattice/QMC uniforms through arithmetic sampling | ICLR 2025 workshop | Diversity and accuracy gains over IID | arXiv:2411.06251 |
| **QuasiMoTTo** | QMC multi-sample for test-time scaling and RL | arXiv 2026-07 | IID pass@k with 25–47% fewer samples; unbiased estimator; upper bound for marginal-preserving samplers; GRPO in ~50% fewer steps | arXiv:2607.01179 |
| DAST: Improving the Diversity of LLM Outputs | Diversity-aware sampling | arXiv 2026-09 | — | arXiv:2609.33038 |
| Designing Coupled Samplers for LMs | Design space of couplings | ICLR'27 2.67 | Novelty vs Vilnis/Amballa questioned | OR:ERJvJesEvQ |
| Coupled AR Decoding: Marginal Contracts and Success Geometry | Protected-strata theorem | ICLR'27 2.33 | No math-reasoning gains | OR:41iwjBHVGe |
| Let The Model Choose: Selecting Samplers for Diverse Answers | Early-release coupled sampler selection | ICLR'27 3.00 | float64 precision runs out after 44–79 tokens; modest gains | OR:SARUJ5MCJF |
| Truncation Samplers Are Nested | Nesting gives coupling until first disagreement; separation certificate | ICLR'27 2.00 | First-disagreement coupling argument (relevant to certified thinning) | OR:yUKgL1PRE0 |
| Distribution-Preserving Response Length Separation | Law-preserving length control | ICLR'27 3.00 (three ↑) | — | OR:ntrwwJeAgE |

### 3.7 Decoding theory and query complexity (D1/D2)

| Paper | Idea | Venue | Key result | Link |
|---|---|---|---|---|
| Golowich, Moitra & Rohatgi, Test-Time Training for Approximate Sampling | Query complexity of sampling with approximate density oracles | arXiv 2026-06 | Quadratic query lower bound; test-time training circumvents it | arXiv:2606.11437 |
| Botta et al., Query Complexity of Verifier-Assisted Generation | Verifier-query lower and upper bounds for constrained generation | arXiv 2025 **[venue unverified]** | Exponential separations without process verifiers | arXiv:2502.12123 |
| Arnon et al., Limitations on AR Token Generation via Sequential Sampling | Lower bounds for sequential sampling | arXiv 2026-10 | — | arXiv:2610.14615 |
| Block & Polyanskiy, Sample complexity of approximate rejection sampling | Rejection sampling with approximate access | COLT 2023 | Tight sample complexity for f-divergence closeness | arXiv:2302.04658 |
| Huang et al., Self-Improvement / The Sharpening Mechanism | Sharpening as amortised max-likelihood; minimax rates | **ICLR 2025 Oral** (8,8,8,8) | Sample-complexity lower and upper bounds for SFT vs RLHF sharpening | arXiv:2412.01951 |
| Foster et al., Is a Good Foundation Necessary for Efficient RL? | Coverage-based lower bounds | COLT 2025 (PMLR v291) | Coverage of the base model is necessary | arXiv:2503.07453 |
| Yue et al., Does RL Really Incentivize Reasoning Beyond the Base Model? | Pass@k at large k: base ≥ RL | **NeurIPS 2025 Oral, Best Paper Runner-Up** | RLVR narrows rather than expands capability | arXiv:2504.13837 |
| Decoding Game | Decoding as a two-player game; truncation is minimax | ICLR 2025 poster (5,8,5,8) | — | arXiv:2410.03968 |
| Parallelism, Critical Windows and Separations among dLLMs | Query-complexity separations | ICLR'27 **3.67**, theory only | "Best in my batch"; lower bound covers *all* oracle algorithms | OR:oH5aAnTAvR; AO:36309 |
| Near-Linear Adaptivity Gaps in Parallel Masked Generation | Adaptive vs non-adaptive unmasking | ICLR'27 3.00 (↑↑) | — | OR:ZYhdJh98Eo |
| Parallel Unmasking: Exact Minimax Batching | Minimax batch schedule | ICLR'27 3.00 | — | OR:0mS7hxLdqQ |
| Information-Theoretic Query Complexity for LLM Ensemble Selection | Query lower bounds for selection | ICLR'27 2.25 | — | OR:R7v5pa17hj |
| Rambling on Repeat? Exact First-Exit Laws for LLM Loops | First-exit theory for repetition | ICLR'27 2.00 | Only other "first-exit/first-passage" decoding paper; weak reception | OR:cXZSKKEsHb |

### 3.8 Truncation and temperature samplers (A1)

| Paper | Idea | Venue | Key result | Link |
|---|---|---|---|---|
| Min-p sampling | Threshold relative to the top token probability | **ICLR 2025 Oral** (8,10,10,6) | Metareview cites massive adoption | arXiv:2407.01082 |
| Min-p, Max Exaggeration | Critical re-evaluation of min-p | arXiv 2025 **[venue unverified]** | Disputes min-p's human-eval claims | arXiv:2506.13681 |
| Top-nσ | Threshold in logit space at n·σ below the max | ACL 2025 | Temperature-invariant truncation | arXiv:2411.07641 |
| Locally Typical Sampling | Keep tokens near the expected information content | TACL 2023 | — | arXiv:2202.00666 |
| p-less sampling | Hyperparameter-free truncation | **ICLR 2026 Oral** | — | arXiv:2509.23234 |
| Sample Smart, Not Hard | Sampler choice for reasoning | ICLR 2026 poster | — | arXiv:2510.05987 |
| The Optimal Decoder is Tilted Temperature | pass@k maximisation under entropy and cross-entropy constraints → closed form | ICLR'27 2.75 | — | OR:AYYuAnCmP7 |
| Temperature and Truncation Do Not Commute | Order-independence conditions | ICLR'27 2.00 | — | OR:s79zQOEIiT |
| Quotient-First Decoding | Representation dependence of nucleus truncation | ICLR'27 2.00 | — | OR:2V92cNuT7u |

---

## 4. Closest competitors for each project line, and exactly what they claim

### Line 1: PowerMH exact early rejection (and prefetch + lazy evaluation)
- **Solonen et al. 2012 (Bayesian Analysis).**
  - The core trick: draw u before evaluating, then stop as soon as a monotone bound on the target ratio guarantees u > α.
  - Exact: the chain is identical. About 19% CPU saved.
  - **Our C_α ≤ 1 monotonicity is an instance of this, so we must cite it and not claim the mechanism.**
- **Banterle et al. 2019 (delayed acceptance) and Banterle, Grazian & Robert 2014 (DA with prefetching).**
  - Factorised acceptance with sequential uniforms. The kernel changes, but the chain stays target-invariant.
  - The 2014 paper explicitly *combines it with prefetching*. This is the closest prior art for "prefetch + early stopping".
- **PreSTO (ICLR'27, 2.33).**
  - Exact prefetching of the MH accept/reject subtree for PowerMH, EntropyCut and MultiTryMH, with the kernel unchanged.
  - Median 1.71–2.33×.
  - Punished for: model-call-only timing; batch size 1 on an H100; fixed length without EOS; no comparison to Power-SMC at matched wall-clock.
- **RSPS (ICLR'27, 2.33).**
  - Exact rejection sampler for p^α with reusable prefix-tree envelopes.
  - States explicitly: "each attempt requires only one uniformly sampled threshold; tokenwise early rejection is possible as soon as the cumulative acceptance probability falls below this threshold". The running product is of normalisers C_α.
  - Claims FLOPs savings over Power-SMC, but latency is not better.
  - **This is the most direct overlap with "exact early rejection under C_α ≤ 1"**, though it sits in a rejection-sampler rather than an MH kernel.
- **Power-SMC and Scalable Power Sampling.** They set the practical latency bar: 1.4–3.3× of plain decoding, and over 10× faster than MH. An exact-MH speedup of 1.1–2× still leaves MH far slower than these baselines, and reviewers will compare against them (APS was criticised for missing them).
- **PPT (3.33).** Shows that the early-stopped (EOS) implementation of Karan & Du is biased for the stated target. Any exactness claim must specify the EOS and horizon semantics.
- **Speculative Rejection (NeurIPS 2024).** Early rejection for BoN, but approximate. It is the obvious name collision.

### Line 2: one-sided first-hit / first-passage jump vs replay, with a minimax query lower bound
- **Yin et al. (NeurIPS 2024).** Expected rejections of exact speculative decoding equal Σ TV(p, q), and this is optimal among unbiased rejection-based schemes. A lower bound in a draft/verify oracle model.
- **Speed-of-Light SD (EACL 2026).** Expected accepted tokens per verification are at most logarithmic in parallel capacity P.
- **Golowich, Moitra & Rohatgi (arXiv 2606.11437).** Sampling with approximate density oracles needs quadratically many queries in a precise model; test-time training helps.
- **Botta et al. (arXiv 2502.12123).** Query-complexity separations for verifier-assisted generation (token, process and outcome verifiers).
- **Huang et al. ICLR 2025 oral and Foster et al. COLT 2025.** Minimax sample complexity of sharpening, and coverage lower bounds.
- **Collision-scale powering (ICLR'27, 3.67).**
  - Exact sampling of p^k from samples only, with **matching upper and lower bounds** Θ(n^{1−1/k}) up to a k-factor.
  - CFTP-based, so it is a first-hit-style construction.
  - Reviewers' remaining complaints: novelty vs Dice Enterprise / Bernoulli factory; limited LLM empirics.
  - **The bar for "exact + matching lower bound" in this topic.**
- **MH dominates SIR (ICLR'27, 3.67).** A finite-budget dominance theorem via a coupling (priority sampling vs exponential race). The comparison is close in style to a "jump vs replay" theorem.
- **Rambling on Repeat? (2.00).** The only other first-exit/first-passage decoding paper. It was poorly received because the theory was disconnected from realistic models.
- **Brockwell 2006.** The prefetching speedup is ≤ log₂(#processors) in the worst case, which is the classical bound for speculative MH evaluation.
- **What is open:** a matching query lower bound for **exact sequence-level p^α sampling** (or for any exact MH/rejection implementation of it) in a token or prefix oracle model. None of the above gives one.

### Line 3: certified thinning
- **Classical thinning** inside factorised Metropolis / Clock MC (arXiv 1706.10261), and Firefly MC's bound-based lazy evaluation.
- **LLM-side:**
  - "Truncation Samplers Are Nested" (ICLR'27, 2.00): coupling until first disagreement plus a separation certificate.
  - "Quotient-First Decoding" (2.00): reduces a representation effect to "thinning the last retained outcome".
  - "Safety after Sharpening" (2.00): certified risk bounds under sharpening.

  All three scored low, which signals that certificates without a practical payoff are not rewarded.
- **Certified Self-Consistency (arXiv 2510.17472) and Optimal SC (ICML 2026).** Certified or optimal stopping for answer aggregation, i.e. "certified" in the sequential-testing sense.

### Line H (current main line): prefix restart, branching, and correlated/QMC sampling
- **QuasiMoTTo (arXiv 2607.01179). The closest competitor.**
  - Marginal-preserving QMC sampling for multiple samples.
  - Matches IID pass@k with 25–47% fewer samples.
  - Unbiased pass@k estimator; an upper bound on the gains of any marginal-preserving sampler; GRPO in ~50% fewer steps.
- **Arithmetic sampling (ICML 2023) and Amballa et al. (ICLR 2025 workshop).** The original lattice/QMC couplings that reviewers cite against every new coupled sampler.
- **ICLR'27 coupled samplers:**
  - Designing Coupled Samplers, 2.67: novelty questioned.
  - Coupled AR Decoding, 2.33: a protected-strata theorem, but no math gains.
  - Let The Model Choose, 3.00: precision exhausted after 44–79 tokens.
- **Prefix restart and branching competitors:**
  - Stochastic Backtracking (3.00): persistent prefix pool with powered-PRM SMC.
  - Where to Recompute (2.67) and ReTrail (2.67).
  - Prefix Consistency (arXiv 2605.07654), PreG (arXiv 2611.14965), Thought Anchors (arXiv 2506.19143).
  - Attaining and Surpassing the IID Ceiling (3.33): correlated drafts beat IID in multi-draft speculative decoding. A theory analogue for coupling, rewarded despite a tiny end-to-end gain.

---

## 5. Open gaps (ranked by how well they fit the project's strengths)

1. **Matching lower bounds for exact sequence-level sharpening.**
   - Collision-scale powering solved the answer-level, samples-only case.
   - Yin et al. and Speed-of-Light solved speculative decoding.
   - Nobody has a minimax query bound, with a matching algorithm, for exact sampling from p^α over generations with prefix/token oracles, or a separation between MH-style replay and first-passage/jump schemes.
   - This is the gap the theory line could own. The precedent says such a paper can reach 3.67 with modest empirics.
2. **Exactness of what is actually deployed.**
   - PPT (EOS truncation bias), RSPS (block-exactness only), OPPD (block-reset mismatch) and Closer Look (envelope violation) show the field has *no* standard for certifying that a fast implementation samples the stated law: EOS, variable length, batching, caches.
   - A clean "law-preservation contract" plus tests is unclaimed. One ICLR'27 attempt exists for SMC row eviction (2.00), but it was presented as a systems paper.
3. **Wall-clock-honest exact acceleration under batched serving.** PreSTO, RSPS and SPEAR were each punished on this exact point; D-cut (3.67) was rewarded for it. A 1.1–2× exact speedup will only be credible measured at realistic batch sizes against Power-SMC and Scalable Power Sampling.
4. **When does fidelity to p^α help correctness?**
   - At least six 2026 papers say it often does not: Irony, Critical Look, More Correct Mass, Zenn & Geiping, Mittal, Closer Look.
   - No paper gives a predictive criterion with guarantees, e.g. a characterisation in terms of answer-marginal mass that decides between sharpening and voting.
   - Tomihari & Sato and Huang et al. give the "why", not the "when".
5. **Correlated/restart sampling with provable no-harm and gains on long reasoning.**
   - QuasiMoTTo bounds the maximum gain of marginal-preserving schemes.
   - Coupled samplers lose the gain when trajectories diverge late, and float precision collapses after about 50–80 tokens.
   - Open: (a) restart/branching that re-stratifies at the divergence point, with exact marginals; (b) precision-safe constructions; (c) a theorem tying pass@k gain to a measurable prefix-divergence statistic.
6. **Early stopping with exact compute accounting.** SANE (2.00) failed on held-out validation; Certified SC and Optimal SC exist. Anytime-valid stopping that composes with exact samplers (power, coupled) is open.

---

## 6. Reviewer patterns: what is rewarded and what is punished

### What produced orals or top-1% scores in this area
| Paper | Venue / score | Inferred reason |
|---|---|---|
| Karan & Du | ICLR 2026 Oral | A surprising, simple headline (a training-free base model matches RL) that reframes the RL debate. *Inferred: reviews not retrieved.* |
| Huang et al., Sharpening | ICLR 2025 Oral (8,8,8,8) | Clean formalisation plus minimax bounds explaining a phenomenon everyone cared about |
| Min-p | ICLR 2025 Oral | A simple method with large real-world adoption, cited explicitly in the metareview |
| SMC control (Loula) | ICLR 2025 Oral | Principled probabilistic inference with broad multi-domain gains |
| Snell et al. | ICLR 2025 Oral | Defined the compute-optimal test-time-scaling question |
| Yue et al. | NeurIPS 2025 Oral, Best Paper Runner-Up | A sharp, contrarian, carefully measured claim (pass@k at large k) |
| Twisted SMC | ICML 2024 Best Paper | Unified theory with an evaluation tool (bidirectional bounds) |
| Collision-scale powering | ICLR'27 3.67 (all raised) | Exact algorithm plus **matching** lower bound plus formal verification; "clever data structure" |
| MH dominates SIR | ICLR'27 3.67 | A general finite-budget theorem with a short proof by coupling; reviewers ignored tiny downstream gains |
| Parallelism / critical windows (dLLMs) | ICLR'27 3.67 | First provable separation; "lower bound rules out all oracle algorithms"; exceptional writing |
| D-cut | ICLR'27 3.67 | Realistic batched-serving evaluation of speculative decoding |

### What dragged papers to ≤2.33
- **Speedup accounting:** model-call counts, FLOPs or forward passes instead of wall-clock; batch size 1; fixed length without EOS; no matched-latency comparison to the newest baseline. (PreSTO, RSPS, SPEAR, Greedy Multi-Path BV)
- **Exactness gaps:** exact only per block, block-reset weights that mismatch the target, an envelope violation, early-stopping truncation bias, an incorrect theorem. (RSPS, OPPD, Closer Look, PoBS, Surprising Effectiveness)
- **Confounded accuracy:** gains explained by majority voting or unmatched sample budgets; single seeds; Qwen2.5-Math contamination concerns. (ACE, APS, PoBS, PGLA's "within variance")
- **Missing recent comparisons:** Power-SMC, Ji et al., Tomihari & Sato, Huang et al. (APS, OPPD)
- **Classical-MC novelty overlap:** Dice Enterprise / Bernoulli factory (collision powering survived this); arithmetic sampling and QMC (coupled samplers); report-noisy-max (ExpBoN); Gumbel-max (FlashSampling). For our line: **Solonen 2012, Banterle 2014/2019, Brockwell 2006 and Angelino 2014 will certainly be raised.**
- **Negative-result-only papers** sit at 2.0–3.0. Irony reached 3.00 because it had theory; Critical Look was withdrawn.

### Implications for an ICML 2027 solid accept or oral
- A pure "exact speedup of an existing sampler" story is a poster at best in this area, because the mechanism is classical and the reference baselines are already 10× faster.
- The rewarded template is: (i) a crisp oracle model; (ii) an exact algorithm; (iii) a **matching** lower bound or a general dominance theorem; (iv) honest wall-clock evidence in at least one realistic setting; (v) explicit positioning against classical MC prior art.
- For line H: claims must be stated against QuasiMoTTo's upper bound and the arithmetic-sampling lineage, and must show gains on long math or code reasoning. That setting is exactly where ICLR'27 coupled samplers failed.

---

## 7. Verification notes and unverified items
- **Not verifiable or not found:**
  - RSPS has no arXiv version; OpenReview / acceptodds only.
  - ECHO's arXiv id is unverified; it is listed as ICML 2026 Oral on icml.cc.
  - Lookahead Reasoning's oral status is unverified.
  - Venues unverified for Power-SMC (author CV says NeurIPS 2026 under review), QAlign, Large Language Monkeys, Botta et al., and Min-p Max Exaggeration.
- **ICLR 2026 review text** was not retrievable (OpenReview 403). The oral rationales in §6 for ICLR 2026 papers are inferred.
- **ICLR 2027 scores** are acceptodds means as of 2026-11-25 (after rebuttal changes) and may still move before decisions. Paper Copilot snapshot dates from 2026-11-21.
- **Box artifacts:**
  - `/workspace/icml_audit/landscape/`: keyword hits, full-text scan (`scan.jsonl`), review mirrors (`mirrors/*.txt`), digests (`digest_all.txt`), current-score table (`ratings_now.json`).
