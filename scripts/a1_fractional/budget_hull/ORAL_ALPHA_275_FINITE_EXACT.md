# Original exponent α=2.75: a finite exact compiler with paid-row gains

This is a second fractional exponent, rather than an extrapolation
from the α=1.5 finite results. Source is any unknown binary IID label
law, the output target is 32 independent q_(11/4) labels. The
implementation emits distinct original marked rows and supports
zero-probability labels with a finite expected raw bill. Physical
billing is 64 rows per query, one persistent FIFO per request. The
uniform source is an audited performance condition, not advice.

| Uniform binary input, unknown to runtime | Compiled joint exact | Fixed direct scalar exact |
|---|---:|---:|
| Delivered at the fourth paid burst (256 valid raw rows) | ≥97.0406% | ≤28.4009% |
| Full expected paid rows | ≤265.9340 | ≥301.5887 |

This comparison includes whole-group repair and row-rounding for
the new algorithm. It saves **at least 11.82%** in fully paid rows
against the *specific* exact serial competitor. It is not an
arbitrary-shared optimum proof, real CALM time measurement, or
an algorithm that approximates τ-truncated output.

## Construction for a rational exponent

Write t=[p/(1−p)]^(1/4). The raw type c has weights proportional
to t^(4c), and the target count b has weights proportional to
t^(11b). Start from a p-blind reverse-Gaussian proposal at the
uniform design, using only occupancy-support pairs
4c≥11b and 4(N−c)≥11(M−b). Row-normalize, then reduce columns
using exact integer coefficient ratios and per-entry floors.
The numerical Gaussian proposal has no role in validity or runtime.

Define A(t)=(1+t)^40(1+t^4)^248 and B(t)=(1+t)^40(1+t^11)^32,
w_cb fixed nonnegative integer weights over H=2^40. All coefficients of
[
 E_b(t)=H{32\choose b}t^{11b}A(t)
       -B(t)\sum_c w_{cb}{248\choose c}t^{4c}
]
are verified nonnegative. On a fast miss retain the actual c,
take fresh A-count of 32 scalar q_(11/4) coins and U-count of
40 normalized 1/4-root coins, and select b with weight
E_b[4c+11A+U]. The coefficient sum represents the product B
times the raw failure-count numerator, so this selects precisely
the missing submass. Shuffle the output uniformly. If a residual
entry is positive then 4c+11A+U≥11b, and similarly for zeros.
Each auxiliary coin has actually seen its accepted label on its
own raw segment, so selected matched outputs can all use distinct
original rows. These conditions refer to ordered labels, not
latency metadata or arbitrary conditional selections.

Scalar q_(11/4) draws a raw label, requires one more matching raw
label, then flips an exact Sibuya(3/4) acceptance on its mass.
A quarter-root coin chooses a uniform label from the known two
IDs and checks it via Sibuya(1/4), repeating attempts on rejection.
The algorithm first spends an independent pilot of at most eight
raw labels. Observing both labels enables the fast route on a fresh
stream; otherwise run exact serial on a fresh stream. At a
deterministic boundary the root coin is never invoked. On interior
laws the independent gate probability is at most 8p_i for each
i, so its product with the normalized quarter-root mean
Σp_i^(-3/4)/Σp_i^(1/4) is at most eight. This gives finite uniform
mean eventual cost, without an estimated p or telling the factory
the support. The added pilot and fast 248 still fit 256 paid rows.

At fair p the direct comparator's mean logical cost per output is
2+4·2^(3/4); the extra phase uses a root-odds draw costing two
logical rows on average. An outward 320-bit renewal convolution
computes the comparator's CDF bounds at 64,128,192,256 and lower
bounds its physical mean by the corresponding survival sum.
The new bound counts every repair and ≤63 terminal within-burst
padding. All 45,705 integer coefficients (including zeros) and 82
callback paths are checked in the pinned fixture.

Reproduce:
```sh
python3 -B rational_275_escort_32.py | diff -u RATIONAL_275_32_EXACT_RECEIPT.json -
```
No running device or holdout was changed for this result.

The same table's Bernstein coefficients on the exact interval
[.45,.55] and rational fourth-root enclosures extend the first
four-burst bound to **≥95.6651%** throughout that whole band.
Complete physical mean is **≤271.32095**, below the specific
direct scalar's even unrounded logical mean **≥272.70846**
throughout the band. These are performance bounds for a program
that neither knows nor estimates that range. The original CALM
calibration confirmed only 7 of 48 contexts inside it, so this
does not reopen the paused balanced-only native experiment.

## Stronger version: the support check does not discard any rows

The second exact compiler makes the first 88 marks productive: if
they are unanimous, return 32 distinct marks immediately, with no
extra proposal or p estimate. Otherwise continue to 256 and use
a separate deterministic count kernel; repair exactly on a miss.

| Unknown source at α=11/4, 32 outputs | Prior pilot compiler | Unanimous-prefix compiler | Direct serial control |
|---|---:|---:|---:|
| Fair input, by 256 paid rows | ≥97.0406% | **98.5816%** | ≤28.4009% |
| Fair input, eventual paid mean bound | ≤265.9340 | **≤261.64894** | ≥301.58874 |
| p∈[.45,.55], by 256 paid rows | ≥95.6651% | **≥97.4419%** | not claimed |
| p∈[.45,.55], eventual paid mean bound | ≤271.3210 | **≤266.35801** | ≥272.7084 (logical lower bound) |
| Deterministic input, exact raw draws | 104 | **88 (universally optimal)** | 96 |
| Deterministic input, physical paid rows | 128 | **128 (universally optimal)** | 128 |

**Why 88 isn't a heuristic.** Any globally exact algorithm returning
32 ones can never stop in fewer than 88 draws on the all-ones input.
If it did with private-seed probability c>0 at some fixed ℓ<88,
then under the Bernoulli law with very small p>0 the same seed event
and ℓ ones would return those 32 ones with probability ≥c p^ℓ.
But its required probability is
(p^{(11/4)32}/[p^{11/4}+(1-p)^{11/4}]^{32}=O(p^{88})), contradiction.
Reflect for all zeros. More generally the lower bound is
(\lceil\alpha M\rceil) under the known two-action alphabet and with
arbitrary parameter-independent private randomness. This is a
pointwise boundary lower bound, not a statement that 256 rows are
necessary near balance.

**Why a truthful early exit can coexist with an exact residual.**
Extend the raw path conceptually to 256 rows solely for computing
the probability of its early output. Given total count c, the shares
of all-zero and all-one prefixes are
({256-c\choose88}/{256\choose88}) and
({c\choose88}/{256\choose88}). Reserve those two masses in the
coefficient budget before constructing the late count table. The
runtime actually stops early; it never buys the hypothetical rows.
After a non-unanimous prefix, divide late row weights by the mass
remaining after those reservations. After a late miss, draw the
fresh direct-powered and fourth-root counts, then use the same
positive-coefficient residual construction. For each b the proposed
early-plus-late column is subtracted, and all 34,749 remaining
relative coefficients were checked nonnegative by exact integer
arithmetic. No runtime decision depends on an estimate of p.

The root repair now requires a non-unanimous first 88 rows, with
probability at most (88\min(p,1-p)). The expected per-root proposal
cost is
([p^{-3/4}+(1-p)^{-3/4}]/[p^{1/4}+(1-p)^{1/4}]).
The product is uniformly bounded, while at either deterministic
endpoint repair is impossible. This supplies an all-p finite-mean
exact implementation and eliminates the separately discarded pilot,
not just an optimization on the numerical region of the table.
Actual marks are unique. None of these counts are a wall-time or
nonbinary CALM result. The scientific extension is an exact hitting
of the information-theoretic boundary while also improving the
certified four-burst coverage around balance.

Reproduce both independent CPU receipts:
```sh
python3 -B rational_275_prefix_escort_32.py | diff -u RATIONAL_275_PREFIX_32_RECEIPT.json -
python3 -B rational_275_escort_32.py | diff -u RATIONAL_275_32_EXACT_RECEIPT.json -
```

## Physical rather than logical control widens the proved interval

The exact same no-pilot table also strictly beats the actual
micro64-rounded direct scalar mean uniformly over **[.425,.575]**.
The full 30-interval integer certificate gives a minimum fractional
cost reduction of .2117%, rising to **2.5342%** uniformly on the inner
[.43,.57]. These are conservative lower bounds, not averages or a
search-selected best point. The alternative earlier display compared
our physical upper with a logical lower and covered only [.45,.55].

For the physical lower, compute direct scalar completion through each
of 64,128,192,256 with degree-truncated renewal convolution, rounding
all positive operations outward at 192-bit fixed precision. At each
rational interval midpoint, convolution and the per-attempt exact
power matching coefficients give four certified CDF uppers. For a
neighbor p, add the total-variation bound
(.5\sqrt{(1+(p-p_0)^2/[p_0(1-p_0)])^n-1}) for the n raw Bernoulli
draws. Whether the algorithm finished by n is a function of those
draws and independent private coins; padding after the stop is
permitted only in the comparison bound and does not affect actual
billing. Integrate survival for the first five 64-row thresholds for
a lower bound on eventual actual paid cost. The candidate's bound
uses its exact Bernstein coefficient lift and allows every failed
path the full repaired cost plus 63 terminal padding rows.

The independently collected 48 CALM-L development intervals occupy
this new theoretically determined interval in 22 cases, with 17 fully
outside and 9 unresolved; 21 are wholly inside the stronger inner
band. That is quite different from the earlier [.45,.55] requirement
(7 inside), and is a credible motivation to measure this **different
alpha and algorithm**, not to reopen the old gated experiment. It is
still development evidence only. The native 32-context panel is
independent and unscored, frozen before any new provider call.
Overlaying the same frozen positive region on its 22 development intervals
gives a worst-case aggregate candidate mean ≤271.621 vs scalar ≥288.834
paid rows and mean four-burst completion ≥96.075%. This is a
theory-derived forecast from independently acquired source intervals,
not a replayed, timed, or population-wide advantage.

```sh
python3 -B rational_275_prefix_paid_band.py | diff -u RATIONAL_275_PREFIX_PAID_BAND_RECEIPT.json -
```
