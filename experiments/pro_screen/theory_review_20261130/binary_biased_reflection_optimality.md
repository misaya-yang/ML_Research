# Exact biased binary family by reflection and equality transfer

A globally exact sample-only binary factory produces r IID bits with
output odds the product of source odds to positive integer powers α_j.
Fix w_j>0, A=Σα_j w_j, and θ>0. At source logits 2θw_j charge
c_j=w_j tanh(θw_j) per query. Then expected charged cost is at least
rA tanh(θA). Equality for a policy at any θ is equivalent to equality
in the fair mean lower bound rA² at auxiliary prices w_j². Moreover,
in either model the lower bound is either attained or strictly below
the infimum. Prices are coupled to biases here, not arbitrary.

## Bound and transfer

P_± denote the reflected inputs with logits ±2θw_j. Let W=Σw_j D_j
be the stopped signed score and U=2s−r the output imbalance.
Transcript log-likelihood ratio is 2θW; the log normalizers cancel.
The mean signed increment conditional on querying j under P_+ is
c_j. Finite cost justifies summing the bounded stopped increments
by integrability. Thus transcript KL is 2θE_+ C, while output KL is
2θrA tanh(θA). Data processing proves the bound.
Equality means the transcript ratio equals the output ratio, i.e.
W=A U on stopped transcripts, by the KL conditional decomposition.

Under P_+, exp(−2θW_n), with W_n stopped at the n-th query, is the
likelihood martingale. Its terminal expectation is 1 by almost sure
termination at P_− and summation over finite terminal cylinders.
Nonnegative martingale convergence and equality of mean imply it is
the conditional expectation of its terminal value. At equality that
value lies in [exp(−2θrA),exp(2θrA)], so |W_n|≤rA at every prefix.
Finite-prefix equivalence transfers this to fair. Orthogonality under
fair gives EΣw_j² N_j(T∧n)=E W_n²≤r²A²; monotone convergence gives
finite mean and L² convergence, so EΣw_j² N_j=E W_T²=rA², using
W_T=A U and exact fair output.

Conversely, fair equality gives W_T=A U by the stopped-score identity.
Fair L² martingale conditioning bounds |W_n|≤rA. Under P_+ that
same bound and conditional drift give E_+ C(T∧n)=E_+ W_n≤rA,
so the cost is finite and E_+ C=E_+ W=rA tanh(θA).

## Attainment at the infimum, including arbitrary m and r

Suppose a sequence of globally exact policies approaches the biased
bound. Its P_+ tails are uniformly tight by bounded mean cost and
the conditional KL residual Δ tends to zero. Let Q combine the
P_− output marginal with the P_+ transcript conditional given y, and
M=max_y P_−(y)/P_+(y). Then Q≤M P_+ and D(Q||P_−)≤MΔ, so Pinsker
gives P_−(T>n)≤M P_+(T>n)+sqrt(MΔ/2), implying uniform tightness at
P_− (the finitely many initial policies individually terminate).

Take a diagonal limit of the finite-history next-action probabilities.
Tightness gives stopping and exactness at both anchors, and Fatou
gives cost at P_+ no greater than the bound. Reflection at those
two anchors gives the bounded score strip, and local equivalence
transfers it to **every interior input**. Fix such an input with
q=min_j p_j>0. Choose L with L min_j w_j>2rA. Conditional on a
running prefix, the probability of termination within L queries
is at least q^L: insist on heads on every query before stopping;
L such heads without stopping would leave the strip. Hence the
limit stops geometrically under every interior input. For any y,
its probability of producing y by any finite cutoff is the limit
of the corresponding probabilities for the exact approximants,
each at most the target probability. Sending the cutoff to infinity,
the limit's output probabilities sum to one, so all inequalities
are equality. The limit policy is globally exact, not just exact
at two anchors. Therefore if a fair-optimal policy does not exist,
the biased infimum is strictly above the bound.

The same strip argument also applies directly to fair mean minimizing
sequences: tightness at fair and the L² stopped-score tail bound
permit passage of E[D_j U]=rα_j and the fair output law to the
finite-cylinder limit, giving equality and the strip. Thus absence
of an attainable fair optimum gives a strictly positive fair
infimum gap as well. Neither argument gives an explicit gap size.

## Fully classified example

For α=(1,1), r=1, attainment iff max(w_j)/min(w_j) is an integer,
by the fair classification. Integer ratios use the universal
excursion sampler; all others have a strict infimum gap at fixed θ.
Weights (2,1) and θ=1/2 give source logits (2,1), prices
(2 tanh(1), tanh(1/2)) and exact optimum 3 tanh(3/2).

[Fair classification](binary_weighted_two_source_classification.md) ·
[Conditional runtime](binary_weighted_conditional_runtime.md)
