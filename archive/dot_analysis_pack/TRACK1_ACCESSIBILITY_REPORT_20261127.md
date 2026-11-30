# Track 1 Accessibility Report (2026-11-27)
Kernel mingjieyang1/track1-access-kg1-20261127-e323: COMPLETE, elapsed 1669s. prereg_sha 54b903d9...
- G0 pipeline: PASS (no NaN, no error; fp32 n50=18.67 in range)
- G1 Mamba state bounded: PASS (worst state/bound 0.99988; growth 4096 vs 1024 = 1.028; recompute rel err 2.4e-7). Note ratio ~1.0 means bound is essentially tight for state.
- G2 bound sanity: PASS (no violations)
- G3 precision binding: rho16=1.83 -> weights-binding, precision NOT binding at >=16 levels
- G4 binary tightness: tau2=0.135, bound 49.24 -> gap persists (>5x); bound loose for Transformer-side accessibility n50 (ratios to bound 0.045-0.147)
- n50: fp32 18.7, 16:17.6, 256:17.6, 4:12.0, 3:11.4, 2:6.7, fp32c 9.6
Verdict: gates pipeline/bounded-state PASS; bound-tightness (G4) fails: the theoretical bound is >5x loose, precision not the binding constraint. Treat as INCONCLUSIVE-leaning-KILL for a "tight bound" claim; pre-registered KG1_PREREG.json file not found in outputs (only sha), so exact criteria not re-verified. Not a quota failure.
