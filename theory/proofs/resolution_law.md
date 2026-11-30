# Outcome resolution and the cost of sharing a trajectory

Fix one problem, one sampler and a terminal binary outcome \(Y\). Include the problem, remaining horizon and all information available to the sampler in its state. Let \(\mathcal F_\tau\) be the information at a bounded stopping time and \(V=E[Y\mid\mathcal F_\tau]\). A terminated trajectory is absorbing, with \(V=Y\). Write \(p=E[Y]\), \(\sigma^2=\operatorname{Var}(V)\), and \(g=\sigma^2/[p(1-p)]\) for \(0<p<1\). Let \(L\) be the cost of a fresh trajectory, \(\ell=E[L]\), and \(c=E[L_{\leq\tau}]/\ell\). All fresh suffixes below use the original conditional transition kernel, cap and terminal grader.

The conditional-expectation martingale gives \(E[V]=p\) and \(E[VY]=E[V^2]\). The law of total variance gives \(0\le g\le1\) and monotonicity along an increasing filtration. Normalized Brier resolution and Tjur's discrimination coefficient give classical statistical interpretations of this quantity. Compute enters through the cost of reaching the state and the action taken there.

## T1. Resuming a checked failure [PROVED+CHECKED]

The conditional success probability of a fresh suffix selected by an original failure is \(p(1-g)\). Indeed \(E[V(1-Y)]=p-E[V^2]\), and division by \(1-p\) gives the result. If \(R'\) is the cost of that **new** suffix, its marginal successes per unit cost relative to fresh sampling are

\[
\frac{p(1-g)/E[R'\mid Y=0]}{p/\ell}
=\frac{(1-g)\ell}{E[R'\mid Y=0]}.
\]

The expression equals \((1-g)/(1-c)\) when \(E[R'\mid Y=0]=(1-c)\ell>0\). A deterministic remaining horizon suffices. With variable lengths, failure selection changes the prefix distribution and can change conditional mean suffix cost. A practical checked-retry unit includes the original attempt as well. Its success is \(p+(1-p)p(1-g)\) and its mean cost is \(\ell+(1-p)E[R'\mid Y=0]\).

check: archive/resolution_law/tests/check_identities.py

## T2. Outcome-conditioned measurements [PROVED+CHECKED]

The mean suffix value on an original success is \(E[V\mid Y=1]=E[V^2]/p=p+(1-p)g\). Together with T1 this gives \(E[V\mid Y=1]-E[V\mid Y=0]=g\). Given \(p\) and representative traces from each outcome stratum, either conditional mean identifies \(g\). Sharing an estimated \(p\) or a set of problem IDs induces dependence between the two estimates. Pair them in the uncertainty calculation. An index that an absorbed path never reaches contributes its terminal outcome under the stated absorbing stopping convention.

check: archive/resolution_law/tests/check_identities.py

## T3. Pair branching at equal expected cost [PROVED+CHECKED]

With independent suffixes given the shared prefix, pair failure is \(E[(1-V)^2]=(1-p)^2+\sigma^2=(1-p)[1-p(1-g)]\). One pair costs \((2-c)\ell\) in expectation by the tower property applied to the fresh suffix cost. In the plan's fractional-unit replay, independent sampling at that cost fails with probability \((1-p)^{2-c}\). Writing \(h(u)=-\log(1-u)\), branching gains precisely when

\[
h(p(1-g))>(1-c)h(p)
\quad\Longleftrightarrow\quad
g<g_*(p,c)=\frac{(1-p)^{1-c}-(1-p)}{p}.
\]

For \(0<p,c<1\), strict convexity gives \(h((1-c)p)<(1-c)h(p)\), hence \(g_*<c\). The Taylor expansion gives \(g_*\to c\) as \(p\downarrow0\). A fixed positive gap \(c-g\) suffices at small \(p\). The diagonal is therefore a necessary boundary and a first-order neutrality line. The exact finite-probability neutral point is \(g_*\).

check: archive/resolution_law/tests/check_identities.py

## T4. Multiple siblings and optimal depth [PROVED+CHECKED]

For \(m\) conditionally independent suffixes the probability of no success is \(\Phi_\tau(m)=E[(1-V)^m]\). Given \(K\ge m\) suffixes with \(s\) successes, sample an unordered subset of size \(m\). The fraction of all subsets containing only failures is \(\binom{K-s}{m}/\binom Km\). Taking expectations first over the suffix outcomes, then over the prefix, proves unbiasedness. A conditionally independent original suffix supplies one further draw. For an absorbed state, every suffix is deterministically equal to the same terminal outcome.

The mean unit cost is \([m-(m-1)c]\ell\). On a single problem the optimal admissible \((\tau,m)\) in fractional replay maximizes \(-\log \Phi_\tau(m)/([m-(m-1)c]\ell)\). A cell-wide action maximizes the average of problem-level successes at the specified budget. For a necessary condition, bias the prefix distribution by its failure probability. Then \(\Phi_\tau(m)/(1-p)=E[(1-V)^{m-1}\mid Y=0]\ge[1-p(1-g)]^{m-1}\) by T1 and Jensen. A strict branching gain therefore requires the T3 inequality for all \(m\ge2\).

Higher moments determine the residual difference. In the binomial expansion of \(\Phi_\tau(m)\), a rare, highly predictive state can give \(E[V^3]\) of order \(p\). Truncation after \(E[V^2]\) then loses a leading term. The numerical witness file gives two laws with the same \(p,g,c\) and opposite triple-branch preferences. Dropping the higher moments requires an explicit moment bound.

check: archive/resolution_law/tests/check_identities.py

## T5. Two-lane early coupling [PROVED+CHECKED]

Let two coupled states at depth \(d\) have the correct marginal law. Given the pair, propagate each lane independently with its own original conditional kernel. The gain in the probability of at least one success over independent lanes is

\[
[1-E[(1-V_1)(1-V_2)]]-[1-(1-p)^2]
=-\operatorname{Cov}(V_1,V_2)\le\sigma^2 .
\]

The inequality is Cauchy–Schwarz. For the fixed marginal value distribution with quantile function \(Q\), the sharp unrestricted optimum is \(p^2-\int_0^1 Q(u)Q(1-u)\,du\). Opposite ranking minimizes the cross-product by the rearrangement inequality. It attains the variance ceiling when \(V_2-p=-(V_1-p)\) almost surely, which requires symmetry around \(p\) for nonconstant values. Ranking entire states by their values may require an oracle unavailable to a token coupling. At other budgets and lane counts one must derive the corresponding unit or joint failure law. A positive two-lane gain can occur on the diagonal.

check: archive/resolution_law/tests/check_identities.py

## T6. Selecting partial trajectories [PROVED+CHECKED]

For a single cut, \(n\) independent parents and \(r\le n\) distinct selections, conditional expected mean success is the mean of the selected \(V\)'s. Sorting achieves its maximum at the top \(r\). The same ordering maximizes conditional probability of any success, with value \(1-\prod_{j\le r}(1-V_{(j)})\) for descending order and independent suffixes. With replication allowed the optimum becomes \(1-(1-\max_j V_j)^r\). Convexity of the top-\(r\) mean gives an upper bound *in expectation* from conditionally unbiased bank values. The sample top mean carries Monte Carlo uncertainty.

For a multistage population policy, fix the number \(n_j\) of independent propagations issued after each selection stage \(j\). Allow repeated parents and any measurable allocation. Starting at the first cut with true values \(v_1,\ldots,v_n\), any-success probability is at most \(1-(1-\max v_i)^{\prod_j n_j}\). To prove this, use backward induction on the failure probability. For independent propagated children with values \(W_i\), the inductive lower bound is \((1-\max W_i)^M\ge\prod_i(1-W_i)^M\). Conditional independence factors its expectation. Jensen gives \(E[(1-W_i)^M]\ge(1-v_{\mathrm{parent}(i)})^M\). Multiplying proves the next induction step, beginning with a single terminal draw. Randomized ancestor choices are covered by conditioning. Average the envelope over first-cut parents, charge all NFE spent reaching the cut and all later propagation, and compare with independent sampling at that cost. The bound can be vacuous for a large population. It applies to the fixed-count FK arm, including repeated selections.

check: archive/resolution_law/tests/check_extended.py

## T7. Three mechanisms for resolution timing [PROVED+CHECKED]

Suppose a visible fatal event arrives with constant hazard \(\lambda\), success means survival to a deterministic horizon \(L\), and the sampler spends the full horizon. At time \(t\), a surviving path has value \(e^{-\lambda(L-t)}\), and a failed path has value zero. The resulting normalized variance is \((e^{\lambda t}-1)/(e^{\lambda L}-1)\), convex in \(t\) and below the chord \(t/L\) for interior \(t\) and positive hazard. The discrete geometric-survival form has the same proof.

If an outcome independent of its disclosure time \(J\) is revealed once, and the history carries no other information, \(V_t=p\) before disclosure and \(Y\) afterward. Thus \(g(t)=P(J\le t)\). A uniform disclosure time and deterministic constant-rate compute give a linear profile. If an initial observed choice \(A\) already determines the terminal outcome, the entire resolution occurs at the choice. A partially predictive choice resolves \(\operatorname{Var}(E[Y\mid A])/[p(1-p)]\). More generally, the expected squared increments of the posterior martingale add by orthogonality. Linearity follows when these increments are proportional to the increments of cumulative cost.

check: archive/resolution_law/tests/check_identities.py
check: archive/resolution_law/tests/check_extended.py

## T8. Aggregating problems [PROVED+CHECKED]

For a unit with conditional success \(S_i\) and expected cost \(C_i>0\) on problem \(i\), fractional replay assigns \(P_i(B)=1-\exp(-Bz_i)\), where \(z_i=-\log(1-S_i)/C_i\), with the appropriate endpoint limits. Cell gain divides the mean \(P_i(B)\) by the corresponding mean for i.i.d. sampling. Exactness here refers to evaluation of this interpolation for known unit moments. A hard token ceiling and a random number of complete units define a different stopping experiment.

The profile \(G=\sum_i\operatorname{Var}_i(V)/\sum_i p_i(1-p_i)\) weights \(g_i\) by the largest variance a problem can resolve. At small \(p_i\), these weights approach weights proportional to \(p_i\). Cost and depth heterogeneity still affect gain. The counterexample in the exact receipt swaps full-resolution and unresolved prefixes across two unequal success probabilities while holding the entire aggregate profile fixed. Pair branching reverses preference.

For a common \(B\) and finite \(\operatorname{Var}(z_i)\), the concavity and second-derivative bound of \(f(z)=1-e^{-Bz}\) imply \(0\le f(Ez)-E f(z)\le B^2\operatorname{Var}(z)/2\). This bounds the error from averaging rates before applying the budget function. Compute \(S_i,C_i\) before aggregating.

check: archive/resolution_law/tests/check_extended.py

## T9. Finite-bank estimators [PROVED+CHECKED]

With \(K\) independent Bernoulli suffix outcomes given \(V=v\), \(s(s-1)/[K(K-1)]\) estimates \(v^2\) without bias. Products from independent parent trajectories estimate \(p^2\). For a failure value \(q=1-v\), the conditional variance of the subset estimator of \(q^m\) is

\[
\sum_{j=0}^m \frac{\binom mj\binom{K-m}{m-j}}{\binom Km}
             (q^{2m-j}-q^{2m}).
\]

Indeed two uniformly chosen subsets overlap in \(j\) positions with the displayed probability, and their joint all-failure event uses \(2m-j\) distinct independent draws. Taking \(q=v,m=2\) gives the second-moment variance. For independent parent clusters, the total variance adds the between-parent variance of the conditional mean to the mean of these conditional variances, with the corresponding cluster weights.

For numerator \(N=\operatorname{Var}(V)\) and denominator \(D=p(1-p)>0\), unbiased component estimates do not imply an unbiased ratio. With a denominator bounded away from zero and controlled higher moments, the second-order bias is \(N\operatorname{Var}(\widehat D)/D^3-\operatorname{Cov}(\widehat N,\widehat D)/D^2\), plus the Taylor remainder. A sampled zero denominator leaves the per-problem ratio undefined. Pool the component estimates for \(G\) before dividing. Use the same resampled problem IDs across depths and policies, or the same blocks of diffusion roots, and recompute costs, ratios and area in each replicate.

check: archive/resolution_law/tests/check_identities.py
check: archive/resolution_law/tests/check_extended.py

## T10. A pilot-charged safety statement [PROVED+CHECKED]

Fix the deployment population, sampler, available policies and budget \(B\). Suppose a simultaneous lower confidence event with probability at least \(1-\alpha\) covers every uncharged gain inspected by the selector. Select the largest lower bound only when it exceeds unity, with i.i.d. as fallback. On this event, the selected policy has uncharged success at least the i.i.d. success at \(B\).

For a fixed repeated unit, each fractional-replay success curve is concave in budget and vanishes at zero. Their mean \(P\) shares those properties. Charging a pilot cost \(0\le d\le B\) leaves \(P(B-d)\ge(1-d/B)P(B)\), so charged gain is at least \(1-d/B\) whenever baseline success is positive. With heterogeneous costs use the largest charged fraction among the evaluated problems. A threshold \(1-\delta\) gives the product lower bound \((1-\delta)(1-d/B)\). A changing live population size or integer-budget policy requires its own cost-to-success bound.

For a finite demonstration, each arm's paired unit-cost Bernoulli difference lies in \([-1,1]\). Subtracting \(\sqrt{2\log(M/\alpha)/n}\) from each of \(M\) empirical mean differences gives a simultaneous lower bound by Hoeffding and the union bound. The synthetic check charges every pilot draw across its declared deployment size. The practical bank allocator uses bootstrap bounds on nonlinear replay estimates. Whether those bounds cover a new test population and whether the charged allocator meets G3 are empirical questions.

check: archive/resolution_law/tests/check_extended.py

The sealed exact-check inputs, extremal witnesses and per-target discrepancies are retained in the weekend run's analysis/theory/exact.json. The independent T1–T10 review memos and their separate reproduction code are in its reviews/redteam directory.
