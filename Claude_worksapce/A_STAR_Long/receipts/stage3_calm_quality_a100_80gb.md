# CALM next-word application holdout
**160 contexts × 6 requests per arm; gpu**. Primary 0.75s; model L.

|Arm|Correct by deadline|Delivered|Brier reward|Restricted sec|Physical draws (1s cap)|
|---|---:|---:|---:|---:|---:|
|raw|1.25%|100.00%|0.007|0.022|64.0|
|chunk_stopped|5.00%|17.92%|-0.788|0.666|7305.7|
|word_stopped|3.85%|100.00%|-0.430|0.061|627.5|
|chunk_reference|3.54%|7.81%|-0.869|0.721|7899.0|
|word_reference|3.96%|98.02%|-0.410|0.129|1372.1|
|chunk_approx|5.31%|100.00%|-0.117|0.290|4096.0|
|word_approx|4.17%|100.00%|-0.563|0.085|1024.0|
|word_mode|4.17%|100.00%|-0.467|0.035|256.0|

No-go/decision: {"stage": "holdout", "mode": "gpu", "complete": true, "expected": 7680, "usable": 7680, "application_pass": false, "kernel_pass": true, "expand_xl": false, "reason": "Only full real holdout can authorize expansion; exact word must beat three tuned cheap families in timely gold hit by +2pp with simultaneous LCB>0; stopped gate must also beat strongest frozen exact word reference in RMST without >3pp delivery loss.", "application_verdict": "meaningful 2pp win excluded against at least one strong cheap family"}

Censored outcomes count as no suggestion. Finite-horizon delivered output is not asserted exact. Word/exact vs chunk/exact changes the target; inference only concerns next-word application, no whole-sequence global power.
