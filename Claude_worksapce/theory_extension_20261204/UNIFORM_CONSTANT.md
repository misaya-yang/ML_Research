# At exponent 11/4, the uniform optimum costs at most 0.2985N + o(N)

The sample-only model and stopping requirements are unchanged. For U_N, d=1/4 and a=h−d=11/4, the existing lower bound is OPT≥N/4. The following pointwise upper bound uses universally exact algorithms (the numerical choice of clock scale may depend on the evaluation instance N; each fixed choice is exact everywhere). It gives

    0.25N ≤ OPT_(11/4)(U_N) ≤ 0.2985N + O(N^(2/3)).

Thus the canonical order-two Wald sampler, using an integer CFTP proposal of collision scale, is between 6.70−o(1) and 8+o(1) times OPT on large uniform inputs. This is not an all-law tenfold certificate.

## A faster pair of clocks

Take any h≥2, 0<d<1, k=h−1 and choose a positive cut L. With u>0, let

    f(u)=min(u^(d−1),L^(d−1)),    g(u)=u^(d−1)−f(u),   G=∫g.

The g part is nonnegative and integrable, supported on [0,L]. The f part is monotone and is a positive multiple of a survival curve. Create a leave-h-out batch of b≥h samples with the following ticket weights:
- type I h-matches: weight G/Γ(d) per ordered h-tuple;
- type II k-matches with one unrestricted last position: weight f(0)/Γ(d) per ordered h-tuple.

In either case remove the same h positions from the batch and pass the ticket with the common residual envelope as in UNIFORM_DEADLINE_THEOREM.md. For type I, draw a clock with density g/G and pass if it finishes before any fresh mark of the candidate; stop at the first candidate hit if it arrives first. For type II, draw an independent horizon with survival f(u)/f(0), query until the first candidate hit or horizon, and pass iff there was a hit. The clocks and known-probability subroutines can be sampled with independent auxiliary randomness; all IID marks used are charged.

For candidate probability x, successful masses per designated position tuple before the common factor are

    x^h (∫ g(u)e^(−xu)du)/Γ(d),
    x^k x(∫ f(u)e^(−xu)du)/Γ(d).

Their sum is x^h · x^(−d)=x^a. On every positive law independent repetitions yield exact output. No label masses are supplied.

The raw mark cost of observing to first hit or expiry u is (1−e^(−xu))/x, including the terminating hit; this follows by independent Poisson subprocesses, or stopped counting since expected hits equals probability of a hit. Thus type I costs its ticket coefficient times this expectation, and type II costs its success mass divided by x. On U_N choose L=zN. Conditional on one passed batch step, the two clock stop statistics depend only on the mass 1/N. Dividing total expected clock costs by total attempt success yields exactly N times

    g_d(z) = Γ(d)^(-1) [
      ∫_0^z (u^(d−1)−z^(d−1))(1−e^(−u))du
      + ∫_0^∞ e^(−u) min(u^(d−1),z^(d−1))du ].

To charge the batches, take b of order N^(1−1/h). On the uniform law, the expected residual h-match ticket count is O_h(1), as is the k-match count after multiplying by the type-II/type-I weight ratio and the number b−k of last positions. The latter coefficient scales as b/N. The maximum insertion contribution is O_h(1) in expectation after the same normalization, since max V_i^h≤C_h(1+Σ(V_i)_h). Therefore the normalization envelope has expectation O_(h,d,z)(N^d). Since the accepted mass after the clocks is of order (b)_h Z_a/N^d=Θ(1), the expected batch draws per return are O_(h,d,z)(N^(1−1/h)), including restarts. This verifies the displayed upper bound when the coefficient is certified below 0.2985.

## This cap is optimal within the monotone two-clock split

Allow any nonincreasing f bounded above by u^(d−1) with g=u^(d−1)−f nonnegative and integrable. The coefficient of f in the cost functional is 2e^(−u)−1, positive before u=log 2 and negative afterwards. For fixed value c=f(log 2), replace f on the left by c and on the right by min(c,u^(d−1)): this can only improve the objective and preserves admissibility. The resulting function is exactly the threshold cap across both intervals. The derivative of the unnormalized cost for a cap at z is

    (d−1)z^(d−2) [2(1−e^(−z))−z].

On z≥log 2 its minimum is at the unique positive root of z=2(1−e^(−z)), approximately 1.593624. This optimality refers to this two-clock decomposition, not to all exact samplers.

## Reproducible strict numerical certificate

Use the rational choice z=8/5. The gate coefficient equals

    1 + z^d[1/d−2 Σ_(j≥0) (−z)^j/(j!(d+j))
                  +(2(1−exp(−z))−z)/z]/Γ(d).

The numerator in brackets is negative. At d=1/4, bounds on the incomplete gamma integral through t=16 use rational Taylor bounds for e^(−t), with Γ tail ≤e^(−16)/8. The rational root bracket for z^(1/4) and the degree-23 lower Taylor bounds then certify g_d(8/5)<0.2985. Run `python3 check_uniform_constant.py` for the exact rational check.
