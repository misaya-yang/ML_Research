# Exact short-circuit gate + request-wide budget

**Do not deploy another GPU job just to test the gate.** The single-token improvement is real but small. This is an optional short native follow-up on an already active CALM instance only when the current tuned comparison releases the worker and the request budgets are still relevant. Do not touch M4, use another allocation, or change running experiments.

## Fixed known bug in the scientific inference, not a universal venue claim

The verified CALM strict patch holdout used the same 1024 prefetch and 128 microbatch, on 48 held-out contexts × 8 replicates. At 2s Wald 363/384 (94.53%), CFTP+Mendo 147/384 (38.28%), early rejection+Mendo 30/384 (7.81%). Paired Wald minus CFTP +56.25 pp [45.57,66.67]. RMST 0.364 vs 1.476s. This controls the original prefetch objection on **single native chunks**, with initial prefill billed; it does not validate sequence output or jointly tuned serving. In the H=8 rollover smoke at 3s/32,768 draws, every one of four Wald-rollover requests hit a fallback, 32,576 physical draws and 0.363s p95. The draw envelope triggered the fallback long before the wall deadline. Do not describe these returned strings as exact or assume a larger draw allowance suffices.

Air strict-patch ZIP SHA-256 `61be6d396b10229f39e6bccee5acef8932f5c359a584c2f75bffdb2830bff3fc`; H=8 smoke ZIP SHA-256 `30811a3da680dc3fadc8471cf68fd8abd918b4554e37b07653bf542a59fd6542`. Both were rehashed against Air receipts. Source artifacts stay outside Git.

## Mechanism and proof

Let (T\) be the first time any label reaches rank (r\) in an IID stream, and draw (J\) uniformly from 1 through (r\) independently, before inspecting the stream. The old stopped gate returns 1 iff the count of candidate (x\) at (T\) is at least (J\). The same event is "(x\)'s (J\)-th arrival is no later than (T\)." Read only until either event occurs; if the (J\)-th hit wins, return 1 immediately. On a tie the answer is 1. Each coin still has probability (p(x) E[T]/r\), by Wald's identity. The shorter inspection is an adapted, almost surely finite stopping time on the label tape with independent auxiliary coins, so its unused suffix is fresh even conditional on the stopped history. Replacing the full gate inside the Mendo outer loop preserves the exact unbounded marginal. Independent tapes per conceptual gate yield the same coin transcript and no higher logical sample cost, pathwise. At each prefix a fixed FIFO batch only charges multiples of its batch, so the proof improves physical cost weakly under that coupling, but says nothing about a Python/CUDA timing change.

With equal fixed batch, prefill contract, sampler decisions and shared tape per history, replacing per-chunk caps with a request-wide cap cannot eliminate a successful fixed-cap completion when both have the same total raw budget (all caps aligned to batch). Inductively, on any fixed-cap delivered path there is always enough remaining budget to consume the full next chunk exactly as before. Failure may still lead to different latency and spending. No claim that greedy pooling dominates other methods, fallback policies, or any policy on joint cost. Cutoff abstentions remain present; included in the output space, their unconditional probability is exactly the TV error to the unlimited exact law on that space. The conditional law of early successes need not be exact.

## Existing CPU result and promotion rule

20,393 exhaustive finite gate-event checks passed. On 256 frozen Qwen static contexts × 96 streams, alpha 2.75, 32-row billing: early gate vs full gate 71.11 vs 73.25 paid rows, paired difference -2.15 [-2.28,-2.02]. At 64 rows early completes 70.94% vs 69.28%, +1.66 pp [1.49,1.83]. With batch 128 the paid improvement is only 0.64 rows. Additional small gate changes alone do not justify using GPU. Rows here are not Native CALM continuity, GPU time or user quality.

The follow-up is a request-budget repair, not another isolated next-token tune. Compare exact Wald fixed vs same Wald pooled vs early Wald pooled, and apply the same shared budget to CFTP+Mendo. Use the already frozen native CALM panel, no overlapping strata. If the independently tuned prefetch receipt exists, use it via `--frozen`; otherwise this is the same-prefetch mechanism comparison, not a claim against tuned serving. At 8 chunks, keep same 3s cutoff and measure matched raw ceilings 32,768 and 262,144 for both algorithms; the larger is a separate matched operating point, not an equal-compute comparison against the smaller one. All arms abstain instead of changing the target. Report whole-request completion, all paid rows, restricted times, abort reason, and paired intervals by prompt. Running the wider envelope cannot extend an individual 3s request except an unavoidable in-flight microbatch. For confirmation, dev must show ≥5 pp pooling/early exact delivery gain or ≥5% early physical savings without decreased delivery at the wider envelope; otherwise stop. Compare the stronger tuned/rollover systems separately before claiming real deployment superiority.

```sh
B=experiments/a1_fractional/budget_hull
# Run only after the existing G4 queue returns a compatible native smoke and releases CUDA.
python -Bu "$B/calm_exact_shared.py" --mode native --panel "$CALM_PANEL" --out "$EXACT_SHARED" --split smoke
python -Bu "$B/calm_exact_shared.py" --mode native --panel "$CALM_PANEL" --out "$EXACT_SHARED" --split dev
# Only when the dev gate authorizes:
python -Bu "$B/calm_exact_shared.py" --mode native --panel "$CALM_PANEL" --out "$EXACT_SHARED" --split holdout
```
