# Three exact checkpoints at the original alpha=2.75

Target: 32 IID binary samples after opaque powering by 11/4, keeping
original payload marks. A sampler sees IID labels, not p. It can stop
after 88 (unanimous), 192, or 256 raw rows; the miss path is repaired
exactly. Physical cost is in 64-row bursts on a persistent FIFO. The
previous alpha=2.75 factory returned at 88 or 256 and then repaired.

| Fixed law or uniform band | Three-burst delivery | Four-burst delivery | Full expected paid cost |
|---|---:|---:|---:|
| Fair p, new exact | 16.3246% | 98.4822% | ≤252.205 |
| Fair p, previous exact prefix | (2^{-87}) | 98.5816% | ≥256 (up to (128·2^{-87})) |
| Fair p, matched direct scalar | no new certification | ≤28.4009% | ≥301.5887 |
| All p in [.425,.575], new exact | ≥16.3246% | ≥97.7863% | ≤252.212 |
| All p in [.33,.67], new exact | ≥16.3246% | ≥92.0590% | ≤252.212 |

The old prefix cannot stop before 256 except on unanimity of the
first 88; its expected bill is at least (256-128[p^{88}+(1-p)^{88}]).
The new method strictly improves that bound over **all** [.33,.67],
in addition to costing **at least 2.89% less** than the direct
scalar's actual physical mean throughout the wide band. Over the
narrower [.425,.575], the conservative saving against direct is
at least **13.09%**. At fair p the new method realizes at least
**70.95%** of the universal three-burst optimum: the
[finite rational dual](RATIONAL_275_192_TRANSPORT_DUAL_RECEIPT.json)
puts every globally exact method at no more than 23.0066%.

The proof domain is selected from certified optimization on
synthetic p, not model outcomes. On the already paid independent
48-context CALM-L development calibration, 39 simultaneous
confidence intervals lie wholly in [.33,.67], 4 are outside,
5 unresolved. Previously, the certified comparison was only
[.425,.575], with 22 wholly in. Those are separate CALM-L
binary constrained-source feasibility receipts. They are not
heldout accuracy, empirical speed, or a statement about an
unconstrained vocabulary.

## Certificate and operational fit

Write (t=(p/(1-p))^{1/4}). The 192 and 256 tables reserve
*unconditional* count submasses. Divide by remaining mass from
hypergeometrically lifted earlier decisions when an active
request actually reaches a checkpoint. Both preserve occupancy.
With (X=(1+t)^{48}(1+t^4)^{256}), subtract all three early
submasses from a scaled (\binom{32}{b}t^{11b} X) in each
target column, padding each clock to the final count's
denominator. Exactly 35,409 relative coefficients, including zeros,
were checked by integer arithmetic. The independent path audit
also checks that the sum over target columns factors into the
master polynomial of the **actual** failed raw count multiplied
by ((1+t)^{48}(1+t^{11})^{32}). Thus the fresh 32 exact escort
counts and 48 fourth-root counts, plus actual failed count, give an
exact residual draw. Verification never requires an estimate of p.

The output is a uniformly ordered word using distinct positions.
The unanimous first stage avoids root repair at deterministic
inputs and gives the exact raw optimum of 88. Near either endpoint
the chance of repair is O(min(p,1−p)), which cancels the rare-root
cost enough for finite uniform expected raw cost. The claimed
superiority band is smaller than the whole source domain; the
candidate can spend much more near p=.25. It does not blindly
replace the scalar everywhere as a cost guarantee.

Run from this directory:

```sh
python3 -B rational_275_three_checkpoint.py | diff -u RATIONAL_275_THREE_CHECKPOINT_RECEIPT.json -
python3 -B rational_275_three_checkpoint_band.py | diff -u RATIONAL_275_THREE_CHECKPOINT_BAND_RECEIPT.json -
python3 -B rational_275_three_wide_band.py | diff -u RATIONAL_275_THREE_WIDE_BAND_RECEIPT.json -
python3 -B power_deadline_transport_dual.py | diff -u RATIONAL_275_192_TRANSPORT_DUAL_RECEIPT.json -
```

The older single-clock frozen native alpha=2.75 slot remains separate.
The three-stage candidate's native three-arm confirmation has another
disjoint frozen 32-context panel. An exact paid-call certificate does
not establish throughput or latency; the GPU tests preserve matched
physical billing and measure those separately.

## A practical contract: first answer by four bursts, exact final on demand

This factory can emit an **unconditional bounded-TV preliminary
word by 256 paid rows on every request**. Across unknown p in
[.33,.67] the entire ordered preliminary-word TV is ≤1.3819%.
At least 92.059% of requests on that band already have their final
word by 256 and can return it with no repair. If all other requests
are asked to finalize, the full final law is exactly q^32.
“Already finalized” is a provenance label for an individual call;
it is not a claim that conditioning the output population on that
event leaves the target distribution unchanged.

No always-return algorithm using only three bursts can uniformly
achieve 2.5% TV even on this band. At two reflected probabilities
p≈.4664935 and 1−p the contraction inequality gives a TV lower
of 2.58049% for every 192-row policy. The matched purely approximate
four-burst control uses the same marks and certifies ≤1.63653%.
This gives a clean operational frontier: both guarantee a first
response within four bursts, the hybrid has no more first-response
error under the stated guarantees and retains exact completion.
It does not claim a wall gain or better downstream prediction.

The provisional kernel is not the pure control naïvely run after
a miss. At each raw 256-count row, hypergeometrically lift the
old exact stages to the unconditional exact submass W. Subtract W
from the pure-control row, keep positive entries and renormalize
on the remaining mass. The resulting total row W+G is audited with
outward integer arithmetic on the whole interval. A provisional
word never advances the exact RNG in paired testing; on finalization
continue reading the same original stream. 384 independent seeded
paths verify that the final marks and total bill are exactly the
same as the original exact compiler, including 197 exercised
provisional paths. The CPU sample is a consistency check, not an
empirical coverage estimate. Selectively finalizing calls based
on their provisional words can bias the selected population.

```sh
python3 -B rational_275_approx_256.py | diff -u RATIONAL_275_APPROX_256_RECEIPT.json -
python3 -B rational_275_first_then_final.py | diff -u RATIONAL_275_FIRST_THEN_FINAL_RECEIPT.json -
```
