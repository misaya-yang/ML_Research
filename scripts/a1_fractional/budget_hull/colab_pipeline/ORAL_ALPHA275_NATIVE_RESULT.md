# Verified G4 alpha=2.75: three independent panels

Same pinned, warm binary CALM-L source, micro64, single request.
Each used a distinct untouched panel after its own native preflight.

| Population | Comparison | Actual paid rows | Warm mean wall |
|---|---|---|---|
| 13/32 confirmed in [.425,.575] | Old Prefix vs scalar | 268.72 vs 304; ratio .8839 [.8520,.9209] | 4.330 vs 4.846 ms; .8935 [.8626,.9288] |
| 22/32 confirmed in [.33,.67] | Three-stage vs scalar | 247.27 vs 294.06; .8409 [.8076,.8766] | 4.046 vs 4.746 ms; .8525 [.8198,.8877] |
| Same 22 | Three-stage vs old Prefix | 247.27 vs 304.73; .8115 [.7192,.9108] | 4.046 vs 4.942 ms; .8187 [.7270,.9171] |
| New 24 prompts, 288 requests | Hybrid first vs pure approx256 | 224.44 vs 256 | 3.618 vs 4.072 ms; .8884 [.8627,.9144] |
| Same 288 requests | Hybrid final vs exact-only | Identical marked output and physical path on each | 3.976 vs 3.984 ms; .9979 [.9957,1.0002] |

Intervals pair prompts. Source bands use independent simultaneous
intervals measured only for the evaluator. All exact calls completed
by the scoring deadline; no timeout censors. On full 32, the three-stage
wall was 4.477 vs 4.465 ms for scalar, not a win. Old Prefix on its
full panel was slower than scalar (ratio 1.1878 [1.0375,1.3592]).

Hybrid first p95 4.164 vs 9.224 ms exact-only, while pure approx
first p95 was 4.142 ms. Only 18 calls required actual repair (10
prompts); the first-vs-final time ratio on that specific timing
subset was .4143 [.3964,.4320]. Both exact final arms paid 246.89
on average; identical final path is stronger than average parity.
The ≤1.3819% TV bound is analytic, applies across [.33,.67] to the
unconditional first-word law, and is not estimated from these 288
outcomes. 17/24 calibrated contexts were wholly inside, 2 outside,
5 unresolved. No accuracy or unconstrained-vocabulary claim.

[Old Prefix receipt](ORAL_ALPHA275_H_HOLDOUT_RECEIPT.json),
[three-stage receipt](ORAL_ALPHA275_I_HOLDOUT_RECEIPT.json),
[hybrid receipt](ORAL_ALPHA275_HYBRID_HOLDOUT_RECEIPT.json).
Preflights preserved in the matching receipt files.
