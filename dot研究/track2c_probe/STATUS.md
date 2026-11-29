# Track 2C STATUS (EST)
- 21:35 prereg frozen: PREREG_2C.json; 40 problems in probe_problems.json.
- 21:37 phase A kernel track2c-probe-a-20261127-416a built; push retry loop (GPU limit 2 reached) -> launch_a.log
- 21:58 analyze_a.py written + validated on synthetic planted-signal data (recovers planted F2 signal, F1/F3 ~0.5). body_b.py (phase B probe-twisted SMC, adaptive resampling, KV-cache reorder) CPU toy check: SMC 0.281±0.040 vs MC 0.344±0.048 (z≈1.0), resampling path exercised.
- Phase A push still blocked: Kaggle 2-session limit held by track1-access-kg3m and track3-dsf-kg1 (retry every 3 min, launch_a.log).
- 22:22 still blocked by GPU session limit (try 16). Phase B builder build_b.py ready (runs only if gateA PASS).
- 22:27 report sec 6 written; phase A still blocked (try 17+).
- 23:39 phase A RUNNING (per parent). Writing paper draft on CPU.
- 23:40 TRACK2_PAPER_DRAFT.md written.
- 23:50 CPU side-check: a length-based early-kill shortcut is ruled out. Correct rollouts are long too (pair-1739 correct ntok 687-975; pair-751 537-919; 6/8 and 10/24 of the hits are >800 tokens).
- 00:12 phase A COMPLETE (00:08 EST), collected a_out/.
- 00:25 gate-A CV running in parallel (cv.log); first serial attempt timed out at 760s with no output (compute only, no result).
- 00:29 gate A computed -> gateA_result.json (see report).
- 00:30 GATE A KILL recorded (report sec 7). Sanity check: same features predict short-finish at AUC 0.701. Next angle: resolution profile R(tau) via branching (report sec 8).
- 00:31 PREREG_2D_RESOLUTION.json frozen (8 problems, M=32, K=8, tau 128/256/512).
- 00:32 2D kernel track2d-resolution-20261128-be50 push via retry loop (launch_d.log).
- 00:33 analyze_d.py validated on synthetic (recovers R≈0 / 0.18 / 0.32-0.49 for planted spreads). Paper draft sec 4 updated with KILL. 2D push still blocked (GPU limit).

## Track 2D collected 2026-11-28 07:25 EST (parent inline). analysis: d_analysis.txt, d_per_problem.txt
Coverage: 5/8 problems (worker0 CUDA OOM on pair-1695 at tau=512 after pair-741; worker1 did 4). Moderate-p problems only (phase-A 8-40/64).
Pre-registered verdict: LEARNABILITY_BOTTLENECK. median R(128)=0.15, R(256)=0.40, R(512)=0.83; median AUC_ceiling(256)=0.83 (>=0.75), (512)=0.94. Problem-bootstrap CIs very wide (R(256) [0.01,1.01]), n=5.
Confound check: no prefix finished before tau=128/256 in any problem; at 512 finished = 0,14,2,32,1 of 32 -> R(512) partly reflects already-written answers (pair-1207 all finished). tau=256 evidence is clean.
Heterogeneity: R(256) per problem 0.01, 0.86, 0.30, 1.01, 0.40 -- pair-741 unresolved until >256, pair-1207 decided by 128.
R slightly >1 (1.03) = estimator noise of the bias-corrected variance.
EXPLORATORY (not prereg), explore_vhat_probe.py: ridge on single-position hidden state at tau (3 layers), leave-one-problem-out, target V-hat: pooled Spearman -0.10..0.09, within-problem median -0.12..0.18 -> linear single-vector probe cannot read the resolved signal (only 128-160 training prefixes).
Interpretation: success is largely decided by ~256 tokens on these problems (outcome signal exists), but it is not linearly in the last hidden state; candidate next: probes over the prefix trajectory / self-consistency of short rollouts as the cheap signal, re-gated vs this ceiling; and rare-p problems untested.
