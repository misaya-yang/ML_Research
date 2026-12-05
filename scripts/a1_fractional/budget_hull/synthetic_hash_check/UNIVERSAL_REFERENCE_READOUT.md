# End-to-end one-log reference

The runnable CPU reference takes an opaque IID callback, a representable
noninteger alpha>1, M, and an independent private RNG. It follows the proof's
whole-cycle version: fresh first-k collision, fresh exact-ideal Wald
calibration retaining its label and its outer-attempt count, observed-scale
virtual K, exact-ideal shared mask and verification tapes, then output by
ticket index. There is no use of p, N, fitted support, an oracle clock,
an analysis-only quantile, or a tuned width. Whole packets are paid even
for the last cycle. The symbolic mode of the theorem is not a guarantee that
double-precision random variates give exact continuous arithmetic.

Usage, from the repository root:

```sh
python3 -B experiments/a1_fractional/budget_hull/synthetic_hash_check/test_universal_one_log_reference.py
```

The nine CPU tests include ordered tensors with 2,600 groups at α=1.5/M=3
and 2,300 groups at α=2.75/M=2, safely below the guards, plus single output,
precise stopping/billing, forced aliases, selected order, width derived from
the paid pilot, distinction between outer Wald attempts and integer
retries, bulk private clocks, and full-group abstention. Reference uses enough
virtual bins for the theorem (a tested K≈1e25 without enumeration). In these
tiny harnesses, no empirical goodness-of-fit test establishes universal
exactness; the proof is independent.

A caller-visible numerical/raw guard returns no group and retains the
consumed callback count. The guarded API does not promise exactness
conditioned on successful return. In particular the initial implementation
abstains on a near-integer exponent that would extend virtual endpoint
arithmetic beyond the configured log width. The separately tested log-tail
helper can be used in a future wider float reference; it is not wired into
this interface. This is not the native CALM candidate or a speed claim.
