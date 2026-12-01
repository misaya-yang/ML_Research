# When the weighted fair-binary moment lower bound is attained

Set φ_j=arccos(exp(−λc_j)), S=Σ_j α_j φ_j<π/2, B=sec(S)^r,
and let C be total charged cost at the fair instance. The r outputs
are jointly IID exact for independently varying local biases. The
previous complex-lens proof gives E exp(λC)≥B. Let W=2s−r be the signed
output imbalance when s outputs equal one. D_j is the signed total of
input flips of source j, and N_j is its count.

## Strict gap, not only failure to attain

At the complex evaluation point, taking the projection on each
word's target phase and summing gives the exact identity, whenever
the fair moment is finite,
  E exp(λC) − B =
    E[exp(λC) (1−cos(Σ_j φ_j(D_j−α_j W)))].
Consequently equality puts D−αW in the integer relation lattice
L={v∈Z^m: Σ_j φ_j v_j∈2πZ}. If 2π,φ_1,…,φ_m are rationally
independent, L={0}; hence D_j=α_j W. Input imbalance martingales
have zero cross-variation because precisely one coordinate is
queried at each step. By square-integrable stopped martingale
convergence, E D_iD_j=0 for i≠j and E D_j²=E N_j. On the alleged
equality paths E D_iD_j=rα_iα_j>0, contradiction.

There is a positive, explicit (not necessarily useful numerically)
gap even for a sequence of factories. If its moment is >B+1,
take gap 1. Otherwise use a common cap M=B+1 on the moment.
Choose any distinct i,j and n sufficiently large that
  M sup_{t>n}(α_iα_j r²+t²) exp(−λ c_min t) ≤ rα_iα_j/2.
For Δ=α_iα_j W²−D_iD_j, EΔ=rα_iα_j, and
|Δ|≤α_iα_j r²+T², with T the total call count. The tail contribution
from T>n is bounded by the preceding estimate, since C≥c_min T.
For T≤n, Δ=0 whenever D=αW. Thus
  P(T≤n, D≠αW) ≥ rα_iα_j/[2(α_iα_j r²+n²)].
Under independence, the minimum γ_n of 1−cos(φ·v) over nonzero
integer v with |v_l|≤n+α_l r is positive. Hence every factory's
moment exceeds B by at least
  min{1, γ_n rα_iα_j/[2(α_iα_j r²+n²)]}.
This replaces a nonconstructive compactness step in the generic case.
At a given λ the excluded angle hyperplanes, and their inverse
smooth transforms in price coordinates, are of measure zero.

A broader necessary condition for attaining equality: the real span of
L must have codimension at most one. For P the orthogonal projector
onto its complement, P D=Pα W on equality paths, so
  P diag(E N_j) P = r(Pα)(Pα)^T.
Every active source has E N_j>0: if it had zero probability of being
queried at fair, the same finite transcript decisions would never
query it at any interior bias where stopping is almost sure, making
the output independent of that source, contrary to local exactness.
The left side has rank rank(P), while the right side has rank at most
one. In particular merely adding some rational relations need not
make equality possible. This criterion does not classify codimension 1.

## Constructive attainment at certain genuinely unequal prices

Pick positive integer divisors b_j|α_j. When b_j φ_j is a common
ψ, implement each requested powered source flip with an independent
±b_j walk. Feed these outputs to the periodic multi-source walk with
outer exponents α_j/b_j and total degree d_out. Its odds are exactly
the desired monomial at every legal vector of original source biases.
At fair input the inner duration and sign are independent by reflection,
so, conditional on the whole outer path, its cost moment multiplies
sec(ψ) once per step. The outer walk gives sec(d_out ψ) per output
and hence B for r independent repetitions. Example α=(1,2), b=(1,2),
φ_1=2φ_2, 4φ_2<π/2; c_j=log sec(φ_j)/λ. This matches at that λ,
not necessarily other moments at those fixed prices.

For the expected-cost criterion, if b_j√c_j is common instead, each
inner call costs c_j b_j² on average at fair and the outer mean count
is d_out². The independent repetitions attain the local-information
lower r(Σ_j α_j√c_j)². Example α=(1,2), b=(1,2), c=(4,1).
The angle condition and the square-root condition are different.
No classification of mean-optimal price vectors or novelty claim.

Related: [weighted moment lower bound](binary_powering_sharp_moments.md)
and [local product lower](uniform_powering_iid_reuse_lower.md).
