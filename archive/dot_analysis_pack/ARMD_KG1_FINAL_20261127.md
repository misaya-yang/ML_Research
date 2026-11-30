# ARMD Kill-Gate 1 (Phase 1–3): final collection report, 2026-11-27

Kernel: mingjieyang1/armd-kg1-p123-20261127-4001 (private Kaggle notebook, 2× T4). Status: COMPLETE.
Ran 09:19–11:11 AM EST, about 6741 s wall time. Collected 11:24 AM EST.
Outputs: /workspace/icml_audit/armd_kg1_p123/kaggle_out/

## Verdict
**INCONCLUSIVE. This run cannot serve as the KG1 verdict.** The script output INCONCLUSIVE, and every gate (G1–G4, K1–K4) came out False.
- The reason the script gave ("Phase 0 bank |A| below pre-registered minimum") is itself a pipeline bug. The log says "SKIP PHASE 0 — reusing sealed artifacts attractors 22". But the run then did an L5 expansion: it screened 200 extra EleutherAI algebra problems, which took 5355 s, about 89 min. Rebuilding the bank from those gave only 9 attractors (5 train / 4 hold), which is below the threshold of 16, and that set inconclusive_bank=True. Phase 1 and the Phase 3 base evaluation still used the original 22 attractors (11/11).
- The real blocker: **all of Phase 2 crashed.** Only the nsr and armd arms started. At step 1, both had KL = NaN (nsr loss 0.0715, armd loss 0.8599). At step 2, every per-example loss was non-finite, so `torch.stack([])` threw (run.py:5628, "stack expects a non-empty TensorList"). rc=[1,1]. lexban and gold_readout never ran. Only a step_001 adapter was saved, and its lora_meta targets field is []. Phase 3 marked all 4 arms missing_adapter and generated nothing.
- Hunch, not yet verified: after the step-1 optimizer update, the LoRA weights became NaN/Inf (r=32, freeze_A=False, lr 1e-4, possibly fp16 overflow on T4), or the reference-KL computation produces NaN. Also, run.py:5628 does not guard the case where every loss is filtered out, so it crashes instead of skipping the step.

## Phase 1: gradient coherence (22 attractors; the only valid result)
- median cos_readout/cos_path ratio = **19.29** (≥5 holds; K1 threshold <2 is far off)
- median path coh = 0.046, median readout coh = 0.871
- fraction with path coh ≤ 0.02 = **0.136 (3/22)**; G1 requires ≥ 0.70 → **G1 = False**
- Problem cases: pair-968 has path coh −0.0006, so its ratio is capped at 1000. pair-994 has readout gradient = 0 (degenerate), so its ratio = 0. Neither affects the median.
- D1 mean q0: attractors 0.358 vs controls 0.499
- What it means in plain terms: the readout gradient is highly consistent across samples, but the path gradient is not near zero (typically ~0.03–0.06). So the pre-registered premise that "path gradients are almost incoherent" does not hold. K1 did not fire, and G1 failed on the frac_path condition.

## Phase 2: KL matching
None of the 4 arms has a KL value (all None); kl_matched_pm20 = False. Not evaluable.

## Phase 3 (base model only; no adapter arms)
- train_orig (11): mean escape 0.176, unlock 0/11, swap 0.034, acc 0
- hold_orig (11): mean escape 0.216, unlock 0/11, swap 0.028, acc 0
- MATH-P-Simple twins: n_problems = 0 (no twins found), so the twin transfer test is impossible
- solved controls (20): pass@1 0.956
- ARMD escape / unlock / held-out transfer / answer swap / control collateral: **no data**. No problems were unlocked, so there were no solutions to spot-check.

## Gates
G1 F (frac_path 0.136 < 0.70), G2–G4 F (no data), K1 F (ratio 19.3 ≥ 2), K2–K4 F (no data).

## Fixes needed before a rerun
1. Phase 2 NaN: add a NaN check after step 1, run the LoRA in fp32 or use bf16/autocast, lower the lr, and print the KL inputs. Make line 5628 skip a step when every loss is filtered out.
2. Turn off L5 expansion so the bank does not overwrite the sealed 22 attractors (this also saves ~89 min).
3. Twins: the current bank has no MATH-P-Simple twins, so the G3 twin condition cannot pass by construction. Pair the twins or revise the gate.
4. G1 has already failed on the 22 attractors (path coh is not ≈0). Before spending more compute, decide whether to keep the threshold or treat this as a G1 failure. Changing the threshold after seeing the result would be post-hoc.
