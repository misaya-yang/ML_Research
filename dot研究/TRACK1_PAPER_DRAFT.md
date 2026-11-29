# TRACK 1 paper draft: "Is Accessibility a Property of the Model or of the Search?"
Draft v2, rewritten 2026-11-27 ~23:50 EST. Every number comes from a file listed in §7. Framing notes cite the Oral analyses in `/workspace/oral_asset` (file and line, see §0.1).

## 0. Status of the evidence (read first)
| claim | evidence | strength |
|---|---|---|
| Measured n50 depends on the search (Pythia-160M, m=1, uniform tokens) | KG3: replica 25.6 → strong 36.0 at fp32 (1.41×); 7.33 → 9.33 at binary (1.27×) | **Weak-to-moderate.** Pre-registered G_opt = INTERMEDIATE (threshold 1.5×). One model, one m, 8 targets per cell. |
| The strong search saturates | KG3: strong n50 at 8000 vs 4000 steps = 1.03 (fp32), 1.00 (binary) | Moderate, but only within our search family. |
| 20–23% of targets accessible under fp16 autocast are not accessible under fp32 (fp32 spec) | KG3: 30 → 23 and 34 → 27; 44/125 solutions (35%) | Solid as a count. Effect on n50 is small: −3% / −6%. |
| Mamba n50 grows with m | kg3m: n50(1) > 20, n50(2) ≥ 24 (both cells cut) | **Low-power.** No gate decided. |
| The Oral's slope (Table 1, 5–10× theory/empirics) is search-sensitive | KG4p queued/running; KG4m not yet pushed | **No data yet.** |
| Weight-derived bounds | C1 falsified; C2e 2.3–2.7×; B1 7.0× KILL; B1e 4.2×; B2 KILL | Solid negative results. |

- **Correction (22:18 EST): the anchor reports no Transformer-vs-Mamba gap.**
  - The anchor has no Mamba experiments. Mamba appears only as future work (pdftotext lines ~73 and ~623).
  - Its 5–10× is the theory/empirics slope ratio for transformers on PG19 (Table 1; Pythia-160M Ball = 9.24).
  - Our Transformer/Mamba slope ratio (KG4 G_ratio) is our own quantity. The anchor-facing test is KG4 G_oral.

### 0.1 Framing sources (which Oral patterns we borrow, and why)
- **Make a hidden degree of freedom explicit (D6).**
  - Source: CROSS_VENUE_SYNTHESIS §3 row D6. It names this "the move most relevant to Track 1".
  - Exemplars:
    - NeurIPS 2025 *Nondeterminism* (neurips2025/PER_PAPER.md l.78): batch size and GPU count were the hidden variable, reported as "up to 9% variation in accuracy".
    - NeurIPS 2025 *Clean Slate offline RL* (l.561): the undocumented online tuning budget became an explicit evaluation axis.
  - Our hidden variables are the search budget/restarts and the scoring numerics.
- **Change the metric to large budget (RLVR pattern).**
  - Source: neurips2025/PER_PAPER.md l.1027, *Does RL Really Incentivize Reasoning…* (6;6;6;6).
  - Pass@1 hid the reasoning boundary, and pass@k at large k exposed it. Our analogue: an n50 measured at one restart and 3000 steps is "pass@1-like"; a budget-converged n50 is the "large-k" quantity.
- **A single memorable constant from a vague question (D1).**
  - Source: icml2026/PER_PAPER.md l.1624, *How much can language models memorize?* (≈3.6 bits/param).
  - Our analogue would be a converged accessibility constant per model. **We do not have it yet**, because only m=1 Pythia has converged.
- **Anomaly-first narrative (template B, CROSS_VENUE §4.1).**
  - Nondeterminism's Figure 1 shows the same question answered "480" vs "960".
  - Our candidate Figure 1: one target string that is "inaccessible" under the Oral protocol and accessible under strong search, plus the n50-vs-budget curve.
- **Risk flagged by CROSS_VENUE §8:** "if the effect is just 'optimize longer', reviewers will call it an experimental detail."
  - Our current effect (1.27–1.41×) is exactly at that risk level.
  - The paper only works if KG4 shows the effect changes a published *conclusion* (the slope or Table 1 factor), not just a number.

## 1. Introduction (draft text)
**Hook.** Which outputs can a language model be made to produce? "Accessibility" answers this with a clean existence question: is there a soft prompt whose greedy decode is exactly the target? The anchor ICML 2026 Oral bounds the number of accessible sequences and reports that the bound's slope in the prompt size m is within a factor of 5–10 of the empirical slope (Table 1).

**Gap.** However, the empirical side of that comparison is not a measurement of the model; it is the outcome of an attack. Accessibility is certified by running an optimizer:
- in the anchor's released code, one restart of AdamW for 3000 steps;
- stopped after 500 steps without accuracy gain;
- scored under fp16 autocast.

A sequence the attack fails to find is counted as inaccessible. Two hidden degrees of freedom, the search budget and the scoring numerics, therefore enter a quantity that is reported as a property of the model.

**What we find (current, honest).**
1. On Pythia-160M (one soft vector, uniform random tokens), a stronger standard search raises the 50%-accessibility length n50 by 1.41× at fp32 (25.6 → 36.0) and 1.27× with binary soft vectors (7.33 → 9.33). It then stops improving (8000 vs 4000 steps: ×1.03, ×1.00).
2. 20–23% of targets certified under fp16 autocast fail an fp32 recheck. The resulting n50 shift is small (−3% / −6%).
3. Four pre-registered attempts to predict n50 from weights fail the 2× tightness gate. This is consistent with search, not weights, being the dominant source of uncertainty in the empirical side.

**Claim (to be decided by KG4).** Whether the anchor's headline comparison (empirical slope vs theory) moves by ≥1.5× under a budget-converged, numerics-qualified measurement. Both outcomes are reportable:
- moving: "the 5–10× gap is partly a search artifact";
- staying put: "the gap is robust to search", a robustness confirmation of the anchor.

## 2. Problem discovery (how we found it, written as the paper would)
1. **We were not looking for a measurement problem.** We were deriving tighter weight-based upper bounds and needed empirical n50 targets to test them against (KG1: ~7 binary, ~18 fp32).
2. **The anomaly.** Before fitting any bound we re-ran the same targets with more optimizer steps (KG2), and n50 kept moving: fp32 21.3 → 23.0 → 26.0 → 26.7 at 1k/2k/4k/8k steps, binary 4 → 8 (Nondeterminism-style "surprising" observation, CROSS_VENUE §2 U3).
3. **Audit of the anchor protocol** (pattern from Clean Slate's "Problem 1: undocumented tuning").
   - Paper App. G.3: "Adam … 3000 steps … learning rate of 0.01 … weight decay of 0.01".
   - Released script `run_replicability_adaptive.sh`: `REPEATS=1`, `--early_stopping_patience 500`, `--dtype float16`.
   - The paper text has no budget-convergence analysis.
   - Side finding: "random" targets are random GloVe words, tokenized; the paper text describes uniform tokens from a vocabulary subset.
4. **Competing explanations ruled out** (SYNTHESIS §2 #5, "exclude the obvious explanation"):
   - (i) Precision of the soft vector is not binding: L16 = L256 = 17.6 (KG1).
   - (ii) Local geometry around initialization does not explain reach. A linearised reach LP is contradicted at every level (C1). Solutions end far from init (median ‖x*‖ = 7.0 vs 0.79), and curvature is about 1e5 (B2).
5. **Second hidden variable.** While computing margin-Lipschitz bounds on GPU-found solutions, 44 of 125 had non-positive margin in fp32. That led to the numerics-qualified definition below.

## 3. Problem definition (D1 + D6: make the hidden variables arguments of the quantity)
- **Definition 1 (search-qualified accessibility).**
  - For a search procedure 𝒜 = (optimizer, schedule, budget B, restarts R), numerics ν (fp16-autocast or fp32), and length-n targets drawn from a distribution 𝒟, define Acc_𝒜,ν(n) = Pr_{t∼𝒟}[𝒜 returns Y with greedy-decode_ν(Y) = t].
  - n50_𝒜,ν is its 0.5-crossing.
  - Every reported n50 must name (𝒜, ν, 𝒟). The anchor's numbers are n50 for 𝒜_anchor = (AdamW, 3000, R=1, patience 500), ν = fp16-autocast, and 𝒟 = tokenized GloVe-random words or PG19.
- **Definition 2 (converged n50, relative to a family 𝔉).** n50*_𝔉,ν = sup over 𝒜 ∈ 𝔉 of n50_𝒜,ν. It is estimated by a pre-registered stopping rule: doubling the budget changes n50 by ≤10% (our G_sat).
  - Fact: since a success is a certificate, every n50_𝒜 is a lower bound on the true accessibility threshold (for that ν).
  - Fact: the theory bounds of the anchor are upper bounds.
  - So the reported "theory/empirics" factor is an upper bound on the true looseness, and it shrinks as 𝒜 improves. Our measurement question is by how much.
- **Definition 3 (restart model; the budget theory of §4.6).** Each target b has a latent threshold n*_b (accessible under protocol k iff n < n*_b, softened by width s). The time to success is log-normal, with its median growing in n. This predicts how n50 depends on (B, R) and where it saturates, and gives falsifiable predictions for KG4.
- **One-sentence problem statement (put in the intro).** "How much of the reported gap between accessibility theory and experiment is the model, and how much is the search?"

## 4. Results tables (hard numbers)
### 4.1 KG3 Pythia-160M (kernel `track1-access-kg3p-20261127-e1e2`, prereg sha b581e9b4…, 3050 s, 2×T4)
**Arms.**
- **P** = Oral/repo replica: AdamW lr 1e-2, betas (.9, .9), wd .01, 3000 steps, patience 500, R = 1, fp16 autocast.
- **S** = strong: R = 4 over {lr 1e-2, 3e-2} × {init ×1, ×2}; Adam betas (.9, .99); warmup plus cosine; 8000 steps.

| spec | n50_P | n50_S @1k / 2k / 4k / 8k | rho = S/P | G_opt | S 8k/4k | G_sat |
|---|---|---|---|---|---|---|
| fp32 | 25.6 | 26.4 / 27.2 / 35.0 / 36.0 | 1.41 | INTERMEDIATE | 1.03 | SATURATED |
| binary L=2 | 7.33 | 8.86 / 8.86 / 9.33 / 9.33 | 1.27 | INTERMEDIATE | 1.00 | SATURATED |

**Per-cell success** (autocast-verified / fp32-eval, out of 8):

| arm, spec | per-cell counts by n |
|---|---|
| P fp32 | n12 8/8; n16 6/4; n20 8/6; n24 6/5; n28 1/0; n32 1/0 |
| S fp32 | n20 8/8; n24 8/7; n28 5/4; n32 8/5; n36 4/3; n40 1/0; n48 0/0 |
| P binary | n4 8; n6 8; n8 2; n10 0 (patience stopped all 8 rows by step 1702) |
| S binary | n6 8; n8 8; n10 2; n12 0 |

- The S fp32 curve is non-monotone between n28 and n32. The n28 bank comes from seed 778 and the n32 bank from seed 777, so this is target-sample variance with 8 targets per cell.
- Post hoc, **not gated**: fp32-eval n50 is 24.8 for P and 34.0 for S.

### 4.2 Budget dependence (KG2, single restart, no patience)
| spec | n50 @1k / 2k / 4k / 8k |
|---|---|
| fp32 | 21.3 / 23.0 / 26.0 / 26.7 |
| binary | 4.0* / 4.0* / 4.0* / 8.0 |

\*The binary grid started at n=8, so these values come from the old n/2 convention (see TRACK1_TIGHT_BOUND §2).

### 4.3 Weight-derived bounds (all pre-registered; gate: PASS if within 2×, KILL if beyond 5×)
| candidate | prediction | empirical | ratio | verdict |
|---|---|---|---|---|
| C1 linear-reach LP | 4.0 / 5.7 / 4.8 / 6.4 / 6.0 (L2/3/4/16/256) | 6.67 / 11.43 / 12.0 / 17.6 / 17.6 | 0.34–0.60 | falsified as a bound (counterexamples at every level) |
| C2e effective rank (k_eff = 257) | 16.5 / 26.1 / 32.9 (L2/3/4) | 6.67 / 11.43 / 12.0 | 2.28–2.74 | INCONCLUSIVE |
| B1 margin-Lipschitz packing, d = 768 | 250.6 | 36.0 (S fp32) | 6.96 | KILL |
| B1e, d = k_eff = 257 | 150.4 | 36.0 | 4.18 | INCONCLUSIVE |
| B2 second-order reach | ≥ 40 at L2 (8/8 feasible up to n = 40; κ ≈ 1e5–4e6, slack ≈ 1.7e5–1e7) | 6.67 | ≥ 6.0 | KILL (vacuous) |

B1 inputs:
- 81 solutions with positive CPU-fp32 margin; 44 discarded.
- R = max ‖x*‖ = 29.6.
- Median certified radius ρ is about 0.0017–0.0043 across n = 12–36.
- Median margin 0.31; median Lipschitz constant 125.

### 4.4 Mamba-130M soft-vector sweep (kernel `track1-access-kg3m-20261127-e1e2`)
STATUS: COMPLETE 22:38 EST (prereg KG3 sha b581e9b4…). The fast scan matched the HF reference on the GPU (rel 1.6e-5, argmax agree 1.0). Protocol: paper optimizer, 3000 steps, fp32, 8 uniform-token targets per cell.

| m | per-cell success (n: successes/8, steps used) | n50 |
|---|---|---|
| 1 | n8 8/8 (935); n12 8/8 (1664); n16 8/8 (2602); **n20 6/8, CUT at 2788 of 3000 steps** | never crossed 0.5 → n50(1) > 20 |
| 2 | n16 8/8 (1573); n24 8/8 (1779); **n32 2/8, CUT at 1074 of 3000 steps** | 29.3 as computed by the kernel, but the n32 point is a cut lower bound, so only n50(2) ≥ 24 is solid |
| 4, 8 | never started (deadline) | — |

- **G_mamba = INCONCLUSIVE (compute-truncated).** r_4 and r_8 are unmeasured, so the m* ≈ 158–912 prediction is untested.
- **Cause.** Throughput was about 0.6 s/step at n=20 with 8 rows on a T4 (our checkpointed associative scan, fp32).
- **What this shows.** With m=1 → 2, n50 rises from > 20 to ≥ 24. That is consistent with growth but cannot separate linear growth from saturation.
- **Follow-up.** KG4 (prereg v2, sha 5efa74f0…) re-runs Mamba on GloVe-word targets with m = 1, 2, 3, … and a 180-min deadline.

### 4.5 Precision as a standalone methodological point (KG3 data; KG4 adds per-m numbers)
| protocol | spec | targets accessible under autocast → also passing fp32 | fail rate | n50 autocast → n50 fp32-eval |
|---|---|---|---|---|
| replica P | fp32 | 30 → 23 | 23.3% | 25.6 → 24.8 (−3%) |
| strong S | fp32 | 34 → 27 | 20.6% | 36.0 → 34.0 (−6%) |
| P and S | binary L=2 | 18 → 18 (each arm) | 0% | unchanged |

- By solution (every verified target-and-restart pair, fp32 spec, both arms), 44 of 125 (35%) have non-positive fp32 margin on CPU.
- The failures concentrate near the 0.5 crossing (e.g. S n32: 8 → 5) and vanish for the coarse binary grid.
- **Inferred effect on the Oral's numbers (inference, not measured on their code).** The Oral trains and scores under fp16 autocast, so its n50 is the "autocast" column. At m=1 on Pythia-160M with uniform tokens, the fp32-qualified n50 would be about 3–6% lower. That is small next to the 1.27–1.41× search effect. Per-m numbers will come from KG4 (succ_ac vs succ32).

### 4.6 Budget theory: restart/success-probability model (pre-registered 23:52:52 EST, sha c9c0b5d9…, before any KG4 output)
**Fit.** Fitted to KG3 Pythia fp32 data: replica arm plus the two lr-3e-2 restarts of the strong arm. Maximum likelihood with 60 target-bootstrap refits; `theory_budget/`.

**Fitted parameters.**
- Per-target thresholds have sd ω = 8.6 tokens (CI 7.4–9.4), while the within-target width is s = 0.026.
- Eventual success is therefore almost a per-target property: restarts are nearly perfectly correlated.
- Protocol shifts the threshold centre: c_replica = 29.2 and c_strong = 34.8 tokens.

**Saturation predictions.**
| protocol | budget | predicted n50 | measured (KG3) |
|---|---|---|---|
| replica | B → ∞ | 31.0 | — |
| strong | B → ∞, R = 2 / 4 / 16 | 37.0 / 37.3 / 37.4 (CI for R=2: 36.4–38.6) | — |
| replica | B = 3000 | 26.5 | 25.6 |
| strong (S2) | B = 4000 | 32.1 | 35.0 (S2-only; non-monotone curve) |

**Predictions for KG4.**
- P = slope_strong / slope_replica = **1.21 (90% CI 1.16–1.28)**. That predicts G_oral INTERMEDIATE, just above the ROBUST line.
- Model transfer counts as confirmed if the observed P is in [1.10, 1.35].
- Discordant-restart fraction ≤ 0.40 (KG3 analogue: 9/33).
- The Mamba prediction is the null: Q = 1.

**Implication if confirmed.** Most of the measurable search effect is fixed by the protocol's threshold centre. Extra restarts are nearly useless and budget saturates by about 4000 steps. A converged n50 is cheap to obtain: one well-tuned run per target.

## 5. What must still be true before this is a paper (honest)
1. **Effect size.** The pre-registered ≥1.5× was not met (1.27–1.41×), so the "optimizer-limited" headline must be softened to "search-dependent by about 30–40%". The numerics effect (35% of certificates fail in fp32) may be the sharper, more surprising half.
2. **Generality.** Only Pythia-160M and Mamba-130M so far. At least 3 architectures and sizes are needed, plus the m-sweep at R = 4, to show the Oral's slope ratio (Table 1, 5–10×) actually changes.
3. **Targets.** The Oral's "random" targets are tokenized GloVe words. Ours are uniform token ids. Its PG19 setting is untested by us.
4. **Stronger families.** Saturation is relative to our family S. A different search (e.g. discrete or GCG-style, or a larger R) could move n50 again. "SATURATED" means only "converged within S".

## 6. Contribution list (each claim mapped to its evidence)
- C1. Protocol audit of the anchor (§1). Source: paper App. G.3 plus repo files.
- C2. Budget-converged, numerics-qualified n50 definition and stopping rule (§2).
- C3. Measurement showing a 1.27–1.41× search gap and saturation under S (§4.1).
- C4. 35% of fp16-autocast certificates fail in fp32 (§4.1 and B1 data).
- C5. Negative results: four pre-registered weight-derived refinements fail the 2× gate (§4.3). This is useful as a "the counting exponent is not the bottleneck" result together with Theorem A.
- C6. SSM ceiling theory: Theorem C plus the m-sweep test (§4.4).

## 7. Files
- `track1_accessibility/kaggle_out_kg3p/` (results.json, worker*.json, sol_*.pt, log)
- `track1_accessibility/kernel_kg3/KG3_PREREG.json`
- `track1_accessibility/tight/{B1B2_PREREG.json, b1_results.json, b1_log.txt, b2_results.json, b2_log.txt, C2_PREREG.json, c2_results.json, c1_results_*.json}`
- `track1_accessibility/kaggle_out_kg2/`
- `TRACK1_TIGHT_BOUND_20261127.md`

## [Result inserted 2026-11-28 03:20 EST] KG4p: Oral slope is robust to search strength
Under the Oral's own random-target recipe (Pythia-160M, fp32-rechecked exact match), a stronger optimizer raises n50 by 14-27% at every m, but the n50-vs-m slope only rises 1.145x (29.5 -> 33.8 tokens per vector): ROBUST by the frozen 1.2 threshold. The pre-registered restart/budget model predicted 1.209 (90% CI 1.161-1.275); the observed value sits just below that CI but inside the frozen confirmation band. Consequence for the narrative: the Oral's 5-10x theory/empirics gap is NOT explained by weak search; search strength moves the intercept, not the slope. Caveat: n50 barely grows from m=4 to m=5, so the linear-slope summary needs a saturation check.
Saturation note (post-hoc, 2026-11-28 04:15 EST): increments in n50 shrink at m=5 (replica +1.1, strong +7.2). A saturating fit beats the linear one on SSE (173 vs 597 replica; 202 vs 1094 strong) with 5 points, so this is a hypothesis, not a result. The robustness verdict does not depend on it: the m=1..4 slope ratio is 1.152.
