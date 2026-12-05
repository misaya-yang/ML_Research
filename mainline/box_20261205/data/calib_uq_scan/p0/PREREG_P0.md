# P0 (descriptive sanity, no PASS/KILL gate) — written 2026-12-05 10:20 EST before computing
Data: /workspace/icml_audit/a1_b0/data/laws_*.json (Monkey Business MATH, 128 problems x 10,000 samples, temp 0.6; all correct answers merged into <CORRECT>).
Treat each empirical law p as the exact answer-level model law. Target q_alpha(a) ∝ p(a)^alpha over answer labels.
Report per model, alpha in {1,1.25,1.5,1.75,2,3,4,8,inf}:
 - acc(alpha) = mean_problems q_alpha(<CORRECT>)  (accuracy of one exact draw)
 - ECE15(alpha) of confidence q_alpha(a) for the drawn answer a ~ q_alpha (exact, weights q_alpha(a)/128)
 - plugin@n=10: draw 10 samples, qhat ∝ count^alpha, a ~ qhat, conf = qhat(a): ECE15 and acc by MC (300 reps/problem)
 - exact CFTP+Mendo cost (1+Z_b)/Z_alpha for alpha in (1,2), median over problems
Purpose: see whether (i) some alpha makes answer-level confidence calibrated while raising accuracy, (ii) small-n plugin confidence is badly miscalibrated relative to the exact target. Descriptive only; it informs PILOTS.md, it is not a result.

## Addendum 10:24 EST (written after seeing p0.log, before computing): matched-budget comparison, still descriptive
For n in {5,10,20,40,80}: majority vote (ties uniform) with confidence = vote share of the winner -> acc, ECE15.
Plugin-alpha at n draws (qhat ∝ count^alpha, conf=qhat(a)) for alpha in {1.25,1.5,2,4}. Compare to exact q_alpha (cost from p0) on acc and ECE.
