# Fresh G4 holdout, actual warm time: global exact nearly equals strong approximate

**Complete.** Four previously exposed development contexts satisfied the
frozen admission rule; one new 24-context set disjoint from the old 48+384
was opened afterward. This is 12 paired replications per new context,
288 actual requests per arm, all on the same G4 runtime, same warm
prefix, original constrained A/B source, and same FIFO microbatch of 64.
All 1,152 requests delivered with no physical/wall timeout and no source
failure. Paid rows were actually generated separately per arm at the
same latent seeds, not replayed from a cached CPU tape. Wall includes
actual CUDA source calls, transfers, final synchronization and host work,
excludes prefill and model startup, and is single-request (not service
throughput at high concurrency).

| Candidate | Mean warm wall (ms) | Empirical p95 (ms) | Mean physical rows | Complete |
|---|---:|---:|---:|---:|
| Global exact, original 2ded… certificate | **5.2590** | **5.2524** | **325.56** | 288/288 |
| Edge exact, prior shared stage | 5.9156 | 13.2330 | 362.67 | 288/288 |
| CALM–Mendo serial exact, same FIFO | 7.2114 | 8.1321 | 454.67 | 288/288 |
| Skew approximate, fixed five bursts | 5.0663 | 5.1529 | 320.00 | 288/288 |

Global/Edge mean time ratio **.8890** [paired prompt-cluster percentile
95% .8390,.9434]; Global/serial **.7293** [.7142,.7474].
Thus 11.10% and 27.07% lower mean warm time respectively. Global's
mean overhead relative to the strongest approximate control is **.193
ms**, 3.80%, and **5.56** physical rows; approximate remains faster.
P95 is descriptive as preregistered; no empirical p99 rank or
merely-conditioned-on-deadline exactness is asserted. The approximate
certificate is whole-word TV ≤.000976112 on p∈[.2,.8]; source p
for the newly timed prompts was not independently localized in
this engineering trial, so its numerical bound is not certified
prompt-by-prompt here. No claims of known target p, NLI/BoolQ
correctness, natural model decoding equity, or broad service latency.

Prior CPU replay on 96 already paid 320-row tapes: Edge/Column/Mendo/
old broad approximate 90/78/0/96 five-burst deliveries (96 per arm).
This is a different fixed set, with no wall cost, and not a fidelity
or heldout result. The new four/five-checkpoint table was developed
after the timed global arm was fixed; it is not retroactively a
member of this table. Preserve the original 384 locked IDs.

Receipt anchors (only compact aggregate data tracked):
- `ORAL_NATIVE_WALL_PREFLIGHT_RECEIPT.json` SHA
  `144a265437c10434394c6d000b76b61b94500036302453d252985c45e59c0253`
- `ORAL_NATIVE_WALL_HOLDOUT_RECEIPT.json` SHA
  `bdee1b1a0582bc5ad54f49ae4f767153af42ed68dc2980bde9dcd9b23923ecf7`
- Holdout seal `7c5f324318fac2a1cbf3967ff76300d93b895b77aee00ddb98d4006b8583900a`
- `ORAL_NATIVE_WALL_CPU_RECEIPT.json` SHA
  `8e36be0def5dc1f3daf9d0ae76240d98a35830741003dac66bf5e4d07eb64ce5`

Decision: the same-target exact improvement now has both real
wall and paid-row evidence, even against the earlier shared
exact implementation; the finite cost theorem should retain
the equal budget approximate comparator. Do not repeat this
set. For the further two-checkpoint method, use the separate
already-paid CPU evaluation first, then one fresh bounded native
experiment only if its further gains would change the conclusion.
