# Deadline fidelity: repair the law of the missing outputs

An eventually exact sampler followed by a hard cutoff does not usually return
an exact sample conditional on timely completion. The missing mass, rather
than the original target, is the distribution a fallback needs to repair.

Let Y be the eventual exact output with law q, F the event that the cutoff is
reached before delivery, and B the fallback used on F. Couple the online and
uncapped paths up to the cutoff. Count abstention as a separate label if it is
possible. Write r(i)=P(F,Y=i), b(i)=P(F,B=i), and f=P(F). The deployed law is
a+b, where a=q-r. Consequently

    TV(a+b,q) = (1/2) ||b-r||_1
               = f TV(Law(B|F),Law(Y|F)) <= f.

No independence of B and the stopped prefix is needed. The last inequality
only applies if nonfallback exact outputs are unmodified and online/counterfactual
paths really share the same state, e.g. a fixed draw cap with FIFO. It is not
automatically valid for an asynchronous wall-clock race that reorders samples.

## Why phase information matters

Suppose each Wald trial proposes X, then resolves a gate, and rejection
restarts on fresh IID randomness. With the full prefix H and a pending gate
for X, write s(H) for the conditional probability that *this gate* eventually
accepts. Conditional on reaching such a state, the exact residual law is

    s(H) delta_X + (1-s(H)) q.

Accept outputs X; on rejecting, the entire future sampler is a fresh exact
sampler by independence of the future IID draws and coins at that stopping
time. The formula does not apply to an unfinished CFTP proposal. If the
fallback keeps X with probability w(H) and otherwise draws from a cheap
prefix law g_H, the conditional TV on a pending gate is at most

    |s(H)-w(H)| + (1-w(H)) TV(g_H,q).

Non-gate timeouts contribute at most their total probability, separately.
A paired continuation identifies the event of acceptance in the current gate
with one binary observation; thus it can fit an inexpensive proxy for s on
development traces without giving the online candidate logits or future draws.
A single continuation is a noisy training label, not an oracle available to the
online sampler. Estimating s is also not by itself enough to approximate q.

## Full-TV audit without a full empirical reference histogram

Fix an independently chosen label set H0 (a head). Let d=TV of the projected
residuals when all other labels are merged. Then

    d <= TV(a+b,q) <= d + min{r(H0^c),b(H0^c)}.

Proof: the head part is identical; the coarse tail term uses the difference
of the two tail masses, and the sum of the masses bounds the full tail term.
If fallback outputs only head labels, the identity with d is exact. This
holds only for an actual support restriction, not when a measured residual
tail happens to be small in a finite sample. At deployment the fallback must
still respect the permitted output interface and cannot guess unseen labels
if the interface forbids it.

Audit by continuing matched timeout paths offline and recording both their
eventual exact output and what the fallback would have returned. Select
witness sets independently of audit paths: for a fixed set S the signed
contrast 1_F(1_{B in S}-1_{Y in S}) is bounded in [-1,1], so held-out
concentration gives a lower bound for full TV. To certify an upper bound,
use simultaneous intervals on the coarse signed measure and the two tail
masses. If some audit continuations themselves fail to complete, include
their unresolved mass in the upper bound; never discard them. Repeated
contexts may need context-cluster inference; independent paths alone do not
make a new context population. On an independent fixed panel, the average
timeout probability can also be upper-bounded directly using the Bernoulli
KL Chernoff bound, valid for independent non-identically distributed draws
by concavity of log(1-p+p exp(t)) in p.

## Experiments

The companion CPU runner (256) MC paths per fold/group uses the previously
frozen CALM valid-word panel. The development grid varies the factorial
fallback exponent and a probability of keeping the pending gate proposal.
It chooses by cross-half head-16+tail TV on 16 development contexts, then
evaluates once on the 48 archived holding contexts. Two source halves are
separate empirical input laws; neither equals the live model law. The test
isolates policy effects at 640 valid-word draws, not GPU latency. Its
future-aware phase diagnostic is not a deployable algorithm or a bound on
the best possible fallback. A token-level panel-average TV guarantee does not
automatically apply to autoregressive continuations: the chain bound sums
conditional errors averaged over prefixes under the target process, not
over unrelated fixed prompts. See the result note for the numerical verdict.

### Numerical verdict, 2026-12-04

- CALM, 48 archived held-out contexts, 256 paths per MC group × two groups ×
  two source folds, no GPU. Development chose power 3.5 on the fallback
  histogram and keep probability .25 on pending gate states (target remains
  2.75). Mean cross-half projected TV .04546, against .04684 for old Wald
  fallback, .05667 for mix23 and .05671 for factorial. Paired context
  bootstrap deltas: -0.00138 [-0.00302,-0.00032] vs old Wald fallback;
  -0.01121 [-0.01473,-0.00804] vs mix23;
  -0.01125 [-0.01625,-0.00702] vs factorial.
- With exponent 3.5 but **no** pending-state correction, TV is .04568;
  incremental phase gain .00022, CI for signed new-minus-no-phase
  [-.00065,+.00031]. Do not promote the phase gate. The evidence points to
  the cheaper stronger fallback tilt, pending a fresh fair comparison to a
  separately development-tuned approximate-only arm. This is exploratory
  on reused archived contexts.
- Stronger control: the pure approximation was separately tuned on the 16
  development contexts over exponents 2 to 4. On holdout, the chosen 640-draw
  pure exponent 3 reduced the hybrid lead to **0.00210** projected TV
  (new-minus-baseline 95% CI **[-0.00496,+0.00048]**). No fidelity win
  established at the same cap. Against the independently tuned 256-draw
  pure exponent 4 comparator, new-minus-old **-0.01675
  [-0.02429,-0.00971]**, but the hybrid consumes 213.4 draws on average
  and can use 640; these are different hard budgets. This is a tradeoff,
  not an average-cost comparison with an identical deadline.
- The empirical valid-word oracle omits invalid raw outputs before sampling.
  It is not a physical-batch iteration or elapsed-time comparison.
  7.80% timeout, 3.26% timeout in the gate, 1.40% timeout and eventual success
  in that gate. Pending gates therefore describe less than half the timeouts;
  improving that stage alone does not repair the general tail.
- Separate Qwen hidden-logit run, reported per fixed 32-context panel:
  9/1,536 fallback cases under 640 draws, mean 92.8 draws, and one-sided 95%
  Bernoulli-KL upper endpoint .011983 on the panel-average timeout probability
  (solve n KL(9/1536 || u)=log(20)). For the ideal IID/pseudorandom replay
  model, this bounds **panel-average marginal full TV** by 1.20 percentage
  points, without trusting upward-biased empirical full TV. Independent
  contexts are not inferred; for that use a population analysis. Observed
  TV contrasts vs factorial and mix23 are inconclusive; no latency claim.

Reproduce on M4 with Python+NumPy:

```sh
P=experiments/a1_fractional/budget_hull/deadline_residual_replay.py
D=results/local_runs/a1-deadline-residual-20261204
I=results/local_runs/a1-critical-frontier-20261204-y4ag2myo/calm_counts.json.gz
python "$P" --input "$I" --out "$D/dev_strong.json" --split dev --reps 192
python "$P" --input "$I" --out "$D/holdout_strong.json" --split holdout --select-from "$D/dev_strong.json" --reps 256
```

Strong-control holdout SHA-256: `060ebe8847735e68d263248c594da2b75ace53660cd0c4d9f2da9d5eb5a9e641`.
Qwen receipt SHA-256: `03ffacf3e2c7fa76e92fa5bb6594e47b9d11053a3be435437d09760fcb2e040f`.

### Tighter cap sensitivity

At hard cap **256 valid draws** on the same archive, the dev winner kept
no pending proposal and used exponent 3.5. It consumed 150.3 draws on
average and timed out before fallback 30.97% of the time. Cross-half
projected TV was .05793 vs .06236 for the independently tuned 256-draw
pure exponent-4 fallback: paired Δ -0.00444 [-0.01323,+0.00338].
This is not a win on fidelity, but a concrete effect/precision estimate;
the low-cap result reinforces dropping the extra phase-specific knob.
Run the same commands with --cap 256 and distinct output filenames.

### Independent red-team foil

With just the histogram, apply a leave-one-out jackknife to normalize the
factorial score. For counts n_j, score w_j=g(n_j), W=sum w_j, and
delta_j=g(n_j)-g(n_j-1), the average one-delete output mass of j is
V_j=w_j sum_i[(n_i/N)/(W-delta_i)]-(n_j/N)delta_j/(W-delta_j).
Use positive-part projection and renormalization of
N*w_j/W-(N-1)*V_j (revert to uncorrected rule for degeneracy). This is
linear in distinct label count. Independent replay (1,024 paths per
source half) gives .04460 on the same old 48 contexts, vs .04546 for the
hybrid; hybrid-minus-JK +.00086 [-.00051,+.00226]. This is a stronger
exploratory comparator, not a fresh-clock test; the leading claim must be
noninferior fidelity at lower cost, not lower TV.

Independent red-team outputs: `results/local_runs/a1-deadline-baseline-audit-20261204/replay.py`
and `jk640.json` (SHA-256 `6ae5d1815a53dcfb6add26e7f80310b590cc88edd3808278ceed0361bdafcf36`).

## Independently certified cheap comparator: fractional factorial envelope

For fixed n, k=floor(alpha), and the binomial count C of one label,
define w(j)=(j)_alpha/(n)_alpha using the Gamma falling factorial for
j>=k. The score L=w(C) 1{C>=k+1} and the score U=w(C) 1{C>=k}
satisfy E L <= p^alpha <= E U. To see this, divide the two expectations
by p^alpha and combine factorials into generalized binomial terms.
Differentiation telescopes; for first term j=m, the only surviving
boundary term is proportional to (m-alpha) p^(m-alpha-1)(1-p)^(n-m).
Thus m=k+1 is increasing to 1 and m=k decreases to 1. At p=0 the
original expectations are both zero. Tuning only the score on C=k
interpolates between the two certified unnormalized moments. This does
not make the normalized plug-in sampler unbiased.

A full-TV upper bound survives normalization. Write
Lambda=sum_i E L_i, Utotal=sum_i E U_i, choose V between the two
coordinate scores, W=sum_i V_i, and M=E W>0. Return V/W when W>0;
otherwise choose any observed label. Both q_alpha and E V/M dominate
the subprobability E L_i/Utotal; hence their TV is <=1-Lambda/Utotal.
Since E V/M=E[(W/M) Qhat], where Qhat is the per-block return law,
TV(E Qhat,E V/M) <= E|W-M|/(2M), including W=0 (where W*Qhat=0).
Summing gives a sample-only full-TV bound depending on three scalar
block statistics; bound the absolute deviation with sqrt(Var W) if
desired. All normalized block totals are in [0,1]: for j>=k the
quantity (j)_alpha/j is increasing, so w(j)<=j/n. For unknown moments,
use independent blocks and simultaneous one-sided bounds. This certificate
does not apply unchanged to a prefix selected for being slow: its
conditional occupancy is not binomial. It is a strong pure
approximation comparator, not a universal tight certificate.

Sharper normalization envelope: put D=Utotal-Lambda and use a common
theta in V=L+theta(U-L). The initial 1-Lambda/Utotal term can be replaced
by min{D/Utotal, max(theta,1-theta)D/M}. Indeed the two signed parts of
p^alpha-E V have masses at most (1-theta)D and theta D respectively;
dividing the coordinatewise unnormalized overlap by the larger total
mass gives a lower bound on the normalized overlap. This is separate
from the same MAD(W)/(2M) penalty.

The stronger cheap foil also matches mean draw use on the archived panel:
choose count threshold 6 with probability 11/16, or 12 otherwise (fit on
dev only); at fixed chronological gates 64,128,256,384,640, stop at the
first gate hitting the threshold or at the cap, and return the clipped
jackknife. Holdout adaptive JK .04425 projected TV and 218.14 valid draws;
hybrid .04546 and 213.42. Hybrid minus JK +.00121 TV
[-.00088,+.00338] and -4.72 draws [-11.42,+1.65], both intervals include
zero. This closes the old CALM claim of both fidelity and mean-draw
superiority on this archive. A distinct sequence-level certificate
remains worth running; a fresh word-level experiment must use this
adaptive arm in addition to any fixed-arm controls. Source: sibling
`adaptive.py` and `adaptive.json` in the independent red-team directory.

Envelope at 640 (theta=0 selected on dev) reached .04640 vs hybrid .04546;
paired hybrid-minus-envelope -0.00095 [-0.00325,+0.00122]. The certificate
is a theoretical option; these scores measure projected empirical TV, not
the certificate itself. Receipt `holdout_envelope.json` SHA-256
`6e9a9ac23d5506f85e43efccab5de5def63448543d903e64f7bf8189662e45da`.

### Qwen: an actual full-TV comparison on the existing fixed panel

An independent evaluation-only study fixed witness events using simulation
from the evaluation logits and then scored them on disjoint blocks of
actual categorical draws. Candidates only saw labels. On the 32 fixed
nonmath contexts, with 95% familywise bounds, 640-cap Wald has average
full-TV upper .01388 (its one-sided component is 99%). At fixed budget
96, close to Wald's mean 92.82 but not its hard cap or p95, the baseline
full-TV lower bounds are .06178 (factorial), .04576 (mix23), .03690
(exponent 3), and .00605 (jackknife, inconclusive). The first three
comparisons are a positive witness at similar mean logical draws, **not**
dominance against tuned jackknife or at matched deadline. At fixed 640
no baseline lower bound exceeds the Wald upper bound. The 32 prompts
were previously examined; a true independent AR test is still pending.
M4 receipt: `results/local_runs/a1-deadline-baseline-audit-20261204/qwen_fixed_panel.json`,
SHA-256 `40602616cc8bd903c3cfd6109ca3701f9838232645a6ae67bffdc5b32b50baf2`.
Adaptive CALM final warning-free receipt SHA:
`c1af5b84f220f00cde6f6f8ec9cf39bec871a9529e3e29856a57d8e7170ca7c9`.

### Prior-art boundary of the Gamma arm

[Adibi & Krysta, Appendix A.4, Eq. A.2 and Lemma A.3](https://arxiv.org/html/2610.28999v1#A1.SS4)
already use the identical nonnegative lower-arm Gamma transform for
Poisson counts to estimate scalar Renyi entropy. Appendix A.5 extends
it to signed low-count scores. Do not claim priority for the transform,
the lower-arm shape, or the incomplete-beta identity. The objects
here are fixed-n binomial lower and upper arms differing only at
floor(alpha), a bound on the returned label law after normalization,
and a separate minimax hard-cap theorem.

### Second-order normalization error from paired independent blocks

This sharpens only the normalization penalty of the fixed-size Gamma arm
(the preceding unnormalized bracket is unchanged). Let $V$ be a
nonnegative score vector from an IID block, $W=\sum_i V_i$,
$\mu=\mathbb E W>0$, and let $\widehat Q$ be its categorical return
law, with any probability-vector fallback if $W=0$. Then
$V_i=W\widehat Q_i$ always. Assuming finite second moments, direct
expansion gives the exact identity
$$
 \mu^2\left(\mathbb E\widehat Q_i-\frac{\mathbb E V_i}{\mu}\right)
 =\mathbb E[(W-\mu)^2\widehat Q_i]-\operatorname{Cov}(V_i,W).
$$
The first term on the right is nonnegative and sums to
$\operatorname{Var}(W)$. If $(V',W')$ is an independent copy, then
$2\operatorname{Cov}(V_i,W)=\mathbb E[(V_i-V_i')(W-W')]$.
Consequently the normalization contribution to full marginal TV is at most
$$
 \min\left\{\frac{\mathbb E|W-\mu|}{2\mu},
 \frac{\operatorname{Var}(W)+
    \tfrac12\mathbb E[|W-W'|\,\lVert V-V'\rVert_1]}
      {2\mu^2}\right\}.
$$
Add the unnormalized-bracket term already proved above. The paired term
uses only two batch totals and the score vectors on their union of labels;
no evaluation logits or target probabilities are required. On fixed regular
laws, if both $\operatorname{Var}(W)$ and
$\mathbb E\lVert V-V'\rVert_1^2$ are $O(1/n)$ and $\mu$ stays bounded
away from zero, Cauchy–Schwarz makes the second expression $O(1/n)$,
not just $O(n^{-1/2})$. These conditions/rates are not claimed uniformly
over changing vocabularies or sparse spectra.

This is a population inequality, not a confidence interval from empirical
plug-ins. Use disjoint IID evaluation blocks (disjoint pairs for a simple
paired-mean interval), bound the scalar terms jointly with a lower
confidence bound on $\mu$, then form the minimum. The binomial Gamma
bracket still cannot be used on a failure-selected prefix. A different
observation model, independent Poisson counts with per-count scores,
gives $\operatorname{Cov}(V_i,W)=\operatorname{Var}(V_i)\ge0$; their
sum is $\operatorname{Var}(W)$, so the bound simplifies to
$\operatorname{Var}(W)/\mu^2$. This shortcut is **not** justified for
fixed-size multinomial blocks. If a Poisson batch is emulated under a
hard cap by falling back on overshoot, add the overshoot probability by
coupling and use the matching Poisson (not fixed-size) score calibration.

### Final fixed-Qwen-likelihood audit: a tradeoff, not dominance

A preregistered regeneration-based audit used 65,536 independent CPU
paths and audited 12,416 continuations of unfinished trials, with zero
unresolved. On the same 32 frozen Qwen laws, the adaptive jackknife's
average marginal full-TV exceeds the capped Wald hybrid by at least
0.0009798 (0.0980 percentage points), using a direct paired lower bound
in a 95% simultaneous family. Separate bounds were upper .0027853 for
Wald and lower .0032936 for adaptive jackknife. Mean valid draw use was
88.015 versus 72.768 (~21% higher for Wald). Thus neither dominates the
other in observed fidelity versus mean count. This is CPU simulation
from stored laws, not new model forwards, contexts, or a speed claim.
See `results/local_runs/a1-deadline-baseline-audit-20261204/REPORT.md`,
and `regeneration.json` (SHA-256
`a552247c36cdc750d94f2362af0d591ba4700ad39c7c0266e1784e92b86a667d`).
No more fixed-panel simulation is queued.
