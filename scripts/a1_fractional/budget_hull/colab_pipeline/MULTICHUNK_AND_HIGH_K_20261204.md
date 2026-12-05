# Weekend next steps: high-k and native multichunk

## What we now know from actual computation

The high-k architecture sweep evaluates an ID-hash subset of 96 of the already-frozen 256 real Qwen contexts. Each method/context/order has 64 new IID replays, equal 4096 logical draw cap. It does not establish an exponent, universal order recommendation, or wall time. New exponents are additional endpoints, not a fourth independent dataset. Integer and fractional results are not interchangeable; in a fractional matched pair the same gate order r is used.

- Integer k=2: CFTP 19.96, pooled 29.29. At k=3 CFTP 70.20 vs pool 74.11. At k=4 pooled 126.35 vs CFTP 174.85. At k=5 pooled 185.31 vs CFTP 391.14. At k=8 pooled 381.16, balanced recursion 971.63, CFTP 2059.65. Means are restricted at the common raw budget. k=8 by 512 draws: 88.77% / 49.30% / 21.16% respectively.
- Fractional alpha=2.75 with r=2, pool 81.61 loses to CFTP 61.90. At alpha=3.75 with r=3, CFTP 126.33 still edges pool 133.33. At alpha=4.75 with r=4, pool 196.86, CFTP 260.52, balanced recursion 408.99. At alpha=5.75 with r=5, pool 258.72, CFTP 511.79, balanced recursion 1274.60. The early CBR conclusion “always replace the proposal” is wrong; the high-order gain survives a matched-gate comparison.
- Strong controls included Mendo r=1, order-two gates, and r=k controls as specified in the script. The full summary includes uniform diagnostic families. Reproduce with existing NumPy/SciPy and checked A100 NPZ, no GPU.

## Sequence method and audit contract

After the strict single-chunk 1024 experiment, run the native CALM H=8 study on the frozen smoke split first. Begin with the already-running per-context sampler, not unvalidated CBR, and isolate the effect of rollover. Wald fixed and Wald rollover share the same total allowance, same physical batch 128 and same native latent sampler. Add CFTP+Mendo rollover, fixed empirical factorial and adaptive empirical rollover. Each request counts every physical batch and initial and repeated prefill; holdout prompts not used for policy tuning.

Native append uses token IDs, preserves the original prompt padding layout, and does not decode/re-encode between steps. Target is fixed-length native 8 patches (no EOS stop for this audit). Compare completion, attempted latency and physical budget; exact versus fallback is split out. A pure arm with fallback is coupled to its exact sequential counterpart until first fallback/deadline. An entire path is marked bad if any such switch occurs, not inferred from multiplying single-chunk rates. Fixed-length compute and user-visible natural termination are separate evaluations. Adaptive empirical comparator has no TV certificate in this prototype; do not treat an absent flag as zero error.

Example when an enabled, idle G4 has the pinned source/weights and compatible environment:
```sh
P=experiments/a1_fractional/budget_hull
python -Bu "$P/calm_chunk_rollover.py" --mode native --panel "$CALM_PANEL" --split smoke --out "$ROLLOVER_SMOKE" --horizon 8 --reps 2 --total-raw 32768 --deadline 3.0
```
Actual verified so far: the mock backend ran 5 contexts × 24 repetitions × 5 arms = 600 trajectories with all physical limits respected. A separate CPU budget stress test covered 811,008 integer allocation transitions with a 128-row reserve per future step. These are simulated clocks, not GPU timings or real CALM completion. First real microbatch must validate token/padding semantics against the native model prior to scaling. Existing G4 queue is not replaced.

## Do not import Gemini's proxy claims

- Sequence local tempering Q(x)=Π_t p(x_t|h_t)^alpha/Z_alpha(h_t), not the globally powered sequence distribution. KL(Pi||Q) = -H(Pi) - alpha E_Pi log P + E_Pi sum_t log Z_alpha(h_t). The last term is policy-dependent. Distinct-4 is descriptive diversity, not policy entropy, and cannot replace it in this identity.
- The raw 16/192 fixed-budget comparison and 22/192 by 2 seconds are different contracts. Actual H-step delivery uses generated histories, so powering a marginal one-step rate does not identify it.
- Maximal coupling conditional on rollout tapes is a valid evaluation for that conditional procedure with a fresh exact reference per step; its average mismatch is an upper bound, not generally equal to unconditional sequence TV. Do not replace actual probability controls with the earlier invalid pilot-conditioned reference.
