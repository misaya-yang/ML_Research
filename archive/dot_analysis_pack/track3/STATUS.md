# Track3 status (update on every step)
- 19:49 EST theory written (track3/THEORY_T3_20261127.md); 19:55 prereg frozen sha256 03e447a7...
- 19:56 smoke v1 (track3-dsf-smoke-20261127-d4c1): crash, fp16 Ws dtype bug -> fixed
- 20:05 smoke v2: COMPLETE, end-to-end OK incl n=16384 eval; G0 dup M0 5.1e-5/6.7e-5
- 20:30 FULL v1 track3-dsf-kg1-20261127-d4c1 launched; 20:53 COMPLETE but CRASHED (both workers) during M0 training:
  torch.multinomial NaN weights from -log(rand==0). No results. Logs: track3/kaggle_out_v1_crash/
- 20:59 fix (clamp_min 1e-12), kfull/run.py sha256 98912da5...; launcher track3/launch_when_free.sh waiting (log launch2.log): both GPU slots held by other tracks (track2b-acis-smoke2, track1-access-kg3p)
- 21:25:52 EST FULL v2 launched (version 2, same slug). ETA ~23:35 EST (3x40min train + eval per GPU). chain.sh polling -> kaggle_out/ (log poll2.log)
- 22:13 EST v2 still RUNNING (parent said COMPLETE: that was v1 crash). chain.sh alive: yes. No results yet.
- 22:14 EST step: writing THEORY_T3_rate.md (CPU). v2 status: Status.RUNNING
- 22:15 EST THEORY_T3_rate.md written: sharp L_n ≍ (n/log n)^{(d+2)/(2s+d)} (bump construction; corrects sinusoid exponent to (s-1)/(d+2)); M2 prediction recorded pre-result
- 22:16 EST TRACK3_PAPER_DRAFT.md written (results placeholders only)
- 22:56 EST v2 still RUNNING
- 23:14 EST v2 RUNNING
- 23:30 EST v2 RUNNING
- 23:30 EST v2 COMPLETE (started 21:25:52, wall 7320s, no crash). Frozen verdict: INCONCLUSIVE. d1: G0 T, G1 T, G2 T (rho_M0 1.377, rho_orKDE 0.284), G3 F (rho_M1 4.08, rho_M2 2.02). d2: G0 T, G1 T, G2 F (rho_M0 0.7997 <0.8 by 0.0003; rho_orKDE 0.500), G3 F. Summary: track3/kg1v2_summary.md
- 23:31 EST report §5 filled with KG1 v2 gates
- 23:31 EST paper draft §7 filled (KG1 v2)
- 23:32 EST KG2 prereg frozen sha256 d6d782c3ec3d82f2 (PREREG_T3_KG2_20261127.json); code kernel2/run.py
- 23:34 EST KG2 code kernel2/run.py (sha256 64788224), CPU smoke OK (G0 dup M0 3.1e-6, M3 0.21). Launcher launch2_when_free.sh waiting: both GPU slots busy (track1-access-kg4p, track2c-probe-a). chain2.sh will collect to track3/kaggle_out2/ (log poll_kg2.log). Slug mingjieyang1/track3-dsf-kg2-20261127-d4c1
- 23:38 EST KG2 still waiting for GPU slot (busy=2); launcher+chain alive

## KG2 collected 2026-11-28 02:20 EST (parent, inline)
Verdict per frozen prereg: INCONCLUSIVE (G0,G1 pass both d; G2 pass d1, FAIL d2 rhoP_M0=0.7875<0.8; G3 FAIL both d).
fine relMSE (d1) n=1024/16384: M0 .1226/.1078, M3 .0776/.3344, M4 .0999/.1764.  (d2): M0 .1087/.0886, M3 .0801/.2406, M4 .0812/.1096.
Observation (not a gate): logit-scale growth helps strongly inside training range n<=2^10 (M3 -37% d1, -26% d2 at 1024) and blows up beyond it (U-shape min at 1024-2048). M4 learned exponents a_h mixed sign ~[-0.3,0.45], not the predicted +2/(d+4).
Candidate next angle (needs prereg): train n range to 2^13 so the scale law is learned where tested, or bound t_n; the failure is out-of-range extrapolation of the scale, not the in-range mechanism.
- 03:25 EST: launch2_when_free.sh re-pushed KG2 as version 2 at 03:14 (unintended duplicate). v1 output safe in kaggle_out_kg2/. Treating v2 as a seed replicate; collector chain_rep.sh -> kaggle_out_kg2_rep/. Killed chain2/launch2 loops.

## KG2 replicate (v2, same code) collected 2026-11-28 07:20 EST
Frozen-rule verdict on replicate: KILL_logit_fix (G0,G1,G2 pass both d; G3 fails both d).
rhoP_M0: d1 0.825 (v1 0.830), d2 0.842 (v1 0.7875) -> G2 in d2 straddles 0.8 across runs: floor gate is noise-borderline in d2.
fine relMSE n=2^14: d1 M0 .110 M3 .311 M4 .172; d2 M0 .099 M3 .240 M4 .112. Logit-fix extrapolation failure replicates.
Reporting rule: primary (v1) = INCONCLUSIVE, replicate = KILL_logit_fix; do not pick the favourable one.
