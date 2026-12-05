# A fixed-law certificate for Wald's expected query savings

At alpha = 11/4, let x = Z_2 be the probability that two independent oracle answers match. For any countable law with x ≤ 4/25, order-two Wald with the square-CFTP proposal uses strictly fewer expected oracle calls than both square-CFTP + Mendo and early-abort IID double-match rejection + Mendo. This is for eventual output, with no cap, on the same IID oracle. It is not a statement about answer accuracy or wall time.

## Proof

Let J be the mean first-repeat length, K be the mean square-CFTP cost, Z = Z_(7/4), and s = (2/J)^(3/4). Multiply the three costs by Z_(11/4): they become xKs + 2Z, xK + Z, and 2 + Z. The first formula is the stopped-collision identity; the second and third charge the fresh Mendo gate and, respectively, the CFTP cost or two draws per double-match attempt. Size-biased Jensen gives Z ≤ x^(3/4).

Put phi(z) = z - log(1+z). Poissonized repeat survival is exp(-sum_i phi(p_i t)), with the same expected time as the discrete draw count. Since phi(z) ≤ z²/2 and phi(z)/z² decreases (write it as the integral of u/(1+uz) over u in [0,1]), and max p_i ≤ sqrt(x), this gives sqrt(pi/2)/sqrt(x) ≤ J ≤ 2/sqrt(x).

Let M be the number of backwards collision maps; K = J E[M] since whether each next block is needed is determined before it is drawn. Every map is constant iff its first two marks coincide: a map leaves seen nonwinners unchanged and sends the rest to its winner. Thus E[M] ≥ 2−x and P(M>j) ≤ (1−x)^j. Pro's gate_theory.md, Theorem 5, bounds P(M>j) by (pi/2)rho^(j−2) for j≥2, rho=(1+exp(−2))/2. Use the former bound for j=0..3 and the latter from j=4. Then E[M] < B(x) = 1+(1−x)+(1−x)^2+(1−x)^3+1.18, as the geometric tail is 1.170821.

* Versus direct: xKs + Z ≤ 2 B(x) x^(7/8) + x^(3/4). This increases up to x=0.16: B≥2 and B'≥−6 give xB'+(7/8)B>0 there. Using 0.16^(7/8)<.202 and 0.16^(3/4)<.253 gives <1.997595<2.
* Versus CFTP+Mendo: xK(1−s)/Z is at least (5/4)x^(−1/4)(2−x)[1−(2 sqrt(x)/(5/4))^(3/4)]. Every factor decreases while positive up to 0.16; at 0.16 the product is >1.0344.

The frozen shape gate implies x<0.16: let a≥b be the head masses and w=1−a−b. Then tail Z_2 ≤ w^(3/7)[(a^(11/4)+b^(11/4))/4]^(4/7) by Hölder and the powered top-two condition. If a+b≤1/3, weak majorization by (.30,1/30) and w≤1 give total x≤.159485. Otherwise, weak majorization by (.30,.10) and w≤2/3 give x≤.158972.

## Archive application: fixed-histogram certificate is not the shape gate

| 7B archive | Whole-pool certified (Wilson 95%) | First-half criterion→second-half estimated cost win precision (Wilson 95%) | Accuracy vs majority |
|---|---:|---:|---:|
| AIME60 | 47/60 [66.4%,86.9%] | 44/44 [92.0%,100%] | 50/60 [72.0%,90.7%] vs 90.0% |
| MATH500 L4, distinct 32-question archive | 2/31 [1.8%,20.7%] | 1/1 [20.7%,100%] | 24/29 [65.5%,92.4%] vs 79.3% |

Second-half cost labels are reused from the existing uncapped expected-cost comparison (inner CFTP Monte Carlo); no new sampling or GPU runs. The test on MATH500 is too small to support precision claims. The AIME certificate is a high-precision screen, not the best binary classifier nor proof of underlying-model prevalence. It is much broader than the frozen shape gate; neither gate nor the MLX continuation rule changes. Empty valid-label histograms are unavailable, not losses. For population estimates at finite depth, the U-statistic sum_i c_i(c_i−1)/[n(n−1)] removes plug-in bias, but does not by itself certify the threshold.

Reproduce from the same archive banks and preexisting cost receipts:
`python -B experiments/a1_fractional/core_readout/m4/collision_certificate.py SOURCE.jsonl HALF_COST_RECEIPT.json OUTPUT.json`. The saved result JSONs include question IDs and valid counts per half.

## Opposite certificate: when direct must beat Wald

Under the same assumptions, x ≥ 23/50 certifies direct beats Wald (no statement about CFTP+Mendo). The normalized difference Wald minus direct is xKs+Z−2. Use K≥J(2−x), Z≥x^(7/8) by sequence-norm monotonicity, and J≥1+1+(1−x)+(1−3x+2Z_3)≥4−4x+2x², where the last step follows by size-biased Jensen. The normalized difference is at least
`2^(3/4) x(2−x) (4−4x+2x²)^(1/4) + x^(7/8) − 2`.
Writing u=(1−x)² makes the first term proportional to (1−u)(1+u)^(1/4), decreasing in u. Hence the bound increases with x. At 23/50, conservative rational bounds 1.681, 1.267 and .506 on the three powered factors already give a positive difference; verify each by taking fourth/eighth powers. The interval (0.16, 0.46) is not classified.

Counting fixed histogram collision probabilities from the same sources at the above thresholds: 7B AIME60 has Wald-certified 47, direct-certified 3 (5.0%, Wilson 95% [1.7%,13.7%]), unresolved 10. Distinct 7B MATH500 L4 archive has Wald-certified 2, direct-certified 23 (74.2% of 31 usable, [56.8%,86.3%]), unresolved 6, missing 1. This is not the original structural screen or a population classification. To reproduce counts, group valid labels from the source by PID, compute n = total valid and S = sum of squared counts, and check 25S ≤ 4n² or 50S ≥ 23n²; neither when n=0.

## Optional exact hedge, not used in the frozen experiments

Try one untruncated direct rejection attempt. If it rejects, start Wald on fresh IID draws. The direct attempt's probability of returning i is p_i^alpha, and the fallback law is identical after normalization, making the mixture exact. Let z = Z_alpha and D,W be the eventual direct and Wald costs. The hedge cost is H=zD+(1−z)W. Moreover H−W=(2+Z)−zW ≤ 2−Z ≤ 2 because zW≥2Z. Thus it approaches the point-mass optimum of three draws (and attains it on a point mass), improves on Wald whenever direct wins, and adds at most two expected draws to Wald anywhere. This does not guarantee better performance than the faster arm and does not establish finite-deadline exactness or speed.

## Why collision probability and support size cannot decide the middle

At alpha = 11/4 take A = (1564,1145,1144,1,1,1,1,1,1,1)/3860 and B = (28,4,4,4,2,2,2,2,1,1)/50. Both have ten labels and x = 17/50. The ratio of expected calls Wald/direct lies in [1.10383488,1.10383493] on A and [0.95312954,0.95312955] on B. Direct beats CFTP+Mendo on both, since xK > 2. Hence the cheapest of the three methods flips even with both summaries held fixed. This rules out universal exact classification from the two summaries; it does not rule out a useful empirical classifier or the existing sufficient thresholds.

For the certificate, a square collision map with distinct prefix set D and repeated winner w in D has probability |D|! p_w product_(i in D) p_i. Write E = D minus {w}; on a set S the image is S intersect E, together with w if S contains a point outside E. Starting from the whole support, propagate the mass of nonsingleton images, grouping interchangeable equal-mass labels. By reversal in law of a fixed finite sequence of IID maps this gives the backward coalescence survival P(M>j). Sum j = 0,...,25; bound the remaining sum by P(M>25)(1−x)/x since constant maps coalesce. The first-repeat mean J follows by summing the probabilities of a repeat-free prefix, so K = J E[M]. The script uses exact rational arithmetic for all these probabilities and rational enclosures of fourth roots for the cost ratio. Reproduce: `python3 -B experiments/a1_fractional/core_readout/m4/collision_counterexample.py`.

Matching both leading masses does not resolve the middle either. Take A' = (428,242,216,57,57)/1000 and B' = (428,242,163,163,4)/1000. Both have five labels, leading masses .428 and .242, and x = .294902. With j = 0,...,29 in the same certificate, Wald/direct is in [.9960749807,.9960749814] for A' and [1.0003740412,1.0003740417] for B'; both have xK > 2. These small margins prove the limitation exactly, not a large practical difference. The ten-label pair shows larger margins with fewer features held fixed.

For a *latent-law* certificate, not merely a plug-in histogram result, suppose the n valid labels are IID (for example, conditioning on the valid count at fixed raw depth with independent, identically distributed draws and per-draw filtering). Let U be the proportion of identical pairs across all n(n−1)/2 unordered pairs. U is the conditional mean over a uniform matching of floor(n/2) pairs of their collision fraction. Jensen on the exponential of the matching count gives the binomial Chernoff bound: under x ≥ c, for u < c, P(U ≤ u) ≤ exp(−floor(n/2) KL(Bern(u)||Bern(c))). Use c=.16 to attach the one-sided Wald guarantee to an underlying law rather than to observed frequencies. At per-question 95% the cutoffs in U are about .0601/.1068/.1217 for n=128/512/1024; adjust for multiplicity if making simultaneous claims. This conservative optional calculation is not the frozen empirical gate.

## One expected-cost crossover per integer interval

Fix the law, integer k, proposal and gate order r (r=k in replay42.py). Write beta=alpha−k, A=Z_k K, H=2+sum_{j=2}^{k−1} Z_j, J=mean r-fold collision time and c=r/J. With the same CFTP proposal and common fractional gate cost, faster(CFTP+Mendo, early direct rejection) is determined solely by A versus H. Multiplying Wald minus this comparator by positive Z_alpha gives
`g(beta)=A c^beta+(r−1) Z_(k+beta−1)−min(A,H)`.
At beta=0 it is positive. On any non-point-mass law it is strictly decreasing: c<1 and every positive p_i<1. Thus there is at most one crossover, and if g(1)<0 it is the unique root inside (0,1). On a point mass g is positive and constant. This checks the sign, not monotonicity of the *magnitude* of speedups, changing cohorts, alpha-dependent arm tuning, or capped/wall-clock results. At integer boundaries start a fresh comparison. The structural powered-head share also increases with alpha at fixed law: condition on head versus tail and use that all head masses are at least all tail masses. Gate incidence and stable-gate incidence on a fixed cohort are consequently nondecreasing for fixed raw thresholds.

If A is only bounded, the gap as a function of A is convex piecewise affine: the slopes below and above H are c^beta−1 and c^beta. The maximum over a finite interval is at an endpoint and the minimum is at H clipped to the interval. This allows an indeterminate label or bracketed crossover rather than treating a censored lower bound as an exact mean. Monte Carlo input intervals remain Monte Carlo sensitivity, not formal deterministic bounds. The replay reports cost only on gate hits; do not infer full-cohort mean-win prevalence, or monotonicity of win percentage *among* the selected questions, from those rows.
