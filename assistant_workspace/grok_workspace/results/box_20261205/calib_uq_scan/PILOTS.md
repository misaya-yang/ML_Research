# PILOTS — fastest decisive tests for the UQ/calibration hooks
2026-12-05 EST. No GPU job launched. Two CPU pilots already run on the box (existing data, ~1 and ~5 min, nice 19).

## Already run (CPU, existing Monkey Business MATH answer laws: 5 models x 128 problems x 10k samples, T=0.6, CORRECT merged)
### P0 — exact answer-level q_alpha as a calibrated decoder (descriptive; prereg p0/PREREG_P0.md; logs p0/p0.log, p0/p0b.log)
Verdict: **KILL for G3** ("exact power sampling is a better-calibrated decoding target"). See GAPS.md G3 table: majority vote beats an exact q_1.5 draw by 2.5–9 pp accuracy at equal or lower sample cost in 5/5 models, with exact getting ORACLE confidence; answer-level calibration error rises monotonically with alpha (alpha=1 ECE 0.037–0.059).
### P1-sim — does an approximate power sampler distort UQ computed from its k=10 outputs? (prereg p0/PREREG_P1sim.md written before running; log p0/p1sim.log)
Arms: EXACT i.i.d. q_alpha vs SIR-shared(N) (one pool of N draws from p, k outputs resampled ∝ p^(alpha-1)).
| alpha | SIR16 ΔECE(vote share) over 5 models | gate | SIR64 ΔECE | gate |
|---|---|---|---|---|
| 1.5 | +0.076 +0.064 +0.027 +0.046 +0.067 | DISTORTION-REAL (3/5 ≥0.05) | +0.022 +0.017 +0.004 +0.011 +0.019 | INCONCLUSIVE (one at 0.022) |
| 2 | +0.070 +0.055 +0.022 +0.033 +0.063 | DISTORTION-REAL | ≤0.016, ΔAUROC ≤0.005 | NO-DISTORTION |
| 4 | +0.047 +0.036 +0.014 +0.016 +0.051; ΔAUROC 0.019–0.045 | INCONCLUSIVE | ≤0.015, ΔAUROC ≤0.018 | NO-DISTORTION |
(model order: Gemma-2B, Gemma-7B, Llama-3-70B-I, Llama-3-8B-I, Llama-3-8B)
Reading: distortion is real only for small shared pools and disappears by N=64; and the vote-share ECE of the **exact** sharpened target is itself 0.11–0.50, far larger than any sampler-induced distortion (≤0.08). So exactness is a second-order effect on UQ of power decoders. **G4 = FRAGILE.** Caveat: answer-level white-box simulation; real token-level MH/SMC samplers (Talwar et al.: path collapse) could be worse — that is P4.

## Proposed next pilots (ranked)
### P2 (recommended first) — Does the sampler change the semantic-entropy conclusion on a real LLM? (tests the premise behind every exactness-for-UQ pitch)
- Model: Qwen2.5-7B-Instruct (already used in X1/S5). Dataset: TriviaQA (rc.nocontext validation), 1,000 questions, 10-shot prompt as in Kuhn/Farquhar.
- Arms, 10 samples/question each, same seeds: (A) full softmax T=1 (exact model law); (B) T=1 + top-p 0.9 + top-k 50 (Nature SE setting); (C) T=0.5 (Kuhn's best); plus one greedy answer for correctness (Kuhn protocol) and SE_conf (Lamb protocol).
- Clustering: normalised exact match first, then bidirectional NLI (DeBERTa-large-MNLI) inside each question.
- Metrics: AUROC of SE for error prediction; ACE/ECE of semantic confidence; selective accuracy at 20% rejection. Paired bootstrap over questions (10k).
- Gate: PASS (sampler materially changes UQ) iff |AUROC_A − AUROC_B| ≥ 0.02 with 95% CI excluding 0, OR |ECE_A − ECE_B| ≥ 0.03 with CI excluding 0. KILL iff both |Δ| < 0.01 with CIs inside ±0.02. Else INCONCLUSIVE.
- Compute (estimate, not measured): ~31k short generations, ~0.6M generated tokens, vLLM on L4 ≈ ≤1 h; NLI ≈ 1–2 h on L4; analysis CPU. Fits in one day.
- What it decides: KILL ⇒ at alpha=1 the sampler is irrelevant to UQ; keep UQ as one application section of the exact-sampling paper, no pivot. PASS ⇒ "sampler is part of the UQ estimator" becomes the motivating finding, and P4 becomes worth running.
- Honest limit: arm A is exact without any of our machinery; this pilot tests the premise, not our method.

### P3 — Small-n semantic-entropy estimation with our estimator toolkit (G6), CPU only, ~2–3 h
- Data: Monkey Business laws (oracle law = 10k samples) + Qwen2.5-1.5B/7B MATH500 pools (64 samples/problem, /workspace/icml_audit/a1_b0/pools15).
- Estimators at n ∈ {5,10,20}: plugin, Miller–Madow, jackknife, Chao–Shen coverage-adjusted, our factorial/U-statistic (Rényi-2 from pairwise collisions; integer-order power sums), Bayesian-Dirichlet.
- Metrics: RMSE to oracle SE / Rényi-2; AUROC of each estimate for predicting MV error.
- Gate: PASS iff our estimator lowers RMSE ≥20% vs best of {Chao–Shen, jackknife} at n=10 in ≥3/5 models AND AUROC not worse by >0.01. KILL iff no RMSE gain ≥5%.
- Prior: crowded area (2509.14478, 2504.03579, 2604.19162, 2610.17971); expect KILL unless Theorem Z's tail regime shows up.

### P4 — UQ fidelity of real approximate power samplers (G4 on a real LLM), L4, ~1–2 days; run only if P2 PASS
- Model Qwen2.5-1.5B-Instruct, MATH500 (200 problems), alpha=4 (Karan–Du default).
- Arms: Karan–Du MH (their public code, github.com/aakaran/reasoning-with-sampling), a simple SMC/SIR power sampler with N=16 and N=64 particles, and exact answer-level q_alpha built from the existing 64-sample pools (k-collision / LO for integer alpha).
- UQ from k=10 outputs: vote share ECE, SE AUROC; plus answer-level joint-TV of the k-output label vector vs i.i.d. q_alpha^k (estimated by our joint-TV audit code).
- Gate: PASS iff any approximate arm shows ΔECE ≥0.05 or ΔAUROC ≥0.05 vs exact in ≥2 of {MH, SMC16, SMC64} at matched or larger compute. KILL iff all |Δ| < 0.02.

## Killed before piloting (literature)
- G5 sequential certification of self-consistency: already done with e-processes and matching minimax lower bounds — CITE (arXiv 2605.05873), Certified Self-Consistency/MMC (arXiv 2510.17472), Sequential Stopping Rules for LLM Reasoning (arXiv 2612.04034).
- G1 conformal coverage under inexact sampling: split-conformal validity does not depend on sampler exactness.
