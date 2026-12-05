# Strong first-only comparison for the α=2.75 binary service

The native 6j fixed-256 approximate arm is not the strongest first-only
policy. This independent comparator always returns 32 distinct marked
observations by 256 paid draws, can stop at each 64-row checkpoint, and
has whole-word TV no greater than 0.011706 throughout p∈[.33,.67].
The pinned hybrid 6j first-word TV bound is 0.0138181.
This does not compare actual TVs of the two policies at every p.

Over that entire band, the comparator's mean paid cost is at least
9.4131 draws less than the old hybrid's mean *first-response* bill.
At fair p: 235.809 vs 245.552. At p=.4: 188.020 vs 230.618.
This is a deterministic finite IID certificate, not GPU timing,
not a statement of optimality, and not performance on unseen prompts.
Unlike the hybrid it makes no promise of a later exact output.

## Reproduce

From this directory with the existing SciPy/NumPy interpreter:

    python3 -B test_runtime.py
    python3 -B verify.py

The verifier applies exact row accounting to the rounded policy, then
outward fixed-point binomial bounds on a 10,000-point denominator mesh
and analytic interpolation margins. SHA-256 and outward certified
values are recorded in verified.json. solve.py records the original
finite convex design, with wholly synthetic fit and objective grids.
It rewrites policy.json; do not run it over the pinned policy outside
a throwaway checkout. A rounded rerun must be separately verified.

The design's faster first-only arm rules out describing 6j as a generic
win over approximation. The comparison that matters now is what it
costs to add a useful exact final option versus *adaptive* first-only
approximation, not how much faster one can be than fixed-256.

## Joint90: stable adaptive previews on the original exact path

Joint90 keeps the pinned exact checkpoints and random choices. At
each checkpoint still awaiting a first response, an exact decision
has priority. On a surviving path the adaptive marked table can
emit a provisional word early. Its coins are independent of the
exact path. After an early preview, resume the original exact
checkpoints on the same paid tape. It never requests a 64-row burst
after exact finalization. The final marked word and bill coincide
*pathwise* with exact-only on matched raw tape and exact coins.

The checked-in Joint90 certificate gives, uniformly on [.33,.67]:

- First whole-word TV ≤ 1.165%; at least 90.059% of first words
  already final (unconditional).
- Mean first bill at least 3.9169 raw labels less than 6j's original
  hybrid. At p=.5, the mean is 234.056 vs 245.552; the adaptive
  first-only comparison uses 235.809 there. At p=.33, the
  adaptive first-only has the lower mean (134.013 vs 203.501).
- 512 matched fixture paths have identical exact final word and
  total original draws. These are not native timing or source
  calibration.

Run `python3 -B verify_joint.py` to reproduce the certificate and
the matched tests. The solver records the design; do not regenerate
the pinned Joint90 table during a timed study. At first-response
clocks (64/128/192/256 paid), the 88 logical exact rule is handled
before the remainder of the second physical burst is consumed.

## Sharp price if the original prefix stopping laws must survive unchanged

Fix the raw label tape, and let S_A(t), S_E(t) be the conditional
probabilities the adaptive-only and exact-only policies have not
returned by paid checkpoint t. For cost units Δb, any coupling
that preserves both tape-conditional stopping laws pays at least
Σ_t Δb E[(S_A(t)−S_E(t))_+] beyond exact-only. This is the
Fréchet lower bound on A still running while E has stopped.
One shared uniform quantile applied to both cumulative stopping
laws attains equality simultaneously: each survival value is
computable only from the current tape prefix. Extra independent
coins can sample the original output conditional on its stop.
This preserves both laws, not the exact-only policy's fixed-seed
realization or another runtime's output coupling.

For the signed pair here, an explicit degree-192 Bernstein
polynomial is the sharp mean cost. Its certified range enclosure
on [.33,.67] is [0.01178,4.41744] extra rows, exactly evaluated at
4.23925 rows for fair p. A positive physical overhead is necessary
for reproducing both fixed conditional stopping laws, but at
most 0.0691 of one 64-row burst in mean. This does not conflict
with Joint90's no-added-final-cost claim: Joint90 changes the first
kernel instead of reproducing the adaptive-only conditional law.
See the [exact coefficients](SHARP_GRAFT_BERNSTEIN.json) and
[receipt](SHARP_GRAFT_PRICE.json). Reproduce with
`python3 -B sharp_graft_price.py --output /tmp/graft-check`.
The optional `--dev48` input is the original sealed source
calibration and only adds the descriptive 39-point average.

The optional executable common-quantile control is
`sharp_graft_runtime.py` (not an arm in the signed Joint90 GPU trial).
Its independent CPU test `python3 -B test_sharp_runtime.py` checks
768 uncached source fixture tapes and the max-bill identity including
late exact repair. `monotone_graft_runtime.py` is a different,
legacy-RNG-preserving construction; it need not attain the sharp price
across multiple checkpoints.

## Equal first-word law need not have the stopping-law premium

The separately pinned same-law graft changes **when** the first
word is returned. It exactly reproduces the ordered binary word
law of the adaptive-only comparator for every source p, and on
a common tape and common exact seed finishes with the original
exact marked word and raw path. It never charges a burst after
the original exact path stops. It does not promise equal preview
record IDs or preview timing, nor that a preview at the same
clock as final is necessarily identical to final.

To construct it, reserve the exact sampler's compulsory unanimous
output at raw count 88. At 192 every hit of the unchanged exact
checkpoint gets a first response, and on exact misses a calibrated
extra provisional decision is allowed. Choose the first count
from the same prescribed row whether the exact checkpoint just
hit or not. Lift all those submasses to 256 counts; subtract them
from the strong adaptive comparator's degree-256 count table,
then normalize the remainder on the still-pending paths. Both
stages choose distinct available original marks and uniformly
shuffle at their chosen count. The original exact RNG is never
consumed by the first response decisions.

The exact verifier checks 193 intermediate count rows, all 8,481
terminal count entries, nonnegative residual, and exact
conservation. On [.33,.67], the pinned policy beats the old 6j
first bill by at least 0.8310 expected raw queries. It is not a
claim of lower first cost than the adaptive-only policy.
Reproduce with `python3 -B verify_same_law.py` and
`python3 -B -m unittest test_same_law_runtime` (768 matched
source/RNG paths). Not an arm in the signed Joint90 native trial.
