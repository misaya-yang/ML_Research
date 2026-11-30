# Track 1 STATUS (updated 2026-11-27 22:12 EST)
## Done
- Anchor protocol check DONE. Paper App. G.3: Adam, 3000 steps, lr 0.01, wd 0.01. Repo: AdamW betas (.9,.9), fp16, REPEATS=1, patience 500. No convergence analysis.
- KG3 Pythia `track1-access-kg3p-20261127-e1e2` COMPLETE, collected in kaggle_out_kg3p/.
  - fp32: P 25.6, S 36.0 (rho 1.41, INTERMEDIATE; SATURATED).
  - L2: P 7.33, S 9.33 (rho 1.27, INTERMEDIATE; SATURATED).
- B1 margin-Lipschitz DONE: 250.6 vs 36.0 = 6.96x KILL. B1e 150.4 = 4.18x INCONCLUSIVE. 44/125 GPU solutions have fp32 margin <= 0.
- B2 second-order DONE: KILL (L2 8/8 feasible at n=40 >= 5x6.67; kappa ~1e5).
- TRACK1_PAPER_DRAFT.md written; only the Mamba section 4.4 is pending (placeholder __MAMBA_STATUS__).
## Running
- KG3 Mamba `track1-access-kg3m-20261127-e1e2`, pushed 21:35 EST, hard cap about 62 min, so ETA about 22:40 EST.
## Next
- Collect to kaggle_out_kg3m/, fill draft section 4.4, final report.
- 22:15 EST: background auto-collector collect_kg3m.sh started (downloads the Mamba kernel when complete)
- 22:17 EST: draft section 4.4 marked RUNNING; returning to parent with slug and ETA
- 22:17 EST: new task (m-sweep slope test). Checking whether the paper has any Mamba claim
- 22:18 EST: CORRECTION found: the paper has NO Mamba experiments (Mamba is future work, l.73/623). The 5-10x is the theory/empirical slope ratio, transformers only (Table 1, PG19)
- 22:19 EST: generated 12 GloVe-word target strings (repo vocab_100k, seed 1337, Pythia==Mamba tokenizer verified) -> kernel_kg4/glove_targets.json
- 22:20 EST: wrote kernel_kg4/run_template.py (KG4 m-sweep, replica vs strong, fp32-latch)
- 22:20 EST: KG4 prereg frozen (KG4_PREREG.json), kernels rendered
- 22:26 EST: KG4 CPU smoke PASS (both modes, plumbing and deadline guard OK)
- 22:26 EST: KG4 push loop started (kernel_kg4/pushloop.sh; slugs in SLUG_KG4.txt)
- 22:27 EST: KG3 precision table -> tight/precision_kg3.txt
- 22:27 EST: corrected draft: S per-target precision is 34->27 (not 42->34)
- 22:38 EST auto-collector: mingjieyang1/track1-access-kg3m-20261127-e1e2 has status "KernelWorkerStatus.COMPLETE"; outputs in kaggle_out_kg3m/ (draft section 4.4 still to fill)
- 22:39 EST: kg3m COMPLETE+collected: Mamba m=1: n8 8/8, n12 8/8, n16 8/8, n20 6/8 (CUT at 2788 steps); m=2: n16 8/8, n24 8/8, n32 2/8 (CUT at 1074 steps); m=4,8 never reached. G_mamba INCONCLUSIVE (compute-truncated). Throughput ~0.6 s/step at n=20 => KG4 Mamba as designed infeasible. KG4 pushloop STOPPED before any push to amend the prereg
- 22:45 EST: KG4 prereg v2 frozen (sha 5efa74f0...), mamba re-smoke done, push loop restarted
- 22:45 EST: draft section 4.4 filled with kg3m results
- 22:45 EST: draft section 4.5 (precision) added
- 22:50 EST: KG4 still queued (both GPU slots held by other threads: track2c-probe-a, track3-dsf-kg1). pushloop retries every 2 min for about 5 h; collect_kg4.sh auto-downloads when done
- 23:39 EST: kg4p pushed (see pushloop.log), status QUEUED (not RUNNING) at 23:39; kg4m push still retrying (slot limit); collect_kg4.sh alive
- 23:40 EST: (3) budget model fit_budget.py running (60 bootstraps) -> theory_budget/
- 23:42 EST: read exemplar analyses (Nondeterminism NeurIPS25 PER_PAPER l.78; Clean Slate l.561; RLVR l.1027; ICML #124 memorize l.1624; CROSS_VENUE sections 2, 3 and 8)
- 23:45 EST: (1) draft intro/discovery/definition rewritten (v2)
- 23:46 EST: (2) TRACK1_REVIEWER_ATTACKS.md written
- 23:52 EST: (3) BUDGET_THEORY_PREREG.json frozen BEFORE any KG4 output (kg4p QUEUED); predicted G_oral P=1.209 [1.161,1.275]
- 23:53 EST: draft section 4.6 (budget theory) added
- 23:53 EST: (4) kg4_gates.py ready (computes G_oral, G_ratio, theory P1, precision per m)
- 23:53 EST: REPORT to parent. kg4p QUEUED since 23:28 push (other threads hold both GPU slots); kg4m push retrying; collectors alive. ETA: kg4p done <=2h45 after it starts, kg4m <=3h15 after its push

## KG4p collected 2026-11-28 03:20 EST (parent, inline); gates in kg4p_gates_out.json
prereg sha 5efa74f0..., elapsed 9463 s, no errors. Pythia-160m, GloVe/vocab100k targets (Oral recipe, 12 strings).
n50 fp32 replica m1..5: 52.0, 97.4, 128.8, 164.8, 165.9 (slope 29.51)
n50 fp32 strong  m1..5: 60.3, 121.0, 163.0, 188.3, 195.5 (slope 33.78)
P = 1.145 -> G_oral ROBUST (<=1.2). Per-m ratios 1.16,1.24,1.27,1.14,1.18 (P3 band [1.10,1.35] holds for all m).
Budget theory P1: CONFIRMED by its frozen band [1.10,1.35], but observed 1.145 is BELOW the 90% CI [1.161,1.275] (model slightly over-predicts search gain).
autocast == fp32 n50 here (precision inflation 1.0).
Not a gate: n50 nearly flat m=4->5 in both protocols (replica +1.1, strong +7.2) -> linear-slope fit may be inappropriate at m=5; check before claiming linear capacity law.
KG4m (Mamba) still not run.
- 03:15 EST auto-collector: mingjieyang1/track1-access-kg4p-20261127-d96e mingjieyang1/track1-access-kg4p-20261127-d96e has status "KernelWorkerStatus.COMPLETE" -> kaggle_out_kg4p/

## Saturation check on KG4p (04:15 EST, CPU, post-hoc, not a gate)
n50 increments replica 45.4,31.4,36.0,1.1; strong 60.7,42.0,25.3,7.2.
Linear SSE 597/1094 vs saturating a(1-e^{-m/b}) SSE 173/202 (replica a=230,b=3.6; strong a=252,b=3.1). 2 params each; 5 points only.
Slope m1..4: replica 36.98, strong 42.61 -> ratio 1.152 (vs 1.145 on m1..5): ROBUST conclusion unchanged by the window.
Implication: a linear capacity law is a poor summary past m~4 for Pythia-160M on these targets; post-hoc, needs pre-registered m=6..8 test.
