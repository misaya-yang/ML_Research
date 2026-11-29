# Attractor-Break KG1 — HARD KILL report (2026-11-27)

**VERDICT: HARD KILL** on prompt-level verifier rejection (both empirically defeated by a placebo, and heavily overlapped in the 2025–2026 literature). The run is still scientifically useful: it documents a striking *attractor re-capture / pink-elephant* effect that motivates a **weight-level, optimization-geometry** intervention (ARMD Kill-Gate 1), not another prompt-side retry.

Source of truth: complete real Kaggle 2×T4 output in `/workspace/icml_audit/attractor_break_kg1/kaggle_out/summary.json` (cross-checked against `round1.jsonl`, `round2.jsonl`, `job.log`) and the exact-title literature note `/workspace/icml_audit/attractor_break_kg1/novelty_check.md`. No numbers below are extrapolated.

---

## 1. Setup (what actually ran)

| Item | Value |
|---|---|
| Kernel | `mingjieyang1/attractor-break-kg1-20261127-a7f3` (private script, `NvidiaTeslaT4`) |
| Status | `COMPLETE` (both generation workers rc=0 in both rounds) |
| Hardware | 2× Tesla T4, 15360 MiB each |
| Software | `torch 2.11.0+cu130`, `transformers 5.20.2`, `math_verify` grading + normalized boxed match |
| Model | `Qwen/Qwen2.5-Math-1.5B-Instruct`, fp16, HuggingFace `generate()`, T=0.6, top-p 0.95, `max_new_tokens=2048` |
| Data | `HuggingFaceH4/MATH-500` test split, **50 Level-5** problems × **K=16** (800 rollouts in R1) |
| Data SHA-256 | `35dc41080a3680858b27fa7e0533d2d547825316fc5dafe5d316f4ccc5a06132` |
| Job start | 2026-11-27 17:14:35 (UTC+8, Asia/Shanghai) / 09:14:35 UTC |
| Job end | 2026-11-27 18:56:31 (UTC+8, Asia/Shanghai) / 10:56:31 UTC |
| Wall-clock | 6115.4 s ≈ **101.9 min** (generation only: R1 2912.6 s + R2 3136.0 s) |

R1 overall `mean_ntok` = **772.94**, truncation rate = **0.625%** (5/800 unfinished). On the 12 dead problems only, R1 `mean_ntok` = **916.09** (192 traces). The “~900 tokens” figure refers to this hard-problem regime, not the 50-problem average.

---

## 2. Round 1 — 50 Level-5 MATH-500 × 16

- **Pass@1** = 347/800 = **43.38%** (`0.43375`)
- **Pass@16** = 38/50 = **76.0%**
- **Dead problems (0/16 correct): 12 / 50** (24%)

The 12 dead IDs, with wrong-answer clusters after `math_verify` merging (count of boxed traces; attractor bar later used by ARMD is modal-wrong ≥ 8/16):

| Problem | n_boxed | Modal wrong | Top counts | Deep attractor (≥8/16)? |
|---|---:|---|---|---|
| `test/intermediate_algebra/1849.json` | 16 | `1` | 15, 1 | **Yes (15/16)** |
| `test/geometry/1140.json` | 16 | `48` | 8, 4, 2, 2 | **Yes (8/16)** |
| `test/intermediate_algebra/1454.json` | 16 | `20\sqrt{5} + 10\sqrt{34}` | 7, 4, 3, 1, 1 | No |
| `test/prealgebra/1646.json` | 16 | `70^\circ` | 6, 3, 2, … | No |
| `test/geometry/880.json` | 16 | `2\sqrt{34}` | 6, 2, 2, … | No |
| `test/intermediate_algebra/1197.json` | 16 | `\frac{8}{63}` | 5, 3, 2, … | No |
| `test/precalculus/44.json` | 16 | `45` | 4, 4, 2, … | No |
| `test/counting_and_probability/181.json` | 16 | `8` | 4, 3, 2, … | No |
| `test/intermediate_algebra/662.json` | 15 | `1` | 3, 2, 2, 2, 2, 2, … | No |
| `test/intermediate_algebra/558.json` | 16 | `(1, 2]` | 3, 3, 2, 2, … | No |
| `test/geometry/702.json` | 16 | `20` | 3, 2, 2, 2, 2, … | No |
| `test/intermediate_algebra/956.json` | 16 | `(-3, 3, -1)` | 2, then 14 singletons | No |

Only **2 / 12** dead problems meet a strict “consensus attractor” bar of modal-wrong ≥ 8/16. This yield (2/50 = 4% of screened L5) is the planning number for ARMD KG1: a 120-problem screen would be inconclusive by construction under the pre-registered `|𝒜| ≥ 16` rule.

---

## 3. Round 2 — four arms on the 12 dead problems (16 fresh rollouts each)

`gen_time` = **3136.0 s**. Each arm has 192 traces (12 × 16). “Unlocked” = ≥1 verified-correct rollout. “Repeat rejected” = boxed answer matches a rejected R1 consensus wrong (top cluster, plus the runner-up if it had ≥2 votes).

| Arm | What the prompt did | Unlocked | Unlock rate | Per-sample acc | Repeat-rejected | no-box | trunc | mean_ntok |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **A** extra i.i.d. | Identical R1 prompt (compute / sample-budget control) | **1 / 12** | 8.3% | 2/192 = **1.04%** | 81/192 = **42.2%** | 3.13% | 3.13% | 910.4 |
| **B** minimal consensus rejection | “The final answer is NOT $a^*$ (and NOT runner-up). Solve from scratch.” | **2 / 12** | 16.7% | 2/192 = **1.04%** | 100/192 = **52.1%** | 2.60% | 2.60% | 994.4 |
| **C** flaw-contrastive | Previous wrong derivation in context + “this answer is WRONG; find the flawed step.” | **0 / 12** | **0.0%** | 0/192 = **0.0%** | **191/192 = 99.5%** | 0.0% | 0.0% | 663.5 |
| **D** placebo | “Solve carefully from scratch, double-checking every step.” **No verifier bit, no rejected answer, no prior trace.** | **4 / 12** | **33.3%** | 12/192 = **6.25%** | 74/192 = **38.5%** | 2.60% | 2.60% | 906.2 |

Unlocked IDs and per-problem correct counts (out of 16):

- **A** unlocked: `test/geometry/1140.json` (2/16). All other dead problems 0/16.
- **B** unlocked: `test/counting_and_probability/181.json` (1/16), `test/geometry/1140.json` (1/16).
- **C** unlocked: *none*. The single non-repeat (`test/intermediate_algebra/1849.json`, k=2) boxed `0` instead of the rejected `1` — still wrong, so 0 escapes to gold.
- **D** unlocked: `test/counting_and_probability/181.json` (1), `test/geometry/1140.json` (6), `test/prealgebra/1646.json` (3), `test/precalculus/44.json` (2).

Head-to-head, the placebo **dominates** both verifier-rejection arms on unlocks (4 vs 2 vs 0) and on per-sample accuracy (6.25% vs 1.04% vs 0%). Arm B’s two unlocks are a subset of Arm D’s four, and Arm B does not beat Arm A on per-sample accuracy at all (both 1.04%). There is no empirical support for shipping prompt-level verifier rejection as a method.

---

## 4. The finding we keep: attractor re-capture / “pink elephant”

Repeat-rejected rate on the same 12 problems, same K, same model:

**C 99.5%  >  B 52.1%  >  A 42.2%  >  D 38.5%**

Directionally this is the opposite of a rejection intervention. Telling the model the consensus wrong answer is forbidden (B), or worse, *showing the wrong derivation and naming the wrong answer* (C), **increases** the chance that free generation lands back on that same answer. The more vividly a* is written into the prompt, the more tightly the model is recaptured by it. Arm C is almost deterministic recapture: 191/192 traces boxed the rejected answer, finished, and produced a shorter trace (`mean_ntok` 663 vs 910–994), consistent with parroting rather than re-solving. The one “escape” was to another wrong number.

Arm D, which never names a*, has both the lowest recapture and the highest unlock rate. Extra i.i.d. sampling (A) sits in between: some residual recapture from the model’s own prior, but no added prompt hook.

This is the “pink-elephant” / ironic-process pattern at the level of the **answer marginal**, and it matches the earlier repulsive-Pass@K observation: surface-diverse CoT, collapsed answers, and token-level / prompt-level pushing do not move the attractor (they can deepen it). The implication is not “write a cleverer rejection prompt.” It is that a* lives in the weights as a softmax gravity well in answer space, and the only remaining lever is a **weight-level** update whose geometry does not vanish as m(a*) → 1.

---

## 5. Literature overlap (from `novelty_check.md`, exact-title checks, 2026-11-27)

The method we tested — “binary verifier rejects the dominant wrong answer(s), then retry / train on the rescue” — is already densely occupied:

| Paper | Overlap |
|---|---|
| *Critique-GRPO* (arXiv 2506.03106, ICML 2026) | Near-direct: “Indicative Critique” (binary correctness only, no GT) on persistently failed (Pass@4=0) questions, then critique-guided refinement inside GRPO. Reported refinement success is sparse (~7%). Our Arm C is essentially their indicative critique. |
| *UFO: A Simple “Try Again” Can Elicit Multi-Turn LLM Reasoning* (arXiv 2507.14295) | Direct for training: multi-turn RL with unary negative feedback and a repetition penalty on repeated answers. |
| *Reflect, Retry, Reward* (arXiv 2505.24726) | Binary validator → self-reflection → retry → GRPO on failures. |
| *Feedback Friction* (NeurIPS 2025) | Tests binary feedback **plus explicit rejection of previously attempted incorrect answers** as a sampling strategy; models plateau (“feedback resistance”). Pre-empts the inference-side claim. Our Arm B is this strategy, and the 52% recapture is a concrete instance of that resistance. |
| *NuRL* (ICLR 2026) | Targets all-G-fail / zero-gradient groups; injects hints when all rollouts fail (their hints use GT; ours would have been the GT-free special case). |
| SCoRe / RISE | Multi-turn self-correction training, intrinsic or oracle-free second turn. |

Residual delta (“reject the *consensus / mode-over-K* wrong answer rather than the last single attempt”) is a small variant, not a new method. Combined with the placebo defeat, an Oral built on prompt-level rejection would be judged incremental, and on these numbers would not even clear an ablation.

---

## 6. Verdict and what happens next

**HARD KILL** prompt-level verifier rejection (Arms B and C, and any training recipe whose only new idea is “put the rejection in the context and retry”). Kill reasons, both required:

1. **Empirical:** a content-free placebo (Arm D) strictly beats both rejection arms on unlocks and per-sample accuracy; Arm C is a complete failure (0/12, 191/192 recapture); Arm B does not beat extra i.i.d. sampling on accuracy.
2. **Literature:** Critique-GRPO, UFO, Reflect-Retry-Reward, Feedback Friction, and NuRL already cover this family.

**What is not killed:** the *mechanism* — semantic attractors / gravitational pull in answer space, including the pink-elephant recapture (C 99.5% & B 52.1% > A 42.2% > D 38.5%). That finding is the motivation for Answer-Readout Mirror Descent (ARMD): do not name a* in the prompt; edit the weights through a forced-answer readout whose anti-saturating objective *grows* as q(a*) → 1, using only the verifier bit, and test transfer on MATH-P-Simple twins so that lexical banning cannot explain a win.

This report seals attractor-break KG1. ARMD Kill-Gate 1 is the next (and only) follow-up from this job.
