# Compact Bernoulli escort: entropy and finite-deadline checks

Use the same compact-interior contract as
ORAL_COMPACT_SMOOTH_FACTORY_CAPACITY.md. This is not a claim
about arbitrary categorical models, finite fixed-quota mean,
native time, or independent unknown contexts.

For fα(p)=sigmoid(α logit(p)), α>1, the entropy cost in the
compact capacity formula is everywhere dominated by Fisher and
hence by global KL. Take t=|logit(p)| and D(t)=sigmoid(t)(1−sigmoid(t)).
Then H(sigmoid(t))=∫_t^∞ sD(s)ds, and

    H(fα(p))/H(p)
    = α² ∫_t^∞ s D(αs) ds / ∫_t^∞ s D(s) ds
    < α² D(αt)/D(t).

The strict inequality follows since D(αs)/D(s) is strictly
decreasing for s>0, by the hyperbolic-cosine formula for D.
The right side is the diagonal limit of the raw-to-output KL
ratio, including one-sided endpoints on the interval.
Thus, conditional on the compact theorem's achievability,
free independent fair bits cannot improve the limiting rate
for these binary escort maps. When p=.5 and the allowed
interval contains .5, comparison to any rival r gives
log cosh(αx)/log cosh(x), x=logit(r)/2, which is at most α²
because the second derivative of log cosh decreases on x>0
and both functions start at zero with zero derivative.
Nearby rivals attain the limit. The rate is 1/α², which is
16/121 for α=2.75.

## Finite completion obstruction, independently of achievability

Let P_p^n and P_r^n be two raw transcript laws, with n draws
padded even on early stopping. Let Q_p,Q_r be the target laws
on the M-tuple for the two alternatives. For any event A on the
ordered outputs, the event "complete by n and output in A" is a
possibly randomized test on the raw transcript. Its size under r
is at most Q_r(A). If R_X is the exact Neyman–Pearson ROC for
the raw alternatives, then

    Pr_p(complete by n) ≤ 1 − Q_p(A) + R_X(Q_r(A)).

No independence of completion and labels is used; a free auxiliary
tape gives only randomized tests in this raw experiment. Binary
input and count-dependent A reduce the calculation to binomial
masses with possible partial inclusion at one threshold. With
p=.5, r=.75, α=2.75, M=32, n=64 and A={output ones≤19},
Q_p(A)=.89233643, Q_r(A)=7.108415e−10 and the raw ROC
is .03983973: every eventually exact universal sampler delivers
at most 14.751% by 64 draws. This is a finite analytic reference
line on a specified synthetic input, not a lower bound on the
error of arbitrary approximate algorithms.

Check with `python3 binary_escort_deadline_roc.py`; no RNG,
data or GPU are needed.

## Priority and cold-audit scope

The balanced-point 1/α² conclusion was already in
ORAL_ADAPTIVE_STREAMING_CAPACITY.md. The binary escort increment
is the all-p strict domination of input/output entropy by Fisher,
not the balanced-point number. Also don't claim a novel generic
two-point KL rate: [Buscemi, Sutter and Tomamichel (2019), §4](https://arxiv.org/abs/1907.08539)
treat the asymptotic one-sided approximate conversion for a pair
of i.i.d. laws. To reduce to their converse, let F_r be the timely
submeasure of an eventually exact factory under reference r.
On timeout fill with the fixed distribution
(Q_r−F_r)/(1−|F_r|) (arbitrary if no timeout at r). This surrogate
channel is exact at r; at p its joint TV from Q_p is at most
the timeout probability, since its timely submeasure is unchanged.
Their exponent converse applies. The proposed contribution must
be one universally exact sequential stream over a continuum,
with matching expected-output rate and the explicit source-only
randomness contract, not the existence of the pairwise converse.

Two independent cold reviews reconstructed the likelihood-event
tail accounting and the main achievability checks (conditional
ranks supply fair bits, exact residual acceptance, growing-block
argument, and the near/far quantitative envelopes). This is an
internal check, not a formal certificate or external priority
determination. The original [Nacu–Peres Q2](https://arxiv.org/pdf/math/0309222#page=22)
asks about the expected output clock for arbitrary continuous
functions on a closed interval. The negative entropy-only
counterexample and the sharp computable C³ interior class
should be stated separately.
