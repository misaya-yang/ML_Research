# A pointwise occupancy lower bound even for globally approximate sampling

**Theorem.** Keep the mixed-occupancy threshold τ from the exact fixed-degree
theorem. Fix degree d and output error 0≤ε<1/2 in total variation. Any
almost surely terminating adaptive sample-only algorithm with this error
guarantee on **every** positive-normalizer input satisfies, on each
particular input,
    P(T > floor(c_(d,ε) τ)) > (1−2ε)/4
with c_(d,ε)>0. Consequently its mean and quantile at
q=1−(1−2ε)/4 are Ω_(d,ε)(τ). For ε=1/16 the same proof actually gives
 P(T > floor(c_d τ)) > 1/4, so the stronger comparison at the 75th percentile
holds. The universally exact deletion-envelope algorithm already has
E T = O_d(τ), 75th percentile ≤4dτ, and q-quantile O_(d,ε)(τ). Thus allowing
constant approximation does not improve the fixed-degree pointwise order.
This strengthens the main [exact proof](exact_monomial_instance_optimality_full.md).
No promise of fixed flat supports may be given to the algorithm.

## Proof of the change in lower bound

Set γ=1−2ε>0, δ=γ/32, H=1/δ, K=d², and G=16·2^d. For a
failing full-batch scale n, let W=n^d Z. At large W the original
delete-one proof yields countable disjoint selected-label events E_x,
u_x=P(E_x), S=Σu_x≥3/16, w_x=u_x/S, and a common proper exponent
β≤α with 1≤r=|β|<d such that
    ∏_j(K+ν_jx)^{β_j} > W/(2G),    ν_jx=E[C_jx|E_x],
and an intermediate positive-only x-tilt P_j^x with
    Σ_j α_j n KL(P_j^x || p_j) ≤ log(1/u_x).
These follow from the offset concentration lemma and joint conditional
mgf in the exact proof, independently of any downstream algorithm.
We replace the steps that used exact multiplicity witnesses, and keep
track of approximate output error in the diffuse reweighting.

### Paired perturbation lemma

Whenever ∏_j(p_j(x)+λ)^{α_j}≥H Z, some source j has p_j(x)<dλ:
otherwise the product is at most (1+1/d)^d z_x≤e Z<H Z.
Positive perturbation P^+ adds mass λ to x and renormalizes all sources;
x's target mass is ≥H/(H+1)>1−δ. Form P^− by removing x entirely
from that low-mass source, moving its mass to some y≠x, and ensuring
y has a tiny positive mass in every other source. If removed mass is
zero, choose y already positive in the low-mass source, as one must
exist. Hence P^− has positive normalizer and x's target mass is zero.
Both perturbations have per-source TV ≤dλ (strict positivity in other
sources can be ensured with any arbitrarily small contamination).

The algorithm's actual output probabilities for x on P^+,P^− differ
by at least γ−δ. One differs from the baseline output probability by
at least (γ−δ)/2. Couple with that input, sharing the algorithm's
randomness and using maximal coupling of each fresh selected draw
while the two histories match. If the base stops within t and all
these draws agree, both outputs are identical. Thus
    P_base(T>t) ≥ (γ−δ)/2−tdλ.
At t=floor(δ/(dλ)) the right side exceeds γ/4; for ε=1/16 it also
exceeds 1/4. This does not rely on baseline correctness at x.

### Small normalizer and common candidates

If W≤G, λ=(HZ)^{1/d} gives the lemma at any x; its time scale is at
least floor(δ n/[d(HG)^{1/d}]).

For W>G pick S,β,w,ν as above. Fix R large depending only on δ,
for the diffuse truncation below. If some w_x>e^(−R), then
u_x≥u_0=(3/16)e^(−R) and ν_jx≤ α_j n p_j(x)/u_x. Choose
    b≥max(K, 2G H(d/u_0)^(d−1), 1),    λ=b/n.
Then p_j(x)+λ≥(u_0/d)(K+ν_jx)/n and ≥b/n.
Use the first for β_j powers and the second for α_j−β_j:
product ≥ Z b^(d−r)(u_0/d)^r/(2G)≥HZ. The lemma gives
time scale floor(δ n/(db)).

### Diffuse candidates: no witness is needed

Otherwise all w_x≤e^(−R). Let B be a sufficiently large constant
depending only on (d,ε), t=floor(n/B) when n≥2B. Define the final
alternative by injecting x into every intermediate P_j^x at rate
η=δ/(m t); this costs ≤δ TV on the collection of all m tapes of
length t. The new mass ρ_jx is at least η≥δB/(dn) and at least
ν_jx/(2 α_j n). If δB≥dK they imply ρ_jx≥(K+ν_jx)/(4 α_j n).
Consequently the full product at x is at least
    Z (δ B/d)^(d−r)/[2G(4d)^r],
so increasing B ensures it is ≥HZ. Other coordinates only decrease,
therefore the actual output probability of designated x is ≥1−δ−ε.

The intermediate length-t likelihoods L_x obey
    E_x log L_x ≤ [log(1/w_x)+log 8]/B,
    E_0 L_x L_y ≤ 1 for x≠y.
The former is the conditional KL bound scaled to length t (using
α_j≥1); the latter follows exactly from pure contaminations on
different labels, with structural zeros unchanged at the intermediate
step. Let H_x=L_x 1[L_x≤w_x^(−1/2)]. The lost mass is at most
    a = 2(1+log(8)/R)/B + 2/(eR),
since E_x(log L_x)_− ≤1/e. Choose R, then B, so a≤δ²/4 and
e^(−R/2)≤δ²/4. The mixture Hmix=Σ w_x H_x has expectation ≥1−a
and second moment ≤1+e^(−R/2), by the cross-moment and the diagonal
bound Σ w_x² E H_x²≤Σ w_x^(3/2). Thus intermediate mixture TV to
baseline is at most (a+sqrt(e^(−R/2)+2a))/2≤δ.

Let D_x be the disjoint baseline events of outputting x by time t.
This event and the common event T>t are determined by the tapes and
random seed, even for adaptive querying. Near-diagonal probability
of early correct output under the intermediate mixture is at most
    Σ_x w_x E_0[L_x 1_Dx] ≤ a+e^(−R/2) ≤δ.
Adding weak-contamination TV makes the early designated-output
probability ≤2δ. Therefore the final mixture has late-stop mass
≥1−ε−3δ; transferring to the baseline costs ≤2δ. The resulting
tail ≥1−ε−5δ exceeds γ/4, and exceeds 1/4 for ε=1/16.

### Very short tapes, rounding, and the upper quantile

Zero-query stopping has the same subprobability measure Q_0 on
every input. On two different point-mass targets x,y, at most ε
of Q_0 lies outside x and at most ε outside y. The sum bounds the
whole Q_0, so P(T>0)≥γ. This handles n<2B in the diffuse case
and τ=1. Evaluate a failing scale n=τ−1≥τ/2 for τ≥2. One may pick
    c_(d,ε) = 1/[2 max{d(HG)^(1/d)/δ, db/δ, 2B}].
The floor causes no expected-order loss since T is integer and
T>floor(cτ) implies T≥floor(cτ)+1>cτ. It also gives the quantile
bound at the stated q.

For the exact algorithm every dyadic batch at or past the first
qualifying one has failure probability ≤1/17; the total cost through
the r-th such batch is <4dτ·2^(r−1) and failure to stop is at most
17^(−r). Choose r=1 for the 75th percentile, or any r with
17^(−r)≤γ/4 for quantile q.

## Impact and limits

The grouped-overlap example in the adjacent audit now survives even
globally constant-TV-accurate competitors. It is not a lower bound
against an algorithm given a correct promise that all tested inputs
are uniform on known-size supports. The lower bound remains
fixed-degree: the proportional batch separation in Pro concerns its
own competitive ratio, not a lower bound over all adaptive algorithms.
Related [ensemble rejection](https://arxiv.org/abs/2001.09188) and
[finite dice factories](https://arxiv.org/abs/1912.09229) are existing
algorithmic antecedents, not a priority conclusion. This is a proof
extension, not an additional benchmark.

The [known unequal-price extension](weighted_monomial_instance_optimality.md)
proves the same pointwise conclusion for weighted oracle costs, with
no dependence on price ratios in the comparison constants.
