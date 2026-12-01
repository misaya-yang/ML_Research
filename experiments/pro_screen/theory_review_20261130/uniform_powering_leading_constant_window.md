# Leading-constant window for diffuse uniform powering

Internal follow-on, single source. For N→∞ and k/log N→∞, in the
universal exact unknown-support model, the lower bound is (2−o(1))
N k²/log N. The predecessor-gate construction attains
(3/2+√2+o(1)) N k²/log N, with all pilots and fallback calls included.
Thus the order question is closed, but the sharp constant is not.
For finite/smaller k use the preceding absolute-order theorem.
No experiment, priority or proof of impossibility for this particular
gate at any smaller constant is asserted here.

## 1. Batch analysis at the smaller constant

Let L=log N, n=(c+o(1))Nk²/L, λ=n/N, B=(n)_k N^(1−k),
and A the (n−k)-draw residual counts. S(A)=Σ_i(A_i)_k as before,
so E S(A)≤B and E S(A)/B→1 since k²/n=O(L/N).
For distinct labels i,j, E[(A_i)_k(A_j)_k]=(n−k)_(2k)N^(−2k)
≤ E[(A_i)_k] E[(A_j)_k]. For the diagonal use
  (z)_k²=Σ_{r=0}^k binom(k,r)²r! (z)_(2k−r),
by the intersection size r of two ordered k-tuples.
For m≥2k, (m)_(2k−r)/(m)_k² ≤ (m−k+1)^(-r):
split the numerator as (m)_k(m−k)_(k−r), compare the second
factor to (m)_(k−r), and bound the remaining r denominator factors.
Then
  Var(S(A))/B² ≤ N⁻¹ exp(N k²/(n−2k+1)).
In particular the total factorial mass concentrates by a polynomial
margin whenever limiting c>1. This fails if one upper-bounds the
whole mass by N times the maximum count.

For a single insertion, the exact falling factorial matters:
  log((A_i+k)_k/λ^k)
    ≤ (k/λ)(A_i−λ) + k(k+1)/(2λ).
This is log(1+x)≤x on each factor A_i+r, r=1,...,k.
For x=L+a, binomial Bernstein and a union bound bound A_i−λ
simultaneously by sqrt(2λx)+(2/3)x with failure e^(−a).
Also log[B/(Nλ^k)]≥−O(k²/n). Thus
  log(max_i (A_i+k)_k/B)
   ≤ −L + sqrt(2λx) k/λ +(2/3)x k/λ
        + k(k+1)/(2λ)+O(k²/n).
The limiting coefficient of L is −1+sqrt(2/c)+1/(2c);
its zero is c*=1/(2−√2)²=3/2+√2. Keeping the k(k+1)/(2λ) term
is necessary: it is Θ(L), not a lower-order rounding correction.

Choose γ=(L/k+L^(−1/4))^(1/2) and a=Lγ². For n with
c≥c*+(1−o(1))γ and c≤c*+2γ, all omitted normalized terms from
x/L−1, k/λ and 1/k are o(γ), while the main coefficient is
≤−Ω(γ). Therefore the largest inserted weight is o(δB) w.h.p.
for δ=L^(−1/4), since γ L grows faster than log L.
The sum S(A)≤(1+δ/4)B w.h.p. by its variance bound. A
certified predecessor gate with M/B between 1+δ/2 and 1+2δ
succeeds with probability 1−o(1), since P(G)→1 and B/M→1.
All statements are uniform over the nearby n and M bounds.

## 2. A single support-blind schedule attaining that leading upper

For stage j=1,2,... set J=2^j. Independently:
1. Run floor(sqrt(J)) ordinary exact unanimous k-draw attempts,
   returning on success.
2. Take v_j=ceil(k sqrt(J)(j+1)^2) fresh pilot samples; let qhat be
   the matching unordered pair fraction. Try no main batch if it
   is zero or Nhat=1/qhat is outside [2,J].
3. Otherwise set Lhat=log Nhat, γhat=min(1,sqrt(Lhat/k+Lhat^(−1/4))).
   Let n=max(k,ceil[(c*+γhat) Nhat k²/Lhat]). Take a fresh main
   batch of n draws with predecessor gate and
   M=(1+δhat)(n)_k qhat^(k−1), where δhat is rational within
   o(Lhat^(−1/4)) of Lhat^(−1/4), e.g. round to a dyadic
   grid of spacing Θ(min(1,Lhat^(−1/2))).
   Use a rational approximation for the requested n's real
   pre-ceiling quantity with additive error ≤1.
Start with one unanimous trial, to handle N=1 immediately.
Every step is a valid exact conditional attempt, and the unanimous
trials force finite expected cost on every admissible p: their
survival after j has exp(−Ω_p(sqrt(J))) decay while per-stage
maximum cost is at most polynomial in J (with fixed k).
All costs here are oracle calls and include unused pilot draws.

At U_N a good pilot is |N qhat−1|≤1/(kL). A good admitted main
batch uses n=(c*+o(1))Nk²/L and meets the margin hypotheses in §1;
M/B is in the stated window by k times the relative pilot error.
Hence each good admitted batch, conditional on all prior outcomes
and on its pilot, succeeds with probability at least 1−q_N
where q_N=o(1) uniformly, so the expected number of such batches
is at most 1/(1−q_N) even when the stage of admission is random.
Formally, reaching the next good admitted batch requires failure
of the previous, and all other actions can only terminate earlier.

The remaining query costs are o(Nk²/L). In detail:
- Variance of qhat is ≤1/[N binom(v_j,2)]. For J<N/2 the chance
  of admission is O(J/[N k²(j+1)^4]), from
  qhat−1/N≥1/J−1/N≥1/(2J). Any admitted main costs O(Jk²/j):
  x/log x is bounded by a constant multiple of J/log J over
  2≤x≤J. Summing early main costs gives O(N/L^5)=o(Nk²/L),
  by the geometric factor J² and the power of j.
- For all J≥N/2, chance of a bad pilot is
  O(N L²/[J(j+1)^4]). The unconditional cost of bad main
  batches is at most the sum of this times O(Jk²/j), i.e.,
  O(Nk²/L²). This bound does not assume a bad pilot is cheap
  conditional on admission or condition on seeing an early stop.
- For J≥2N a good pilot is automatically admitted eventually.
  Uniformly in those stages probability of failing the whole
  stage conditional on survival is o(1), since bad-pilot
  probability is O(L^(-2)) and a good batch succeeds as above.
  This controls survival when summing later pilots and unanimous
  trials of cost O(k sqrt(J)(j+1)^2) per stage. Earlier stages'
  total such cost is O(k sqrt(N) L²), and the later geometric
  tail is of the same order, which is o(Nk²/L).

This proves the claimed support-blind leading upper. The finite
matching-order theorem in uniform_exact_powering_matched_upper.md
has simpler scheduling and extends to weighted multisource. A
new mechanism beyond the worst single insertion (or stronger
lower beyond the present one-spike cost) would be needed to close
the constant window; do not infer 2 from the order estimate.
