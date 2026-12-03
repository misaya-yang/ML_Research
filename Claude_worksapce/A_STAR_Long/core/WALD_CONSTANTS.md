# Finite constants for the fixed order r=k

This tightens the certificate comparing the Wald sampler to the optimum
over all universal exact IID-label samplers. It does not assert a sharp
competitive ratio or change the sampler.

Write alpha=k+beta (0<beta<1), s=alpha−1, Z_t=sum p_x^t,
R=Z_s/Z_alpha, lambda=Z_k^(1/k), and mu_k=E[first k-collision].
Let C_k(p) be the mean raw query cost of the specific integer proposal,
B_k(p)=C_k(p)/mu_k, and D=Z_(2alpha−1)/(Z_alpha Z_s). Assume R finite.

## Where the loose factor comes from

The exact cost identity in [Wald-stopped powering](WALD_STOPPED.md) gives

    U/R = k + B_k(p) k^beta mu_k^(1-beta) Z_k/Z_s.

The first term is exactly k, not a loose inequality. Moreover, the
Bernoulli-only wrapper used here cannot reduce its expected number of
Wald-coin calls: a factory for u^beta must see at least one success on
an accepting path (otherwise its acceptance fails to vanish as u→0).
Wald's identity then gives E[#calls] >= u^(beta−1), which Mendo attains.
This architectural fact is not a lower bound for full-label redesigns.

The existing conditional change-of-measure argument in
[the fractional theorem](../../../experiments/a1_fractional/THEOREM.md)
actually gives the following universal lower bound after averaging;
do not drop its second term:

    OPT/R >= 1-beta + alpha D.

Separately OPT >= mu_(k+1) because at termination the output label must
have appeared at least k+1 times. One may also optimize the original
finite change of measure before taking its derivative: for t>1, each
conditional mean is at least
[(k+1-alpha)log t + log(1+(t^alpha−1)q_alpha(x))] /
log(1+(t−1)p_x). Summing separately optimized bounds is valid.

## Paired upper and lower bounds as a function of input shape

For k>=2, let w_x=p_x^s/Z_s, a=k/s in (1,2], b=alpha/s>1.
Then D=sum w^(b+1)/sum w^b. Under X~w, monotone covariance of
w_X and w_X^(b−1) shows D>=sum w^2. By Jensen applied to w_X^(a−1),

    lambda^s/Z_s = (sum w^a)^(1/a)
                 <= (sum w^2)^((a−1)/a) <= D^((1-beta)/k).

The sharp collision-time bound mu_k <= k/lambda follows by Poissonizing:
the first k-arrival times of the label processes are independent
Gamma(shape k, rate p_x). Write F(z)=exp(-z) sum_(j=0)^(k−1) z^j/j!
and H(z)=−log F(z). The ratio H'(z)/z^(k−1)=
1/[(k−1)! sum_(j=0)^(k−1) z^j/j!] is nonincreasing; integrating after
rescaling gives H(z)/z^k nonincreasing. Since each p_x<=lambda,
sum H(p_x t) >= H(lambda t) sum (p_x/lambda)^k = H(lambda t).
Hence the minimum Gamma time is stochastically no larger than
Gamma(k,lambda). Independent unit-rate interarrival times give
the same expectation as the original discrete query count.

Combining the two bounds for the *same* p gives

    U/OPT <= k [1 + B_k(p) D^((1-beta)/k)] / [1-beta + alpha D].

If a uniform integer-candidate bound B_k(p)<=B is independently
established, maximizing this scalar expression over 0<=D<=1 gives
an explicit uniform guarantee. Bounding numerator and denominator
independently instead yields the looser k(1+B)/(1-beta).

At alpha=2.75, if B=5 is the integer-sampler constant used to get a
48x bound, then the amended bound is strictly below 27.5x. It is
not a claim that this checkout's CFTP has B=5. For a check without a
numerical optimizer put z=D^(1/8), z0=557/1000.
The concavity of d^(1/8) gives
2+10z <= 2+(35/4)z0+[10/(8 z0^7)]D.
Here the intercept is 6.87375 < 27.5/4 and the slope is
<75.15<27.5*2.75. The scalar maximum is approximately 27.47950.
At B=2 and B=4 the corresponding scalar maxima are about 15.424
and 23.442, compared with 24 and 40 from separate extremes.

For p uniform on m labels, D=1/m, R=m and the exact cost identity
gives U=k m+o(m) for a collision-scale integer proposal. At alpha=2.75,
the bound against OPT on this family is therefore at most 8+o(1),
not 48. This is an upper bound relative to the known lower bound,
not proof that the optimal algorithm uses m/4 draws.

## What remains

Locate the integer-candidate coefficient in the specific derivation
behind the reported ~50x. Without it, state the bound in B rather than
certify a new universal numerical factor. To improve on this
certificate further, sharpen B for the actual integer sampler or
improve the universal lower bound on the small-D family. No GPU is
required. Stage-2 finite-time delivery figures do not certify these
uncapped query ratios.
