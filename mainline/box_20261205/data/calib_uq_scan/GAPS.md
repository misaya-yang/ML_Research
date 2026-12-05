# GAPS — where exactness / provable sampling guarantees could change a UQ conclusion
2026-12-05 EST. Sources: LIT_MAP.md. Hard numbers from our own descriptive check P0 (p0/p0.log, p0/p0b.log; prereg p0/PREREG_P0.md): Monkey Business MATH answer laws, 5 models x 128 problems x 10k samples at T=0.6, all correct answers merged.

## What our machinery actually is (so we don't over-sell)
- Exact draws from q_alpha ∝ p^alpha over **discrete labels compared for equality**, using only i.i.d. samples from p (black box). CFTP+Mendo for alpha in (1,2): E[T]=(1+Z_b)/Z_alpha; integer k: k-collision / LO.
- Joint-TV guarantees for a set of k outputs; Wald stopping-time cost bounds.
- At the **token** level this is moot for UQ (logits are available; exact token-temperature sampling is trivial). The only places it is non-trivial: (a) **answer/semantic-level** targets (labels = canonical answers or meaning clusters), (b) **sequence-level** power targets, (c) black-box APIs without logprobs.

## Candidate gaps
### G1. "Inexact sampler breaks conformal coverage"  -> mostly FALSE (pre-killed by theory)
Split conformal / LTT is valid for any fixed pipeline used identically at calibration and test. Exactness changes validity only under calibration→deployment sampler shift, or when the score/stopping law assumes i.i.d. draws (CLM's geometric toy rule; GPS regresses the first-success time). Effect would be on efficiency, not validity. Weak hook; at most a remark: "joint-TV ε over k samples ⇒ coverage ≥ 1−α−ε under sampler shift" (one-line lemma, not a paper).

### G2. Truncated samplers (top-p 0.9 / top-k 50) bias semantic entropy
The Nature SE paper and KLE use top-p 0.9 + top-k 50 at T=1; Kuhn et al. explicitly left top-p/top-k unstudied; Lamb et al. show temperature choice moves calibration a lot. Our X1 finding (40–54% of CFTP cost from tokens with p<1e-5) says the tail is not negligible in LLM spectra.
- For: cheap, clean, directly relevant to the most-cited UQ method; nobody has a careful truncation audit that we found.
- Against: does **not need our machinery** (full-softmax T=1 sampling is already exact); effect may be small (truncation removes low-mass tails, SE clusters are dominated by head answers); Lamb et al. already show "fit the temperature" fixes much of it. At best an appendix motivating "the sampler is part of the UQ estimator".

### G3. Exact answer-level power draw as a *calibrated decoder*  -> KILLED by P0 (descriptive, matched cost)
Idea: decode a ~ q_alpha exactly, report q_alpha(a) as confidence; maybe one alpha gives both higher accuracy and calibration.
P0 numbers (exact q_alpha with ORACLE confidence, i.e. favourable to us) vs majority vote at the exact sampler's median cost:
| model | exact a=1.5: median cost, acc, ECE | MV at ~same n: acc, ECE(vote share) |
|---|---|---|
| Llama-3-8B-Instruct | 23 draws, 0.350, 0.073 | n=20: 0.397, 0.033 |
| Llama-3-70B-Instruct | 9.9 draws, 0.555, 0.063 | n=10: 0.580, 0.029 |
| Gemma-7B | 82 draws, 0.320, 0.042 | n=80: 0.408, 0.127 |
| Llama-3-8B (base) | 96 draws, 0.249, 0.076 | n=80: 0.328, 0.093 |
| Gemma-2B | 174 draws, 0.171, 0.082 | n=80: 0.234, 0.061 |
Majority vote wins accuracy by 2.5–9 pp at equal or lower cost in 5/5 models; calibration is better for exact only in 2/5 (Gemma-7B, Llama-3-8B). Also: at alpha=1 the answer-level frequency is already well calibrated (ECE 0.037–0.059), and calibration error grows monotonically with alpha (e.g. Llama-3-8B-I 0.037→0.147 at alpha=2). Consistent with Talwar et al. (faithful pi_alpha gives noisy gains) and Yang et al. (power hurts SC).
=> Do not pitch "exact power sampling = better-calibrated decoding target".

### G4. UQ computed *from* approximate power samplers is distorted; exactness/joint-TV fixes it
Power decoders (Karan & Du ICLR'26; Scalable Power Sampling ICML'26; marginal sharpening 2026) are being adopted; Talwar et al. show MH/SMC do not reach pi_alpha and SMC collapses onto few prefixes; Yang et al. show coverage mismatch. Anyone who wants UQ for a power-decoded model (vote share, SE over k outputs — Lamb's "same distribution for answer and confidence" principle) is computing UQ from **correlated, biased** k-sample sets. Our k-sample exact samplers (LO beats CFTP from k≥4 in CALM all-k v3) and joint-TV bounds are exactly the tool for "k jointly exact outputs at quantified cost".
- For: exactness is the *point* (not a side property); uses our strongest k-sample results; open per lit scan.
- Against: depends on people caring about UQ *of power decoders*, which G3 suggests are dominated by MV on accuracy; distortion may be small if samplers' outputs are nearly independent; reviewers can say "just use independent runs". Being tested by P1-sim (below / PILOTS.md).

### G5. Sequential certification cost (Wald stopping) for confidence
ESC, Adaptive-Consistency, SAFER, GPS all decide "how many samples" heuristically or by conformal calibration. Our Wald stopping-time cost bounds could give an anytime-valid, instance-optimal stopping rule for "certify the winner has p(a) ≥ τ" with matching lower bound (Lemma-W style).
- For: theory transfers; cost guarantees are a differentiator; clean metric (samples to certify at fixed error).
- Against: sequential testing for the mode of a multinomial is classical (best-arm/mode identification); risk "already done in bandits"; gains vs Adaptive-Consistency may be modest.

### G6. Small-n semantic-entropy estimation theory (plugin vs factorial/jackknife; Zipf rates)
Our Gemini joint-TV audit (plugin vs factorial vs jackknife) and Theorem Z (Zipf minimax n^{-(α-θ)}) look transferable to "estimate SE / q_alpha confidence from 10 samples".
- Against: crowded in 2025–26 (Chao–Shen alphabet size 2509.14478; Bayesian SE 2504.03579; SHADE 2604.19162; minimax rates with pairwise judge 2610.17971). Only worth it if Theorem Z gives a strictly sharper rate in a regime those papers don't cover. Low priority.

## Adversarial summary — reasons the whole pivot may be weak
1. UQ is crowded (SE, KLE, SEP, CoCoA, Inv-Entropy, many conformal variants); a generic "we also do UQ" adds little.
2. For alpha=1 exactness is free, so our edge only exists for sharpened / answer-level / black-box targets.
3. P0: sharpened exact draws are dominated by majority vote at matched cost on MATH; calibration worsens with alpha.
4. Conformal validity does not need exact sampling.
5. 6 weeks to abstract: a new UQ paper from scratch is unrealistic; the realistic form is a UQ *section/application* of the existing exact-sampling paper (G4 if P1 passes) plus at most G2 as a motivating audit.
