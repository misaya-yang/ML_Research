# MDG follow-up status (M4 Max, machineId a9228e6c-3b85-49ab-9297-42624ec104ea) — written 2026-11-27 ~04:40 BJT
Root: ~/paper_project/ICML_2027/results/local_runs/particle-mdg-20261127-followup/  (frozen particle-mdg-20261126/ untouched; only read)
M4 clock is US Eastern (EST = BJT-13h).

## STOPPED per user pivot (04:22 BJT)
- e3_mn/ small-M/N single-reward sweep: started 04:20:57 BJT (PID 73280), killed ~04:23 BJT after 2 runs. STOPPED.txt. Do NOT resume / do not use.
- e5_butterflies/: only common.py drafted; superseded by e7.

## E6 CIFAR decisive (RUNNING) — e6_unseen_cifar/
- PID 79779, launched 04:28:49 BJT; log logs/e6_run.log; results results/e6/k{k}_r{rep}_{arm}.json
- config configs/e6_frozen.json sha256 abc12667cf7ed3e88ea3c0bdd06667a8a98c33ce46141691b1f12431ab1e5eaa; held-out rewards configs/rewards_heldout.json (8 rewards from devbank; B = dev q99.5 -> ~2.25 bank hits/512)
- arms: mdg_win (frozen E2), doit_full (h=G,gamma=1,all steps, eta=M^-1/6), doit_full_notrunc, doit_paper (l*=L/2, tau=0.3, gamma=6), doit_win (MDG window), vasr_three; offline iid_N / reweight_bank / reweight_bank+iid_N / X+bank
- 16 reps x 8 rewards x 6 arms = 768 runs, ETA ~06:10 BJT at full MPS speed
- analysis: cd e6_unseen_cifar; source env.sh; $PY e6_analyze.py -> results/e6_summary.json (works on partial data)

## E7 Butterflies-128 decisive (PAUSED via SIGSTOP; auto-resumes when E6 exits) — e7_unseen_butterflies/
- PID 82624, launched 04:32:20 BJT; watcher resume_e7_after_e6.sh PID 83780
- config configs/e7_frozen.json sha256 182c88c48cabe9a40520c59339507fa8500c4647f544829ca25d118645e1000a
- dev 1024 -> reward rule (A q95, B q98.5 = 1.5% rare tail) auto-frozen to configs/rewards_heldout.json(+.sha256) before main
- 12 reps x 4 rewards x {mdg_win f=32 j<=8, doit_full_notrunc, doit_paper}; ~18 min/rep alone -> ~4h after resume
- analysis: adapt e6_analyze.py (pool feats in data/pool{rep}.npz 'feats'; truth = leave-rep-out)

## Prior art
- DOIT PDF /workspace/icml_audit/prior_art/doit.pdf (+doit_raw.txt); Alg.2 implemented in e6_unseen_cifar/dsamplers.py (docstring lists interpretation choices).

## E6 interim @04:46 BJT (21 units = 8 rewards x ~2.6 reps; NOT final)
- mdg_win+bank vs reweight_bank+iid_N: dTV -0.003 [-0.014,+0.008] (tie); RMSE A 0.87[0.69,1.13], B 0.89[0.65,1.22]
- online: mdg_win TV 0.127 vs iid_N 0.171 vs vasr 0.165; hits A 20.0 vs 3.9; rare B hits 0.9 vs 0.4 (ufB 0.9 vs 0.4); B-hit nearest-bank L2 18.8 vs iid 20.2 (new samples, not copies)
- DOIT (all 4 variants): importance ESS ~1; DOIT-native unweighted TV 0.76-0.92; doit_paper collapses onto B (27.4 B hits, 73% missed mass); doit_full nearly inert
- break-even vs fresh IID: K* < 1 for all bank methods (bank build 28.2 s for 512 traj; per-reward bank scoring 7 ms; MDG guidance overhead 16 ms/run vs UNet 7.3 s)

## Root-cause diagnosis (04:50 BJT; scripts e6_diag.py / e6_diag2.py, outputs results/e6_diag.json, e6_diag2.json; CPU-only, analytic noising of held-out IID endpoints, banks rep0-3)
(a) Bank target share is CORRECT, not skewed: bank nA ~24-29, nB ~2.5-3.2; tilted-weight share in bank A 0.83-0.90, B 0.08-0.12 (truth pi_B ~0.08). The target itself only wants ~8% B -> ideal sampler ~7.7 B of 96; mdg_win gets 0.9.
(b) Not a projection problem: AUC of bank log-h for B-vs-neither at f=8, f=4 and f=1 (full 3072-dim) are the same (j0..j10: 0.45-0.66 for hf_energy/sat_mean/center-border/green B; 0.80-0.91 only for bright_frac B, k5/k6).
    Real cause = decidability/coverage gap of a 512-point kernel bank: full-res kernel ESS ~185 at j5, ~5 at j10, ~1-2 at j>=13. While the kernel is broad (j<=10), fine-scale B features are not yet decided by x_t (post(B|true-B) ~= post(B|neither) for hf_energy B, e.g. k3 0.083 vs 0.084), so B pull = its ~9% bank share of a near-flat signal. When B becomes decidable (j>=16, AUC 0.7-0.8), the kernel has collapsed onto the single nearest bank image and a new trajectory's nearest image is almost never one of the 2-3 B points (post(B|neither) ~0.000).
    Empirical: mdg online B hits do not grow with bank nB (nB=2: 1.0, nB=4: 2.5, nB=5: 0.25).
(c) Implication: mode-balancing the bank weights can only help low-frequency B (k4/k5/k6: post(B|B) 0.23-0.65 vs post(B|N) 0.01-0.2 at j5-13), at IS-variance cost; for fine-scale B no reweighting of a 2-3-point kernel bank can help (fundamental). Candidate principled fix = hybrid twist: bank twist in high-noise window + local (DOIT/Tweedie-style) twist in low-noise window, exact weights; must be frozen and tested on a FRESH held-out reward batch (E6 rewards now used for diagnosis).

## E6 FINAL (16 reps x 8 held-out rewards = 128 units; DONE 17:05:32 EST = 06:05 BJT; results/e6_summary.json)
VERDICT: kill-test FAILED for guidance-on-top-of-cache. reweight_bank+iid_N already captures the gain; MDG guidance adds nothing on unseen rewards with rare-in-bank B.
- TV: reweight_bank+iid_N 0.056 | reweight_bank alone 0.056 | mdg_win+bank 0.058 | iid_N 0.144 | mdg_win online 0.132 | vasr_three 0.171
- mdg_win+bank vs reweight_bank+iid_N: dTV +0.0025 [-0.0035,+0.0100]; RMSE A 1.13 [0.90,1.44], B 1.19 [0.90,1.58], bg 0.98 (tie / directionally worse)
- online mdg_win vs iid_N: dTV -0.012 [-0.035,+0.010] (n.s.); bg RMSE 1.68x WORSE [1.16,2.30]; vs vasr_three dTV -0.040 [-0.077,-0.004] (only sig. online win)
- rare B new samples (online, per 96): mdg 1.1 (ufB 1.1) vs iid 0.5 vs vasr 0.2 (6.8 hits but ufB 0.2) vs doit_paper 24.0 (but A missed); ideal target ~7.7. B hits are genuinely new (nearest-bank L2 20.6 vs iid 21.8)
- collapse A>0,B=0: mdg 0.43, iid 0.65, vasr 0.81, doit_win 0.76
- DOIT: importance ESS ~1; DOIT-native unweighted TV 0.75-0.92; doit_paper collapses onto B (missed mass 0.73); doit+bank == bank alone
- Timing: bank build 28.2 s (512 traj); bank scoring 4.7 ms/reward; mdg guide 13 ms/run; DOIT guide 0.94-2.06 s/run; UNet 6.7 s/96 traj. Break-even vs fresh IID K*<1 for every bank method (pure caching effect).
- E7 auto-resumed 17:05:46 EST (watcher worked), PID 82624 running (Butterflies dev stage first).

## E7 STOPPED 19:16 EST (per parent, free GPU); partial archived
- reps 0-5 x 4 rewards (24 units) -> e7_unseen_butterflies/results/e7_partial_summary.json; STOPPED.txt written; watcher killed
- rewards: A {green,magenta,gray,center-border} q95 (dev 2.2-5.1%), B {bright,gray,center-border,sat} q98.5 (dev 1.56%); truth pi_B 0.157; bank B hits 7.8/512
- TV: reweight_bank+iid_N 0.050 | mdg_win+bank 0.052 (dTV +0.002 [-0.005,+0.010], tie) | iid_N 0.139 | mdg_win online 0.185 (worse than iid, n.s.) | doit_full_notrunc 0.486 | doit_paper 0.669 (collapse onto A: 71.5 A hits)
- online B hits: mdg 5.8 (ufB 5.8) vs iid 1.8 vs doit 2.8-4.2. Same verdict as E6 on the second model: caching gives the gain, bank guidance does not.

## NEW DIRECTION: bank-free KL-capped subspace local Doob + exact balance-heuristic MIS (dir ~/paper_project/ICML_2027/results/local_runs/kl-mis-doob-20261127/)
- Exactness toy (/workspace/icml_audit/klmis/toy_exact.py, linear-Gaussian chain d=20, 400 runs): Z=0.11947; single-arm E[w]=0.1193±0.0024; MIS E[w]=0.1193±0.0013 -> unbiased.
- O(d/M) explosion verified on CIFAR (lookahead self-normalized tilted-mean estimator): full-d raw KL ~1100 nats/step == null-noise level (lookahead ESS ~1.4 because G is needle-like); f=8 (k=48): ~18 nats/step ~ null; after adaptive tempering (lookahead ESS>=M/4): 1.5 vs null 0.75. DOIT measured path KL: doit_full_notrunc 3,644 nats, doit_paper 29,201 nats -> ESS 1.0.
- Fresh rewards: 8 NEW features (yellow,cyan,v_edge,h_edge,contrast,diag_quad,mean_lum,rg_std); P1 (6, dev) + TEST (8, untouched) -> configs/rewards_P1.json (9185c3ac...), rewards_TEST.json (4bfb66fc...)
- P1 pilot (configs/p1_frozen.json fa3295d9...; 6 rewards x 6 reps = 36 units; done 19:54 EST): TV iid_N 0.122 | kl_single 0.102 (dTV -0.020 [-0.047,+0.006], n.s.) | kl_mis 0.109 (-0.013 [-0.037,+0.009]) | vasr 0.230 | doit_paper 0.547 | doit_full_notrunc 0.782. kl vs vasr/doit significant. Rare B hits: kl 0.6 vs iid 0.5 (no rare gain). Used path KL only 0.18-0.83 nats: per-step cap binding + JS shrink -> guidance nearly off.
- P2 (configs/p2_frozen.json 39b35ef8...; dev, larger ladders {0,8,32} with/without JS, single B=16 no-JS) running PID 82645 from 19:54 EST, log logs/p2.log.
- P2 DONE 20:08 EST (36 units, dev P1 rewards): bigger KL budgets HURT. TV iid_N 0.122 | kl_mis_big {0,8,32}+JS 0.135 (dTV +0.013 [-0.021,+0.055]) | kl_mis_big_nojs 0.210 (+0.088 [+0.026,+0.158], sig. worse) | kl_single_big_nojs B=16 0.236 (+0.114 [+0.033,+0.203]). More KL -> more A hits (10.5/14.1/20.0 vs 5.6) but rare B stays 0.6-0.8 (iid 0.4) and bg RMSE 2-4x worse.
- VERDICT so far: KL-capped local Doob fixes DOIT's weight collapse (beats DOIT/VASR by large margins, never much worse than IID when capped) but does NOT beat iid_N at equal NFE; local one-step lookahead signal is only ~1.6x its null noise level. TEST rewards NOT used (nothing passed dev).
- GPU idle after P2; no jobs running in kl-mis-doob-20261127.

## P3 jk_* (Jacobian-free reward-gradient drift + KL cap + exact MIS), dev P1 rewards, 20:11-~20:26 EST, PID 96379, config p3_frozen.json 40ff9fcd...
- Grad check: autograd through feature reward only, ~5 ms per 96-batch; tt=0.02 smooth surrogate saturates cyan_frac (|grad| 7e-5) -> proposal-only tt=0.05 (|grad| 6e-3, corr 0.66 with hard feature).
- 22/24 units: TV iid_N 0.119 | jk_single_B3 0.121 | jk_single_B8 0.118 | jk_mis{0,2,8} 0.117 | jk_mis_late 0.114 (all vs iid n.s., e.g. jk_mis_late dTV -0.005 [-0.029,+0.019]) | vasr 0.222 | doit_paper 0.548 | jf_uncapped 0.294 (path KL 1e5, 78.5 A hits, ESS 1)
- REAL gain in discovery: unique rare-B hits ufB jk_single_B8 3.5 vs iid 0.4 (dufB +3.09 [+1.18,+5.55]); jk_mis +1.59 [+0.50,+2.86]; A hits 27-55 vs 6. Path KL used 1.4-5.7 nats. ESS 5.8-7.9 (iid 7.1) -> estimator variance not reduced.
- Unweighted versions of the same proposals: TV 0.36-0.65 (weights essential; jk beats its unweighted self by -0.24..-0.51, CI excl. 0).
- GATE NOT PASSED (TV / B-RMSE tie with iid_N). Bottleneck: gradient-of-logG drift over-concentrates within modes (within-mode reward hacking per Boffi 2026), path weights vary -> ESS stays ~IID. TEST untouched.

## P4 GH-Stein-Doob (2026-11-26 20:28–20:40 EST) — kl-mis-doob-20261127/results/p4, config p4_frozen.json sha 7e943880…, PID 10738
Toy (toy_gh.py, 300 reps): gh κ=1 ESS 32.1/96, TV 0.066 vs iid 0.121, E[w]/Z 0.958±0.045; gh_mis{0,.5,1} ESS 25.4, TV 0.063, E[w]/Z 0.992±0.012; κ=0.5 single E[w]/Z 0.33 (heavy-tail/biased-looking, unresolved); iid ESS nan = 0/0 bug; jk toy E[w]/Z≈0 (heavy tails).
P3 diag: jk_single_B8 within-A std(log w)=2.67, within-A ESS frac 0.108 (A hits get 95% weight) -> confirms within-mode KL variance kills ESS.
P4 (24 units): TV iid .118, gh_k1 .090 (dTV −0.028 [−0.047,−0.009] SIGNIFICANT; vs jk_single_B8 −0.026 [−0.046,−0.008]; vs jk_mis −0.028 [−0.057,−0.005]), RMSE_A ratio 0.87 [0.67,1.10], RMSE_B 0.89 [0.77,1.01], bg 0.58 [0.40,0.91], ESS 10.0 vs 7.2, ufB +0.46 [−0.04,+0.92] n.s.
gh_k05 .120 (n.s.), gh_mis2 .108 (n.s.), gh_mis3 .102 (−0.017 [−0.037,+0.003]). Same cost: 2400 UNet, +15 reward evals/particle/step, guidance 0.3 s/run. TEST untouched.

## Sprint 20:42–21:09 EST: toy v2, TEST1 (untouched TEST, first touch), P5 queued
- Toy v2 (toy_gh_v2.py; iid ESS 0/0 fixed by weighting G=0 at exactly 0): iid ESS 5.2, TV .121; gh k=1 ESS 32.1 TV .066 E[w]/Z .958±.045;
  gh k=1.3 ESS 37.3 TV .054 E[w]/Z .971±.016 (max rep share .010, light tail) B hits 6.1; k=0.5 heavy right tail (one rep 12% of total weight, median w/Z .15);
  mis{0,.5,1} ESS 25.9 TV .059 E[w]/Z .997±.013.
- P5 first launch 20:43 crashed instantly (ghmix missing reward_calls key) -> ~12 min lost. Fixed; P5 re-queued after TEST (chain PID 37565, logs/p5.log).
- Because of the lost time, TEST1 froze gh_k1 (P4 dev winner, chosen before any P5 result): configs/test1_frozen.json sha 880b6a89…, rewards_TEST sha 4bfb66fc… (8 rewards x 4 reps = 32 units, seed0 9100000).
- TEST1 RESULT (32 units): TV iid .131 | gh_k1 .137 (dTV +0.006 [−0.038,+0.053], NOT significant: dev win DID NOT replicate) | vasr .409 | doit .545 | gh_k1_unweighted .727.
  gh_k1 vs iid: RMSE_A 1.13x [0.71,1.70], B 1.23x [0.65,2.01], bg 0.90x [0.65,1.21]; ESS 8.3 vs 6.3; ufB +1.28 [+0.78,+1.81] (significant); missed mass .017 vs .059; pathKL 4.3; 8.1 s/run.
  gh_k1 vs vasr dTV −0.272 [−0.381,−0.164]; vs doit −0.408 [−0.554,−0.263]; weights vs unweighted −0.589.

## 21:10–21:31 EST: P5 result, manifold diagnostic, P6 (mgh_doob) — all on P1 dev
- P5 (sha 295b062a…, 24 units): TV iid .118 | gh_k1 .090 ESS 10.0 ufB .8 | gh_k13 .089 ESS 9.7 ufB .6 (dTV vs iid −0.029 [−0.057,−0.000]) |
  gh_mis_warm .105 ESS 8.4 | gh_mis_k1_jk .098 ESS 9.8 ufB 1.9 (dufB vs iid +1.58 [+0.79,+2.38]). Pre-declared rule (TV<, ESS>=, ufB>= gh_k1): NO arm passes -> winner stays gh_k1 (already failed TEST1). No TEST2.
- Diagnostic mgh_diag.py (3 rewards, N=16, results/mgh_diag.json): cos(g_jf, g_tan) median ~0 at j<=1, .2-.47 at j=2-4, .64-.72 j=5-13, .74-.96 j=14-24.
  |g_tan|/|g_jf| 0.8-1.7 (vs Gaussian-prior beta used in gh << 1 at mid steps; vs 1/sqrt(ab) up to 157). VJP fwd+bwd ≈0.33 s vs fwd ≈0.10 s at N=16 (measured while P5 shared GPU) ≈3x;
  in-run at N=96: mgh_w (16 VJP steps) 14.3 s/run vs gh_k1 7.3 (≈2x).
  => "mostly off-manifold" hypothesis NOT supported: pixel gradient is already 70-96% cosine-aligned with the tangent gradient on the mode-deciding steps.
- P6 (sha a7f3acac…, 24 units, window j=8..23, beta_const 1.4 picked from the diag):
  mgh_w N=96 TV .186 ESS 3.2 pathKL 13.3 hitsA 87 ufB 7.9 (dTV vs iid +0.068 [+0.008,+0.149], WORSE);
  mgh_w_eqwall N=48 (7.1 s, ≈equal wall) TV .199 ESS 2.5 (dTV +0.081 [+0.014,+0.165], WORSE);
  gh_cal (no VJP, beta 1.4) TV .255 ESS 1.8 pathKL 37 (WORSE); unweighted: mgh_w .157, gh_cal .117.
  => Correct-Jacobian drift is ~10-60x stronger than gh's on mid steps, overshoots into A, path KL 13-37 nats, ESS collapses. Bottleneck = KL magnitude / within-mode weight variance, not direction.

## 21:32–21:45 EST: GH twisted SMC (gh_tsmc) — toy + P7 dev. GATE FAILED.
- Toy toy_tsmc.py (300 reps): iid TV .115 ESS 5.4 Zhat/Z 1.030±.024; gh_k1 IS TV .069 ESS 32.6; gh_tsmc_k1 TV .069 ESS 75.2 Zhat/Z 1.034±.038 ufB 2.4 (2.1 resamples);
  gh_tsmc_k13 TV .055 ESS 77.7 Zhat/Z 1.009±.016 ufB 4.2; gh_tsmc_g2 TV .105 ufB .7; twist-only TV .076. Exact (Zhat unbiased) but TV no better than plain gh IS.
- P7 (configs/p7_frozen.json sha bdc15a75…, ghtsmc.py; resample ESS<.5N, j>=8, eps_psi 1e-4; 24 units, 8.4 s/run):
  gh_tsmc_k1 TV .165 ESS 75 ufA 2.5 ufB .54 resamples 4.3 (first j=9) founders 3.1/96 (dTV vs iid +0.047 [−0.018,+0.132]; vs gh_k1 +0.075 [+0.013,+0.157]);
  gh_tsmc_g2 TV .142 ESS 72 ufB .67 founders 3.1 (vs iid +0.024 n.s.; vs gh_k1 +0.052 [+0.009,+0.105]);
  tweedie_tsmc TV .125 ESS 75 ufB .21 founders 2.6.
  => ancestor collapse at the first resample (j≈9): 96 -> ~3 founders; terminal ESS 75 is fake diversity. Exact-weight TV worse than gh_k1 IS.

## P8 (21:47–22:10 EST): autopsy + annealed TSMC + defensive MIS + HARD dev regime (dev only; TEST untouched)
Configs: p8_dev_frozen 36844779…, p8_hard_frozen 5a2a6174…, rewards_HARD_dev 3319fc5a… (6 P1 pairs, DEVBANK q.99/q.998; truth A≈1.1%, B≈0.28%, KL_target 4.0–4.4; P1 KL_target 2.7–2.9), p7_autopsy b7027ff3…; ghtsmc2.py, analyze_p8.py. Two launch failures (missing .sha256, missing 'timing') fixed before any result.
P6 autopsy: path KL gh_k1 4.8 / mgh_w 13.7 / gh_cal 37.5 vs target ~2.8 (excess 2/11/35). Within-A std(log p/q) 2.2/4.8/9.3. A median log p/q −3.6/−13.1/−35.0; max-weight particle (share .18/.53/.76) is an A particle 2.5/10.2/18.8 nats above A median (least-pushed) -> bulk over-drift (lower tail), not upper outliers. mgh_w KL 3.2/3.6/2.9/1.7 nats at j=8..11; gh_cal 1.4–4.2 nats/step over j=0..10.
P7 autopsy (6 units): psi full-strength from j=0; founders 96->67(j8)->50->34->11(j12)->4.8->2.7(j16+), std(log psi) 1.1–1.9 over j=8–15: cumulative selection, not turn-on.
Toy toy_tsmc2.py: annealed TV .070 (= gh IS .069), k1.3 annealed .053; no founder collapse in toy (~55–60).
P8 dev (24): annealed_tsmc TV .193, founders 2.5, gamma=1 by j<=2 every run (inert); vs iid +0.075 [−0.011,+0.174]. def_mis (25% IID) TV .098 vs iid −0.020 [−0.040,−0.002], vs gh_k1 +0.008 n.s.
HARD dev (12; iid ESS 2.2 TV .540): gh_k1 .212 (vs iid −0.328 [−0.535,−0.131]; vs vasr .295: −0.083 [−0.264,+0.053]); def_mis .199 (−0.341 [−0.548,−0.147]); gh_cal .337 ufB 8.2 (unweighted .192, biased); gh_tsmc_k1 .308 (founders 3.1); annealed .416 (founders 2.2); doit .588.
VERDICT: regime matters (b) for weak exact-weight guidance; resampling/strong-drift failures are a real wall (a).

## P9 (22:12–22:26 EST): late-window KL-budgeted multi-temperature GH-Doob MIS, HARD dev (24 units). GATE FAILED (ESS criterion).
Config p9_hard_frozen.json sha 3c400e96…; ghmix2.py. j_start=10, B1=4 (Gaussian beta), B2=8 (beta 1.4), shares 16/40/40 fixed a priori, NO sanity sweep. reps 0–1 of vasr/doit/gh_k1 symlinked from p8_hard (same seeds).
Toy toy_mt_mis.py (A 1%, B 0.2%, Z .012): iid TV .510 ESS 1.1; gh_k1 .108 ESS 23.3 Zhat/Z 1.073±.104; gh_late_B8(g2) .136 ESS 11.5; mt_doob_mis .111 ESS 14.7 Zhat/Z .983±.019 (pathKL/comp 0/2.75/5.5); no TV gain over gh_k1, Zhat variance 5x lower.
CIFAR HARD (24): TV iid .519 ESS 1.8 | vasr .314 | doit .588 | gh_k1 .201 ESS 3.7 ufB .2 | gh_late_B8 .198 ESS 3.3 ufB 1.5 pathKL 6.4 | mt_doob_mis .217 ESS 3.1 ufB .8 pathKL/comp 0/2.2/6.4; max weight share median .54–.56.
 mt vs iid −0.302 [−0.458,−0.150], vs vasr −0.097 [−0.205,−0.004], vs doit −0.371 [−0.505,−0.240]; dufB vs iid +0.67 [+0.29,+1.17], vs gh_k1 +0.50 [+0.21,+0.83]; ESS 3.1 (<4) -> FAIL. mt vs gh_k1 dTV +0.016 [−0.007,+0.042].
 gh_late_B8 (ablation) vs iid −0.321 [−0.467,−0.180], vs vasr −0.116 [−0.220,−0.028], vs gh_k1 −0.002 n.s., dufB vs iid +1.42 [+0.79,+2.17], vs gh_k1 +1.25 [+0.67,+1.92]; ESS 3.3 -> also fails ESS.
 gh_k1 itself now vs vasr −0.114 [−0.219,−0.023] on 24 units. P1-dev regression run NOT done (gate failed). TEST untouched.

## V1 (22:26–22:47 EST): frozen gh_late_B8 — P1-dev regression + fresh hard-tilt TEST2. TEST2 PRE-REGISTERED GATE: PASSED.
Hashes: rewards_TEST2_hard.json 05a6cdef…4ccc; test2_hard_frozen.json df724bb2…41b1; v1_p1dev_frozen.json 6bfe93d3…dd1; ghmix2.py 3aa7aa4b… (identical to P9 freeze); run.py 6d28eb47…; analyze_p9.py 27e26d7d….
TEST2 = 8 TEST feature pairs (disjoint from dev; used once before in TEST1 at q.95/q.995, never tuned on), thresholds DEVBANK q.99 / q.9975, truth A 0.8–1.2%, B 0.2–0.4%; seed0 9300000; 8x4=32 units; run 22:29:17–22:47:13 EST (17.9 min), all fresh.
V1 P1-dev (24): gh_late_B8 TV .136 ESS 7.0 ufB 2.0 miss .025 5.8 s/run; vs iid +0.017 [−0.023,+0.066] n.s.; vs gh_k1 +0.046 [+0.006,+0.096] (worse); vs vasr −0.121; dufB vs iid +1.67 [+1.00,+2.33], vs gh_k1 +1.21 [+0.58,+1.83]. => moderate-tilt TV regression vs gh_k1.
TEST2 (32): TV iid .429 ESS 2.0 | vasr .439 | doit .671 | gh_k1 .303 ESS 3.1 ufB 1.0 | gh_late_B8 .277 ESS 3.3 ufB 5.3 miss .025 pathKL 5.2 8.3 s/run | gh_late_B8_unweighted .757.
 gh_late_B8 dTV vs iid −0.152 [−0.258,−0.055]; vs vasr −0.162 [−0.256,−0.073]; vs doit −0.394 [−0.512,−0.272]; vs gh_k1 −0.026 [−0.098,+0.042] n.s.
 dufB vs iid +4.97 [+3.38,+6.88]; vs gh_k1 +4.28 [+2.66,+6.16]; vs vasr +4.56 [+3.03,+6.31]. RMSE ratio vs iid A .66 [.51,.85], B .96 [.62,1.44], bg .44 [.17,.73].
 Gate (TV<0 vs iid/vasr/doit AND ufB>0 vs iid/gh_k1): ALL FIVE PASS. Caveats: ESS 3.3/96; TV not better than gh_k1; B-RMSE not improved; P1-dev TV regression.

## V2 (22:49–23:15 EST): Butterflies-128 hard-tilt transfer of frozen gh_late_B8. FAILS (does not transfer).
Dir ~/paper_project/ICML_2027/results/local_runs/v2-bf-hard-20261126/ (new; E7 read-only: common.py copied, pool/dev thumbs read). Code = kl-mis copies, only change: noise shape (N,)+C.SHAPE and avg-pool 128->32 at start of feats/feats_smooth.
Hashes: rewards_bf_hard.json 2296bc15…9ab8; v2_bf_hard_frozen.json c4e89c4f…229b; ghmix2.py 928f577c… (shape-generalised copy); newrewards.py c0cab1e8…; jkmis.py e0594aae…; run.py 6d28eb47… (identical); analyze_p9.py fa3b1a3f… (leave-out truth per rep).
Setup: 4 rewards (disjoint pairs of the 8 kl-mis features; thrA dev q.99, thrB dev q.997 on 1024 E7 dev thumbs; pool masses A .5–1.2%, B .07–.9%), N=48 (960 UNet calls), 4x3=12 units, seed0 9500000; j_start 8 (40%), B=8, beta 1.4; vasr [6,12,17]; doit_paper E7 [10..18]. Run 22:51:39–23:15:06 (23.5 min), ~28–32 s/run.
Results (12 units): TV iid .666 ESS 1.3 | vasr .328 ESS 42 hitsA 31 ufB 0 | doit .868 | gh_k1 .742 pathKL .73 | gh_late_B8 .692 ESS 1.8 hitsA 2.9 ufB .2 pathKL 3.0 | unweighted .804.
 gh_late_B8 vs iid +0.026 [−0.077,+0.180] n.s.; vs vasr +0.364 [+0.160,+0.562] (WORSE); vs doit −0.175 [−0.325,−0.042]; vs gh_k1 −0.049 [−0.115,−0.005]; dufB vs iid +0.08 [−0.17,+0.33], vs gh_k1 +0.08 [0,+0.25].
 TEST2-style conditions: 1/5 pass (vs doit only). Drift is nearly inert at 49k-D: path KL 3.0 nats (budget 8 unused), A hits 2.9/48.
V3 side check: no CIFAR-10 classifier cached on M4 (HF cache / torch hub / ~/models checked); timm 1.0.30, torchvision 0.25.0, transformers 5.2.0 installed; reachable (range request only, nothing downloaded): chenyaofo cifar10_resnet20 .pt (GitHub release, 206), HF edadaltocg/resnet18_cifar10 and aaraki/vit-base…-cifar10 (200).

## First-principles diag (2026-11-26 23:45 – 2026-11-27 00:02 EST): suffix-noise MH rejuvenation. KILLED as main method.
See FIRST_PRINCIPLES_DIAG_20261127.md. Exact suffix-MH works within a basin: CIFAR j18 acceptance .78, div .42; Butterflies j12 acceptance .82, div .32. It cannot change founders and has 0/680 A->B.
Equal budget, rejuv_smc vs vasr_three: CIFAR TV .246 vs .293 (one unit drives it), founders 1.2 vs 1.7, ufB .5 = .5. Butterflies TV .650 vs .244 (worse).
Guided short-window MH is dimension-free only if the gradient error is low-dimensional; with per-pixel error, acceptance is 0 at d >= 3072 unless k <= 3.
Stray V2-fix PID 72754 killed 23:44 EST. TEST/TEST2 untouched. The Butterflies probe reused the V2 reward specs untuned (no Butterflies dev set exists).
