# Track2B STATUS (EST)
- smoke1 track2b-acis-smoke-20261127-6486: COMPLETE 7:57-8:41 PM, collected smoke_out/, result: dense lam<=0.4 no success boost, 2x cost (see report sec 3).
- smoke2 track2b-acis-smoke2-20261127-14f9: pushed 8:52 PM (dense lam 1.0/0.7, gated tau 0.5/2.0, dev only). Rule v2 in SMOKE2_PROTOCOL.json.
- full run: config generator make_full.py (lam,gate); launch only if an arm passes rule v2.
- Kaggle GPU limit = 2 concurrent; other tracks (track1 kg3p, track3 kg1) were running at 8:46 PM.
- 9:40 PM: smoke2 COMPLETE (collected smoke2_out/). Rule v2: no arm qualifies -> ACIS KILL on dev; full run NOT launched. Report written. Next proposal: Track 2C hidden-state value probe (gate AUC>=0.75 held-out).
- 22:24 smoke2 already collected (smoke2_out/, analyzed in report sec 3b). Track 2C lives in /workspace/icml_audit/track2c_probe/ (PREREG_2C.json frozen 21:3x; STATUS.md there). Phase A kernel track2c-probe-a-20261127-416a waiting for a free Kaggle GPU slot.
