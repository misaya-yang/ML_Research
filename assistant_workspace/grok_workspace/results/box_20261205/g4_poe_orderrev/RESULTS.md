# RESULTS — S5 PoE (aligned) + U_N order reversal M>=2048 (run 2026-12-05 09:58–10:03 EST, G4 CPU, nice 19, 24 procs)
PREREG sha256 867d487d... (written 09:57 EST before launch; code poe_aligned.py c3b13867..., orderrev.py 58a9962d...). Both are CPU replay; GPU not used.

## (a) PoE Qwen7B x Qwen1.5B, vocab aligned to 151936 — Gate A PASS
tokenizer.json token->id maps identical (151665 real tokens, same hash); ids/domains/panel/token sha equal; 7B mass dropped beyond col 151936: max 1.88e-7 (renormalised).
64 ctx x 512 reps (orig 24), cap 2^18, censoring 0% for both algorithms. Harness check: empirical naive within 3SE of exact analytic naive in 64/64 cells for every pair.
| pair (a,b) | mono E[T] | naive E[T] (exact) | mono/naive | paired CI mono-naive | verdict |
| (1,1) | 9.97 | 7.86 | 1.27 | [+1.85,+2.40] | KILL (mono dearer; same target, not a real win) |
| (2,1) | 22.8 | 23.7 | 0.96 | [-3.0,+0.8] | INCONCLUSIVE |
| (1,2) | 24.7 | 27.7 | 0.89 | [-5.7,-0.66] | PASS (small) |
| (2,2) | 37.1 | 83.0 | 0.447 | [-72.1,-26.1] | PASS (2.2x cheaper) |
Costs are tiny (tens of draws/ctx) so tail p<1e-5 is not a driver here; top-1% reps carry only 7–9% of cost. Exactness of the monomial sampler not re-tested; cost only.
Caveat: the 7B and 1.5B laws are far apart (TV 0.15–0.62 on a sample), Z=sum p1^a p2^b is 0.1–0.4 for the smoke context; baseline naive rejection is the only comparator (no joint-reject / approximate-PoE baseline) -> no practical-win claim.

## (b) U_N order reversal, M in {512,2048,4096,8192}, N in {64,256,1024}, 48 reps/cell — KILL (no reversal in range)
r = cost(alpha=1.5 joint one-log)/cost(k=2 CFTP); joint complete rate 100% in all 12 cells.
N=64:   r = 1.63, 1.50, 2.27, 2.41   (M=512,2048,4096,8192); CI at 8192 [2.20,2.66]; slope +0.16
N=256:  r = 1.96, 1.51, 1.74, 2.12   CI at 8192 [1.96,2.29]; slope +0.02
N=1024: r = 2.49, 1.77, 1.68, 1.75   CI at 8192 [1.60,1.91]; slope -0.14
r never <1 (min 1.50, CI lower 1.36 at N=64,M=2048). Non-monotone: dips at M=2048 then rises again (N=64,256) -> the earlier "r decreasing toward 1" trend does not continue.
Amortisation ind-Wald/joint: N=1024 5.4x at M=8192; N=256 2.2x; N=64 0.96 (joint no longer amortises vs independent Wald at N=64, M>=4096).
k=2 leave-out / CFTP ~1.94 (N=64) to 2.23 (N=1024) constant in M.
Files: run1/poe/{ctx.jsonl,gate.json,analysis.json}, orderrev/{reps.jsonl,analysis.json}, analyze_poe.py, analyze_rev.py. G4 originals: /content/g4_poe_orderrev/{poe,orderrev}.
