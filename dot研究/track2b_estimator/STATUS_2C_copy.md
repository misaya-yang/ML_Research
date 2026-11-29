# Track 2C STATUS (EST)
- 21:35 prereg frozen: PREREG_2C.json; 40 problems in probe_problems.json.
- 21:37 phase A kernel track2c-probe-a-20261127-416a built; push retry loop (GPU limit 2 reached) -> launch_a.log
- 21:58 analyze_a.py written + validated on synthetic planted-signal data (recovers planted F2 signal, F1/F3 ~0.5). body_b.py (phase B probe-twisted SMC, adaptive resampling, KV-cache reorder) CPU toy check: SMC 0.281±0.040 vs MC 0.344±0.048 (z≈1.0), resampling path exercised.
- Phase A push still blocked: Kaggle 2-session limit held by track1-access-kg3m and track3-dsf-kg1 (retry every 3 min, launch_a.log).
- 22:22 still blocked by GPU session limit (try 16). Phase B builder build_b.py ready (runs only if gateA PASS).
- 22:27 report sec 6 written; phase A still blocked (try 17+).
