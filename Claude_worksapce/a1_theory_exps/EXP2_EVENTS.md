# Exp2: event-driven CFTP cost measurement on the benchmark head-tail family

The original single worker was still on CPU. In an extreme bin the integer
candidate Monte Carlo took 1,000 literal runs with a mean of 2.72M raw draws,
i.e. 2.72B label operations. The existing budget guarded only the direct
fractional-law check, not this nested integer cost measurement.

Use the same extreme grid, repetitions, and output checkpoint; do not
overwrite earlier replicas. New records mark `ETk_backend=two_tier_events_v1`
or `two_tier_events_v2` and report a normal Monte Carlo 95% interval from the integer-cost replicas.
The interval is sampling uncertainty only (not the quadrature tolerance of
`mu` or an inferential interval on the fitted exponent). Direct Monte Carlo is
still run when predicted aggregate cost is at most 5M draws, independent of
the new integer-cost backend; omitted rows say why. The target algorithm
still has no probability access. This is a benchmark simulator and its host
time is not the method's run time.

## Law preservation

Let the head have probability a; each tail has probability b=(1-a)/N. Embed
the categorical stream in independent label Poisson processes. The head's
kth arrival has the Gamma(k,a) law; the minimum tail kth arrival has CDF
1-(1-F_k(bt))^N. Drawing these two independent variables gives the first
collision time and winning tier; the tail winner, if any, is uniform. Given
this time and winner, every nonwinner's count is independent Poisson
conditioned to be below k. Aggregate the N or N-1 identical tail counts
with a multinomial draw, implemented as sequential Binomials. The winner
has k arrivals. The sum is the literal block's raw draw count. Conditional
on a count of observed nonwinning tail labels, their set is uniform
among eligible tails.

For cost only, compose maps forward: a cardinality state (head present,
number of tails) is sufficient by symmetry. Track the new map's winner
and the fixed intersection. Conditional on whether a tail winner was in
the current image, surviving tails have a hypergeometric law if the
total number seen is generated first (the v1 implementation). In v2,
condition directly on the clock and winner, then generate independent
multinomial counts for the nonwinning tails inside and outside the
current image. This gives the same joint law of matched-image count
and total label count without sampling any hypergeometric overlaps.
Add the new winner only if at least one old label was sent to that
winner. No normal or approximate Poisson-count substitution is used.

The expected draws equal the original backward composition's expected
draws. At each fixed block count, IID reversal preserves the law and
hence the probability of nonconstant composition. Forward and backward
constancy are both absorbing. Before requesting the next block its
length is independent of whether we decided to request it, so each
mean is (mean number of blocks) × (mean block length). The implementation
is a floating-point numerical simulation of this distributional
identity, not a claim of literal exact arithmetic.

## Reproduce

From this directory and an existing Python environment with NumPy/SciPy:

    python -B test_exp2_tier_event.py
    python -B exp2_eta_exponent.py --quick --reps 50 --budget 1e5 --out /tmp/exp2_event_smoke
    python -uB exp2_eta_exponent.py --extreme --out ~/a1_runs/extreme --workers 2

Only one writer should use the last output path. To test the unchanged
direct benchmark avoid multiple writers into an existing output.

## Diffuse-law numerical diagnostic

The occupancy integral's former lower endpoint was \(10^{-4}/p_{\max}\),
which need not be small relative to the first collision time, of order
\(1/\lambda_r\) with \(\lambda_r=(\sum p^r)^{1/r}\). Exp2 now grids the integral
from \(10^{-4}/\lambda_r\) to \(400r/\lambda_r\). On the missing initial
interval replacing survival by one has tiny one-sided error: the Poisson
union bound is \(P(T\le t)\le(\lambda_r t)^r/r!\). For the far tail, survival is
bounded by Gamma(r, rate \(\lambda_r\)) survival: this follows because
\(-\log P(\operatorname{Pois}(z)<r)/z^r\) is decreasing, as proved in
`../theory_pro/CFTP_EXPONENTIAL_RATE.md`. This changes only Exp2's
quadrature backend.

Read-only validation on the 480 persisted original-grid cells with their
stored integer-cost measurements shows maximum relative change
\(7.60\times10^{-7}\); those receipts remain byte-for-byte unchanged. Switching
the search proxy as well would choose different maximizers in 68 bins
out of 480, so the existing checkpoint keeps its original search
proxy to preserve the original cell IDs. The corrected quadrature
evaluates the cost at each selected cell; it does not reselect under
the existing path. The supplementary ray avoids a search proxy.
The difference is substantial on a wider independent ray. At
\(a\approx10^{-14},N=10^{18},r=2\), the old quadrature returned
\(10^{10}\) for the mean collision time (essentially its lower cutoff);
the corrected result is \(1.253314138\times10^9\).

    python -B audit_exp2_quadrature.py ~/a1_runs/extreme/exp2_eta_exponent/cells.jsonl --keys
    python -B exp2_sharp_ray.py --out ~/a1_runs/extreme/exp2_sharp_ray_v2

The supplemental ray sets \(a/(1-a)=N^{-(s-1)/s}\) so that the head and
tail contributions to \(Z_s\) are exactly equal, \(s=\alpha-1\).
For each of 7 exponents, the largest-three-point local fitted slopes
are reported with uncertainty from the event-simulated integer costs.
Intervals do not represent the error of using a finite grid to estimate
an asymptotic slope. For \(\alpha=5.5,r=2\), the formerly misleading local
slope 0.0392 becomes 0.1802 [0.1783, 0.1821]; theory predicts 0.1786.
