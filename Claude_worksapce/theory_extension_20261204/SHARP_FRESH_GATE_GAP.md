# Sharp cost of fresh full-label verification, even far from integers

Fix a computable β∈(0,1), put a=k+β, N=k^k, and let k→∞. The input is U_N. Our comparison uses algorithms universally exact on arbitrary unknown countable laws, not algorithms told that the input is uniform.

Let Split denote the stationary regenerative architecture: obtain an exact q_k candidate, discard every part of the proposal transcript other than its label, and either accept it using an arbitrary independent fresh full-label gate or restart the same attempt. No restriction on the gate's computation, calibration policy, or number of fresh draws. All query costs are charged.

**Theorem.** With θ=β/(1+β),

    OPT_a(U_N) = Θ_β(N),          OPT_a^Split(U_N) = Θ_β(N k^θ).

In particular, for β=1/2 the architectural penalty is Θ(k^(1/3)), equivalent to Θ((log N/log log N)^(1/3)). This is separate from the near-integer barrier in FRESH_SPLIT_BARRIER.md. The new gate below is upper-optimal within the declared class on this family, not a solution for unrestricted arbitrary spectra.

## Lower bound: a gate cannot cheaply rule out unknown heavy atoms

Let p=U_N, s be a round's acceptance probability, and C=NL be the whole sampler's expected raw cost. Assume C is finite. As exact output is the distribution of a successful independent attempt, all candidates have the same conditional acceptance probability s on U_N. The expected cost of obtaining a q_k proposal on U_N is at least F_k/12, by the prior all-order integer result. Since F_k=kN/(k−1)≥N, renewal accounting gives s≥1/(12L), and L≥1/12. Choose a proposed label x of minimum conditional expected gate cost (uniform average exists on this finite input). Its mean is ≤sC. On the event E of accepting x within n=ceil(4NL) fresh calls, therefore,

    P_p(E) ≥ s − E_p[T_gate | candidate x]/n ≥ 3s/4.

For each competitor label j≠x, form the alternative ν_j by multiplying only the unnormalized mass of j by t=(4/s)^(1/β)>1. The fresh gate takes x as its only input from the proposal; the same rule must work on ν_j. On that law, conditional acceptance for any y equals c(ν_j) ν_j(y)^β, by exactness of restarting from q_k and normalization of q_a. Since the gate accepts j with probability ≤1, it accepts x with probability ≤t^(−β)=s/4. Hence the mixture of these alternatives gives E probability at most s/4, which implies separation ≥s/2 in total variation for the fixed n draws (tosses are common independent randomness and may be integrated out, padding after early stops).

Here is a sharpened mixture bound rather than the untruncated second-moment bound. Under p, the likelihood ratio for alternative j on the n observations is

    L_j = t^(C_j)/(1+(t−1)/N)^n,

where C_j counts label j. For j≠l,

    E_p L_j L_l = [(1+2(t−1)/N)/(1+(t−1)/N)^2]^n ≤1.

Set B=floor(log N/(2 log t)). Truncate L_j to C_j≤B and denote the mean truncated ratio across j≠x by Z. The removed mass is ε=P_{ν_j}(C_j>B), common to all j. On the truncated event, L_j≤t^B≤sqrt(N), so E_p[(L_j 1_{C_j≤B})²]≤sqrt(N). Consequently

    E_p[(Z−1)²] ≤ sqrt(N)/(N−1)+2ε.

The mixture TV is at most [ε+sqrt(sqrt(N)/(N−1)+2ε)]/2. Suppose L≤c_β k^θ for a sufficiently small constant and k sufficiently large. Then t≤(48L)^(1/β), so B≥c'β k (using log N=k log k). Under ν_j, C_j is binomial with mean ≤nt/N≤(4L+1)t=O_β(L^(1+1/β)). Choosing c_β small ensures this mean is at most B/e². The factorial Chernoff bound then gives ε≤exp(−B). Both ε and N^(−1/2) are o(s²), because s≥1/(12L) and L=O_β(k^θ). This contradicts the s/2 TV separation. Thus C=Ω_β(N k^θ). Unlike an argument for a match-only coin, this permits the gate to inspect competitor counts and use arbitrary calibration and adaptation.

## Upper bound: a prefiltered, amplified candidate coin

Take design N=k^k, L=k^θ. Choose n comparable to NL and b comparable to n/k, with integer b∈[1,n] (constant-factor safe rounding is enough). The pair (n,b) is determined by k,β, not by examination of the unknown input. Given candidate x:
1. Draw the first b IID labels. If none equals x, return coin tails immediately and do not draw the remaining n−b.
2. Otherwise finish the batch of n samples; let C be its histogram, r=C_x. Put V=C−e_x, D(V)=1+(b/n)(1+max_i V_i), and
   H_C=1−binom(n−r,b)/binom(n,b).
   Return heads with probability [(b/n)r/D(V)]/H_C.

This is a valid coin: when r>0, H_C≥1−exp(−br/n)≥(br/n)/(1+br/n), and D(V)≥1+br/n. (An empty binomial coefficient is interpreted as zero in the hypergeometric probability.) In a conceptual full batch the first b positions, given the histogram, are exchangeable, so the first step passes with probability H_C. Thus the conditional heads probability given C is (b/n)r/D(C−e_x), interpreted as zero when r=0. Removing a designated position makes its label independent of the remaining histogram. Summing over the n positions gives the exact unconditional heads probability

    u_x = b p_x κ,  κ=E[1/D(V)],   V is an independent histogram of n−1 draws.

This common multiplier holds on *every* input; no estimate of p_x is plugged into the Bernoulli factory. The expected coin draw count given x is ≤b+n b p_x by the initial union bound. Apply Mendo's β-power factory to independent such coins, then accept x if the factory returns heads and otherwise restart from the same exact q_k proposal. Since u_x^β is proportional to p_x^β, this is a universal exact split sampler.

On U_N, E max_i V_i=O_β(k). For completeness the union bound for threshold j is N(e(n−1)/(Nj))^j; above a sufficiently large constant times k, its log is ≤log N−j(1−θ)log k/2, which gives a summable geometric bound. As b/n=O(1/k), Jensen gives κ bounded below. Hence u≥c b/N. Mendo's expected coin count is u^(β−1), so the total gate draw count per delivery is at most (b+nb/N)/u=O(N+n). The proposal cost per delivery is ≤265 F_k/u^β=O_β(N(k/L)^β)=O_β(NL), since β(1−θ)=θ. This proves the matching upper.

For the unrestricted comparator, the *prior* uniform phase formula is Θ(H_h(N)+dN) with h=k+1, d=1−β and H_h(N)=hN/(N^(1/h)−1). At N=k^k, N^(1/h)≈k, so this scale is Θ_β(N). The architecture incurs the displayed growing factor even though β is fixed a constant distance from the neighboring integers.

## Scope

The lower bound does not apply to samplers that retain candidate-proposal evidence, use a joint ticket, share a persistent pilot across rejected attempts, or allow other inter-attempt state. The upper does use a fresh histogram with a prefilter, and charges discarded proposals and all Bernoulli-factory queries. At fixed k (e.g. 2.75) this theorem does not imply a growing gap; use the separate fixed-exponent results for that claim.
