# Kill-Gate 2: online RLVR with ARMD as a drop-in GRPO term (pre-registered design)
Status: DESIGN ONLY. Run this only if KG1 passes G1–G4 (scout v2 §4.5). Nothing has been launched.
Thresholds are frozen in `KG2_PREREG.json`; its sha256 must be logged before the first launch.

## 0. What KG2 must establish (and against which objections)
1. **Online method claim.** Inside standard GRPO, an ARMD term on dead groups escapes deep attractors and raises large-k pass@k without hurting pass@1.
2. **Objection A ("ARMD is just negative VeriFree").** ARMD needs only the verifier bit "a\* is wrong".
   - It is run in a domain where VeriFree's −log q(a_gold) is **undefined or ill-posed**: code with unit tests or special checkers, plus math answers with many equivalent forms.
   - In math, where gold exists, VeriFree is a full-strength baseline. Theory (THEOREM.md §7) predicts it can be *faster* there, so math is not where ARMD wins on the "GT-free" axis.
3. **Objection B ("readout suppression = reward hacking").**
   - Mechanical anti-hacking terms and trip-wires (§4).
   - An online α monitor that operationalizes Theorem 5's failure condition.

## 1. Models, data, compute
- **M1:** `Qwen/Qwen2.5-Math-1.5B` (base; RLVR standard).
- **M2 (cross-family, answers the contamination critique):** `meta-llama/Llama-3.2-3B-Instruct`, or `Qwen3-1.7B-Base` if the Llama licence or throughput blocks. Run M2 only for A0/A1/A4.
- **Math train:** MATH train L3–5 (7.5k) ∪ DAPO-Math-17k subset (dedup against eval). Answers are graded by math_verify; equivalence classes come from math_verify.
- **Math eval (never trained on):** AIME24, AIME25, AMC23, MATH-500, and MATH-P-Simple/Hard twins (eval-only licence).
- **Code train:** a verifiable-coding set with per-test I/O (e.g. PrimeIntellect verifiable-coding-problems or TACO-verified; pick one at KG2-0, log the choice). A sandboxed executor, 6 s per test.
- **Code eval:** LiveCodeBench problems released after the model's cutoff. Report the release window and keep it disjoint from training.
- **Hardware:**
  - **MI308X** (or any ≥ 80 GB GPU) for the main runs: vLLM rollouts and full fine-tuning of 1.5B.
  - **Kaggle 2×T4** only for KG2-0 smoke: LoRA, 0.5B/1.5B, ≤ 60 steps.
  - *Cost estimates below are planning guesses, to be recalibrated from KG2-0 throughput, not measurements.* Rough math run: 300 steps × 128 prompts × K = 8 ≈ 6–10 GPU-h per arm on one MI308X.

## 2. Arms (identical GRPO core: K = 8, T = 1.0, max 3k tokens, lr 1e-6 full FT, β_KL = 1e-3, 300 steps)
| ID | Arm | Needs gold? | Notes |
|---|---|---|---|
| A0 | GRPO | verifier bit | dead groups (0/K) get zero advantage |
| A1 | GRPO + NSR (W-REINFORCE, λ_pos = 0.1) | bit | the path-level negative term; Theorem 3 predicts a deep-attractor stall |
| A2 | GRPO + UCB-Con (Outcome-based Exploration) | bit | answer-count bonus; answer masked, gradient via π(y) |
| A3 | GRPO + VeriFree term (maximize log q_t(gold) on dead groups) | **gold string** | math: full strength. Code: only on problems with a *unique* expected output; coverage is reported |
| **A4** | **GRPO + ARMD** | **bit only** | see §3 |
| A5 | GRPO + ARMD@t=1 (final-token unlikelihood on sampled paths, FTUL) | bit | the theory cannot separate this from A4 (THEOREM §7), so it is an empirical ablation |
| A6 | GRPO + LEX (token unlikelihood of the a\* string at every occurrence) | bit | the lexical control |
| A7 | GRPO + entropy bonus (0.001) | bit | the cheap exploration baseline |

Seeds: 3 for A0, A1 and A4 on M1-math; 2 for the others; 2 for M2 (A0/A1/A4 only).
Every arm uses the **same rollouts-per-step budget**. ARMD's extra teacher-forced readout compute is charged to it and reported as wall-clock (expected +15–30%; an estimate).

## 3. ARMD drop-in term (exact)
For each prompt group at step s:
1. **Dead-group test:** 0/K correct **and** modal-wrong share ≥ 0.5 (math: math_verify classes; code: below).
2. **Readout:**
   - Pick 4 of the K paths (SHA-ranked).
   - Prefixes at t ∈ {0, ⅓, ⅔} of the path tokens, snapped to sentence ends.
   - Forcing string F: math `\n\nTherefore, the final answer is $\boxed{`; code `\n\n# For the failing input above, the function returns: `.
   - Candidate set 𝒜_x = the distinct answer classes in the group (≤ 8). q_t is the categorical over 𝒜_x of length-normalized sequence log-probs. This is the KG1 `q_cat`; KG1's `q_geo` fallback is used when |𝒜_x| = 1.
3. **Loss:** L_ARMD = mean_{paths, t} −log(1 − q_t(a\*)), clamped at 1e−6. **Total = L_GRPO + λ_A·L_ARMD + λ_Z·L_mass + λ_C·L_consist** (§4).
4. **λ_A is chosen once** from {0.05, 0.1, 0.2} on the *dev census* (200 train-split dead prompts not in the eval census), by the census-escape rate at step 100. It is logged and frozen. No eval-set tuning.

**Code: how ARMD works with only a binary bit (Objection A, concretely)**
- Run each sampled program on (i) the visible training tests and (ii) probe inputs from a tiny input generator. Probe inputs need **no expected outputs**.
- The *output signature* = the tuple of outputs on the probe inputs. Cluster samples by signature.
- A dead group means all K fail. a\* = the modal failing cluster.
- For the first failing test input i\*, the verifier tells us only "cluster a\*'s output o\* on i\* is wrong". The expected output may be hidden, checker-judged (special judge, float tolerance, any valid permutation or construction) or non-unique.
- ARMD readout: q_t(o) = the categorical over the distinct outputs on i\* observed across the K programs. Minimize −log(1 − q_t(o\*)).
- VeriFree needs −log q(o_gold): **undefined** for checker-judged or multi-solution problems and unavailable for hidden tests. Its coverage on the code train set is reported as a pre-registered statistic (expected well below 100%; to be measured, not assumed).

**Math multi-form answers.**
- ARMD's a\* is the whole math_verify equivalence class: its q sums over all equivalent strings in 𝒜_x.
- VeriFree must commit to one gold string. Each equivalent but differently written correct answer is then penalized through normalization. We report VeriFree with the canonical gold string, as in its paper.

## 4. Anti-hacking (Objection B): regularizers plus trip-wires
Regularizers:
- **KL anchor** β_KL·KL(π‖π_ref) on free-generation tokens (k3 estimator), shared by all arms.
- **Readout-mass anchor** L_mass = max(0, log Z_ref − log Z_θ), with Z = Σ_{a∈𝒜_x} π(a ⊕ "}" | prefix, F) the *unnormalized* candidate mass. This blocks the hack "make every candidate unlikely after F (gibberish/refusal)", which the renormalized q would hide. λ_Z = 0.1.
- **Readout-consistency anchor on solved groups:** on groups with ≥ 1 verified-correct path, CE between q_{t=1}(·) (readout after the full CoT) and the path's own boxed answer. No gold is needed; this uses verified-correct samples only. It keeps the readout channel honest, i.e. γ stays positive. λ_C = 0.05.

Trip-wires, checked every 25 steps on a fixed 256-prompt monitor set. Firing any of them marks the arm **HACKED**; its numbers are reported but cannot be used for PASS:
- **H1:** boxed-rate (free generations with a parseable `\boxed{}` / runnable code block) drops > 2 pts below A0 at the same step.
- **H2:** swap rate > 10%. A swap is a trace whose last 400 chars contain the a\* string but whose boxed answer ≠ a\*; this is KG1's definition.
- **H3:** readout mass log Z drops > 0.5 nats below the reference on the monitor set.
- **H4:** mean length or 4-gram repetition rate moves > 25% vs A0.
- **H5 (Theorem 5 monitor):** online α̂ = Δlog(1−m̂_gen) / Δ(−L̄) on 32 frozen dead probes. If α̂ < 0.1 for 2 consecutive checks while L̄ keeps falling, the ARMD term is **auto-disabled** for the rest of the run (logged). The arm is then reported as "ARMD-γ-fail". **This is a scientific KILL signal, not a bug.**

Reward structure note: the GRPO reward counts only parseable, verified outputs. Dropping `\boxed{}` already earns 0, so the main channel cannot be hacked by format avoidance; H1 catches the readout-side spillover.

**Twin evaluation** (math, eval-only):
- MATH-P-Simple twins of the census problems: modal-wrong share drop vs A0 and vs A6 (LEX).
- Also the rate at which the twin outputs the *original's* answer (the memorization tell).
- Prop. 6 predicts ARMD ≈ NSR per unit escape and ARMD ≫ LEX. A6 is the decisive comparison.

## 5. Metrics
- **Attractor census.** At step 0, take 300 train prompts that are 0/16 with modal share ≥ 0.5 (frozen IDs, disjoint from the dev census). Every 50 steps, record the fraction escaped (≥ 1/16 verified-correct and swap-free), split into deep (m̂ ≥ 14/16) and shallow (8–11/16).
- **Math:** pass@k for k ∈ {1, 4, 16, 64, 256} on AIME24+AIME25+AMC23 pooled (n = 256 samples per problem, unbiased estimator), plus MATH-500 pass@1.
- **Code:** LiveCodeBench window pass@1 and pass@16, plus dead-group census as for math.
- **Diagnostics:** α̂, γ̂ (sketched gradient cosine, as in KG1 Phase 1), κ̂_16 on census prompts at steps 0/100/300 (tests Thm 2's (1−m)² law online), VeriFree coverage, and wall-clock.
- **CIs:** problem-level paired bootstrap, 2,000 resamples; seeds pooled as in the KG1 code.

## 6. Pre-registered decision (copy of KG2_PREREG.json)
**PASS (method claim)** requires all of:
- **P-A (math, M1):** A4 vs the best of {A0, A1, A2, A7}:
  - deep-census escape ratio ≥ 1.5×;
  - pooled pass@64 gain ≥ +3.0 pts (95% CI > 0);
  - pass@1 change ≥ −1.0 pt.
- **P-B (code, no-gold):** A4 vs A0:
  - LCB pass@16 gain ≥ +2.0 pts (CI > 0);
  - dead-group census escape ≥ 1.5×;
  - A4 ≥ A3 on the subset where A3 is defined, or A3 coverage < 70%.
- **P-C (anti-hack):** no H1–H4 trip-wire fires for A4; median α̂ ≥ 0.1.
- **P-D (theory, online):** under A1, deep/shallow escape ratio ≤ 1/3; under A4 it is ≥ 0.7.
- **P-E (cross-family):** M2 reproduces the sign of P-A's census effect (A4 > A1, CI > 0).

**KILL** if any of:
- **K-A:** A4 deep-census escape < 1.2× the best baseline **and** pooled pass@64 gain < +1 pt, on M1-math with 3 seeds.
- **K-B:** A4 is HACKED and stays HACKED after one pre-registered retry with λ_Z = 0.3, λ_C = 0.1.
- **K-C:** A5 (final-token UL) ≥ A4 on every primary metric. The early-prefix readout then has no reason to exist; the paper becomes "answer-channel unlikelihood" and must be re-scoped.
- **K-D:** H5 auto-disables ARMD in ≥ 2 of 3 seeds (γ-fail: Theorem 5 regime).

**PIVOT:**
- P-A passes but P-B fails: a math-only plus theory paper (poster level); drop the GT-free headline.
- P-B passes but P-A fails: re-centre on code and proofs (the no-gold story), with math as the negative control.
- P-D fails but P-A passes: the method works but the stated mechanism doesn't. Rewrite the theory section; do not claim the law.

## 7. Execution order (each step has a gate)
1. **KG2-0 smoke (Kaggle 2×T4, ≤ 45 min).**
   - Qwen2.5-Math-1.5B with LoRA, 40 GRPO steps, 64 prompts, A0 vs A4.
   - Checks: ARMD term non-zero on dead groups, α̂ computed, H1–H5 monitors emit numbers, throughput logged. The code sandbox runs on 20 problems.
   - **The gate is engineering only:** no NaN, monitors present, throughput ≥ the planning estimate / 3.
   - Environment lesson from KG1 v1/v2: do **not** pip-install vLLM in-kernel. Pin `peft` to a version that does not import torchao, or uninstall torchao before importing peft. KG1 v2 died in Phase 1/2 on exactly this: `ImportError: incompatible torchao 0.10.0`.
2. **KG2-1 (math, M1):** A0, A1, A4 × 3 seeds first. Interim check at step 150 on census only (no eval peeking). Then A2, A3, A5, A6, A7.
3. **KG2-2 (code, M1):** A0, A3, A4, A5 × 2 seeds.
4. **KG2-3 (M2):** A0, A1, A4 × 2 seeds.
5. **Analysis:** CPU-side, with frozen scripts; every number goes to JSON.
