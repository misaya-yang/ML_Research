# Known unequal oracle prices: a robust instance-optimal exact sampler

Fix positive integer exponents α_j, d=Σα_j, m sources and known positive
price c_j per independent oracle draw. Cost is V=Σ c_j N_j, not wall time.
On every positive-normalizer countable instance the following exact
algorithm achieves the optimal **pointwise order of weighted cost** even
against adaptive algorithms with global TV error at most any fixed
ε<1/2. Constants depend on d,ε but **not** on the cost ratios.

Let H=max_j α_j c_j, R_l=2^l H. Use fresh batches of sizes
    a_j(l)=2^l α_j floor(H/(α_j c_j)),   l≥0.
Thus R_l/(2c_j)≤a_j(l)≤R_l/c_j. Use the existing exact deletion envelope
g_α, A_l=∏_j binom(a_j(l),α_j), and B_l=E max_x g_α(C_:x) for the full
batch. Define R_* as the first scale with A_l Z≥16 B_l (never used as
input by the algorithm). Then
    E V_exact < (32/15) m R_*,
    Q_.75(V_exact) < 2 m R_*,
    P_base(V > κ_(d,ε) R_*) > (1−2ε)/4
for every universally ε-accurate competitor. At ε=1/16 the latter tail
is >1/4. The two expected costs and the common fixed-confidence costs
therefore match in order. At other ε, take q=1−(1−2ε)/4; the exact
q-quantile is O_(d,ε)(R_*) by doubling. This subsumes the equal-price
fixed-degree theorem but does not replace stronger degree-uniform
results on common uniform inputs.

## Proof

**Upper.** Deleting a fixed matching tuple leaves its samples independent
of the residual and the envelope; this works for arbitrary deterministic
per-source batch sizes. The usual Jensen bound gives failure ≤1/17
when A_lZ≥16 B_l. To thin scale l down to r, keep a_j(r) uniformly
selected positions in source j, independent across sources. For a
Vandermonde proper subindex β<α the full tuple retention coefficient
divided by the β retention coefficient is a product of d−|β| factors,
each ≤2^(r−l); apply this to a fixed maximizing label before thinning.
Thus B_l/A_l≤2^(r−l) B_r/A_r, so passed thresholds remain passed.
Finiteness follows from degrees d versus d−1. Each batch costs at most
mR_l; sum all earlier cost plus the geometric tail with ratio 2/17.
Through the first passing batch the cost is <2mR_*, accounting for
all earlier failures.

**Failed-scale reduction.** Set γ=1−2ε, δ=γ/32, J=1/δ, K=d² and
G=16d^d2^d. At failed scale R write a_j=a_j(l), W=Z∏a_j^α_j.
Then W<16d^d B_l by binomial lower bounds. If W>G, apply exactly
the padded delete-one maximum and conditional-event KL from the
[unweighted proof](monomial_approximation_robustness.md), with a_j
in place of α_j n. Its concentration bound is unchanged: it uses
Σ β_j² C_jx/(K+C_jx)²≤1/4, not relative tape sizes. It gives one
proper β of degree 1≤r<d and disjoint events E_x selecting x, with
probabilities u_x, sum S≥3/16, normalized weights w_x=u_x/S, and
ν_jx=E[C_jx|E_x], satisfying
    ∏ (K+ν_jx)^β_j > W/(2G).
The intermediate upward x-tilts have mass max(p_j(x),ν_jx/a_j)
at x and preserve the non-x conditional distribution. Their summed
conditional KL obeys Σ a_j D(P_j^x||p_j)≤log(1/u_x) by the joint
mgf exactly as in the unweighted proof.

**Small normalizer and common candidates.** Write λ_j=b/a_j.
If W≤G take b≥(JG)^(1/d) and any label x. If some w_x>exp(−L)
for the diffuse threshold L below, set u_0=(3/16)exp(−L) and choose
b≥max(K,1,2GJ u_0^(-(d−1))). Use a_j p_j(x)≥u_0ν_jx to obtain
    ∏ (p_j(x)+λ_j)^α_j ≥ Z b^(d−r) u_0^r/(2G) ≥ J Z.
The same plant inequality holds in the small case directly. It forces
some p_j(x)<dλ_j; otherwise the left is ≤eZ. As in the unweighted
paired argument, one perturbation raises the target of x above 1−δ
and the other kills x in that low-mass source while introducing a
different common label. Per-source TV from baseline is ≤dλ_j in
both directions. One alternative changes actual x-output mass by
at least (γ−δ)/2.

For a weighted-budget cutoff v pre-generate t_j=floor(v/c_j) samples
in each source. The stopped-by-v event and its output depend only on
these prefixes and the shared seed. Coupling discrepancy is at most
Σ t_j dλ_j≤2mdb v/R. Thus at v=δR/(2mdb) the baseline late probability
is ≥(γ−δ)/2−δ>γ/4, and >1/4 when ε=1/16.

**Diffuse candidates.** Now all w_x≤exp(−L). Take B large depending
on d,ε and v=R/(2B). If R≥2B max_j c_j then every a_j≥B and t_j≤a_j/B.
Add weak contamination η_j=δB/(m a_j) to each intermediate source
for the same x. The weighted cutoff matters only through the prefix
bound: total prefix TV perturbation ≤Σ t_j η_j≤δ. Final x mass is ≥η_j,
and ≥ν_jx/(2a_j) since η_j≤δ<1/2. With δB≥mK, it is consequently
also ≥(K+ν_jx)/(4a_j). Use that latter bound for β powers and the
η_j bound for the missing powers. The full planted monomial mass
is ≥Z (δB/m)^(d−r)/(2G 4^r)≥JZ for sufficiently large B. Therefore
its algorithm outputs its designated x with probability ≥1−δ−ε.
Intermediate prefix log-likelihood mean is at most log(1/u_x)/B
and cross moment for x≠y is ∏(1−λ'_{jx}λ'_{jy})^{t_j}≤1, where
λ'_{jx} is its intermediate upward contamination rate. Hence the
same truncation at w_x^(-1/2), by first choosing L and then B large,
gives TV ≤δ between intermediate mixture and base, and early
designated-output probability ≤δ on the intermediate mixture.
The final mixture has early designated-output probability ≤2δ
and TV ≤2δ from base. Baseline late-stop probability is at least
1−ε−5δ, stronger than the desired bound.

**Cutoffs below the largest price.** For any source j, replace it by
a point mass at x in an alternative input, and inject an arbitrarily
small positive mass at x into every other source. The target becomes
δ_x. For fixed v, the event that the original algorithm stops by v
without having queried j, and its output, can be coupled to all these
alternatives with discrepancy o(1) as the contamination vanishes:
only the untouched prefixes of other sources are used. Its baseline
subprobability must have mass ≤ε outside any x. Taking two distinct
labels gives total mass ≤2ε; on an infinite ambient set, take arbitrarily
many distinct labels to get ≤ε. In particular for v<c_j,
P_base(V>v)≥γ on a two-or-more-label universe. Letting v→∞ on the
no-j event also shows every j is used with probability at least γ
(or 1−ε for infinite ambient universe), hence E V≥γΣ c_j.
This handles diffuse R<2B max c_j at v=R/(4B), and R_*=H at v=H/(2d).
Otherwise choose the failed scale R=R_*/2. Combining constants proves
the theorem. The optimal-order quantile and mean follow from the
strict tail; the exact high quantile follows from repeated bounded
failure after threshold passage. No assumption about nonadaptive
competitors is used.

## Sharp illustrative separation at degree two

Let α=(1,1), the cheap source uniform on N labels (price 1), and the
expensive source a point mass at a shared label (price C=N²). The latter
label is unknown, and the algorithm remains exact on the entire domain.
Inverse-price batching has scale O(N²): at its initial scale the
cheap occupancy mean is N and its expected maximum is O(N), whereas
A_l Z is of order 2^(2l)N and B_l=O(2^l N). A fixed number of doublings
suffices. Any universally exact algorithm must query the expensive
source at least once (previous lemma at ε=0), so weighted optimum
is Θ(N²). Equal-count batching waits until a cheap copy of this label
occurs. With constant probability no such copy occurs in the first
floor(N/2) cheap draws. Then before success its equal-count stage must
have incurred Ω(N) expensive calls. Expected cost is Ω(N³).

In fact exact OPT here is (1+o(1))N². Before the usual weighted algorithm,
try a deterministic batch of one expensive draw and ceil(C^(3/4))
cheap draws, determined only by quoted price. It is an exact attempt
even on other distributions. On this input its acceptance probability
is E[C_x/(1+max_y(C_y−1[y=x]))] (interpret zero candidate count as zero
acceptance). Both C_x and the maximum are (1+o(1))sqrt(N) with probability
1−o(1) by binomial concentration and a union bound. Hence the first
attempt costs N²+O(N^(3/2)) and succeeds with probability 1−o(1).
Fresh fallback contributes o(N²). This distinguishes a sharp
price-dominated example from the general absolute-factor bounds.

Known static call prices only. No claim about random service times,
batching latency discounts, growing-degree price-ratio-uniform theorem,
or experiments. The exact rejection mechanism is existing; the new
piece is the price-aware occupancy lower bound and separation.
