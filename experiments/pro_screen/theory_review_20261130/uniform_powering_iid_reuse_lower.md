# IID reuse lower bounds for exact powering with a charged oracle cache

Research note. Counts all oracle calls, even preprocessing. Holds with
adaptive fixed-price source selection and any reuse of acquired samples.
The output law is r IID powered/monomial draws, not r correct marginals.
This is a lower bound, not a matching multi-output algorithm.

## Hidden-label list argument (weighted adaptive form)

At the base, m sources share the same uniform U_N. Let c_j>0 be their
fixed query prices, α_j positive integers, and A=Σ_j α_j√c_j. Under
alternative i∈[N], tilt source j at label i by exp(h_j), with h_j≥0.
Set Λ(h)=log[1+(e^h−1)/N], d_j=h_jΛ'(h_j)−Λ(h_j),
v_j=h_j²Λ''(h_j), D=max_j d_j/c_j, V=max_j v_j/c_j, H=Σ_j α_j h_j.
At total cost t censor before any next call that would exceed budget.
For b>tD let β̄=min(1,tV/(b−tD)²) and R=1−[(N−1)/(N−1+e^H)]^r.
If each admissible input's r-output law is within joint TV ε of the
IID product, then at the all-uniform input
  P(C>t) ≥ R−ε−β̄−r e^b/N−(β̄+sqrt(2β̄+e^b/N))/2.

Proof: the censored likelihood R_i against the base includes the seed
and uses predictable real query choices (and dummy increments 1).
Alternative log likelihood drift is ≤tD and martingale variance ≤tV;
the truncated alternative mass is ≤β̄. Off-diagonal R_i R_l is a
nonnegative supermartingale under the base since a real-source query
has cross-factor 1−[(e^{h_j}−1)/(N−1+e^{h_j})]². Termwise truncation
at e^b therefore gives the indicated TV bound for the uniform mixture,
exactly as in the one-output proof. Early stopping now reveals at
most r labels; summing over the early tuple and bounding at e^b gives
≤β̄+r e^b/N probability of early correct inclusion under the mixture.
Correct inclusion overall is ≥R−ε. Transfer late stopping via TV.
All output and timing side information is part of the ordinary
censored experiment; free access to precomputed draws is not allowed.

Let L=log(N/r)→∞, choose h_j=(L+√L)√c_j/A, and assume max h_j→0.
Uniformly d_j/c_j=(1+o(1))(L+√L)²/(2NA²), and V=O(D).
With η=L^(−1/4), t=(1−η)L/D, b=(1−η/2)L, obtain
  P(C>(2−o(1)) N A²/log(N/r))≥1−ε−o(1).
When the h_j only stay bounded, the sharper statement uses (1−o(1))L/D.
In the one-source case this gives (2−o(1))Nk²/log(N/r) for k/L→∞.
The testing comparator above threshold (1+η)L/D needs just one
source maximizing d_j/c_j: rank the likelihoods and keep the top r.
The true likelihood clears e^{(1+η/2)L} with probability 1−o(1).
The expected number of wrong likelihoods above that threshold is
≤r exp(−η L/2), by the cross moment. This only recovers the planted
index in a list, not the target product law.

## Local product information gives a separate tail lower bound

Let f be bounded with |f|≤1, take values +1 and −1 on equal halves
of U_N (for odd N take 0 on the remaining label). At source j tilt
by exp(θ√c_j f). The exact monomial output law is U_N tilted by θ A f.
The r IID base and tilted output laws, B0 and Bθ, satisfy
  TV(B0,Bθ)≥1−exp(−c r(θ A)²)
for |θ A|≤1 and an absolute c>0, uniformly in N≥2. Indeed their
one-observation affinity is exp[Λ_f(u/2)−Λ_f(u)/2] for u=θ A, with
Λ_f(v)=log E_U exp(vf). On [−1,1], the log-normalizer has second
derivative bounded below by an absolute positive constant since both
+ and − halves retain positive mass. Affinity tensorizes, and
1−TV≤affinity.

At an oracle cutoff t the base-to-alternative censored KL is at most
θ²t/2: per call the centered log normalizer is ≤θ² c_j/2, and
predictable censoring preserves total cost ≤t. Thus censored TV ≤
|θ|√t/2. Couple the two censored transcripts maximally. When they
agree and the base finishes by t, they agree on the entire output.
Completing each transcript with its own conditional output law gives
  TV(actual outputs) ≤ censored TV + P_base(C>t).
Consequently
  P_base(C>t) ≥ 1−exp(−c r(θ A)²)−|θ|√t/2−2ε.
Only the factor 2ε uses approximation on *both* inputs.

For exact outputs and r→∞, any t=o(r A²) has survival 1−o(1):
choose θ A=a/√r with a→∞ and a² t/(rA²)→0, and a≤r^(1/4).
Likewise for fixed joint TV ε<1/2 survival is at least 1−2ε−o(1).
A constant-quantile Ω(r A²) lower follows by choosing a large fixed
a and sufficiently small constant t/(rA²) (and for exact r bounded
the same order follows from an r-independent small θ A and suitably
small threshold for a fixed positive tail rate). This argument only
uses near-uniform alternatives and is not an assumption on sampler
estimation architecture.

## Exact expected cost with leading coefficient 1 in the local branch

For finite base expected cost, the uncensored stopped-transcript
base-to-tilt KL is at most E_base[C] max_j Λ_f(θ√c_j)/c_j; output
KL equals r Λ_f(θ A) by exactness and independence. Taking θ→0
gives E_base[C]≥r A². If the base expectation is infinite this is
automatic. This coefficient is separate from the high probability
list threshold and is not a matching exact upper.

## Implication and limitations

There are two different reuse barriers: list information
N A²/log(N/r) in the stated regime, and local product information
r A² even with arbitrary correlation in how internal states are
computed. For r≈N/log N, the list term alone grows from the
single-output N A²/log N to N A²/log log N. Conversely, at r of
order N the list asymptotic above is not applicable, but the local
bound remains. Merely repeating an exact draw attains correct
marginals and evades both joint guarantees. No new claim of priority
and no matching exact sampler for the joint law.

Related: [one-output weighted lower](uniform_powering_tail_by_cost.md).
