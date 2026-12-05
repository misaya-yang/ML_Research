# G4: four concurrent real requests increase useful throughput 2.37×

The warm, same-device, paired native preflight passed. The new disjoint
32-context holdout then completed 384 requests per cell, with all four
cells delivering all 384 exact groups before the one-second scoring
deadline. Actual in-flight concurrency reached the registered four
in every campaign. This is useful throughput, not a GPU-busy percentage.

| Exact algorithm | In-flight width | On-time groups/s | Provider paid rows/s | Paid rows/group | Admitted p95 ms |
|---|---:|---:|---:|---:|---:|
| GlobalJointExact | 1 | 87.88 | 28,562 | 325 | 11.14 |
| GlobalJointExact | 4 | 207.93 | 67,576 | 325 | 23.37 |
| MultiCheckpointExact | 1 | 95.75 | 29,301 | 306 | 11.02 |
| MultiCheckpointExact | 4 | 218.65 | 66,907 | 306 | 20.01 |

- **Concurrent servicing works:** Global 4/1 ratio 2.3659
  [2.2288, 2.5208] and Multi 4/1 2.2835 [2.2670, 2.3020].
  The ratio is explained by provider production rate, not changed
  bills, censoring, free rows, or discarded requests. Queue-at-admission
  request p95 increases at width four.
- **Change in algorithm at fixed width four is not confirmed:**
  Multi/Global 1.0516 [0.9978, 1.1179]. The 5.16% point gain was
  smaller than the experiment's precision. Multi paid 306 vs 325
  (−5.85%); native paid-row production rate was similar (factor .9901).
  Width-one Multi/Global 1.0895 [1.0498, 1.1436] is a secondary comparison.
  Report both the primary miss and the strong positive concurrency result.

Intervals pair the eight four-context full campaigns. Repeated native
requests with common latent seeds independently regenerate and bill all
rows in each arm; private coins are fixed across concurrency for a method.
Both layouts reproduce the old sealed native micro64 bits and ties in
the costed warm bridge. All arms use the same trained model and same
constrained A/B source; no prompt-level accuracy claim. A cap counts as
an abstention at analysis (none occurred on this panel). Reported means
are warm development/service measures, not cold-start performance, open
sequence sampling, or transfer to a different exponent or card.

[Preflight compact receipt](ORAL_NATIVE_SERVICE_PREFLIGHT_RECEIPT.json)
SHA `8edf6f520dd8ad20cd8258fa1aa021b60900bbfd8895a30fa331dd3b188d8660`.
[Holdout compact receipt](ORAL_NATIVE_SERVICE_HOLDOUT_RECEIPT.json)
SHA `c5c3534f20b00e6a666dc29043ed91d7e04527433403ad8bef5cf790f5180e7f`,
manifest `ea65e47b21b5a62d2f774654afc51f105242ff120c2778686b89a801ed82f440`,
seal `5326ed3bc5bed78c0f5dfc37c273cec8177c6fb7da4d2e232d0e5fec68da1960`.
Queue slot complete. Continue with the distinct alpha=2.75 timed
prediction, not a rerun of the already unblinded four-way study.
