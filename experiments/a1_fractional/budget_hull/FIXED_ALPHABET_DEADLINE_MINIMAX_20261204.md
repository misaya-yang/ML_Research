# Finite alphabet: the optimal uniform TV error at a hard draw cap

For any fixed computable noninteger alpha > 1 (under the repository's
Wald moment theorem), the minimax marginal TV error over laws with at
most K positive atoms, using at most n IID draws, is

    Θ_alpha(min{1,(K/n)^alpha}), uniformly for K>=2 and n>=1.

The lower bound holds even if the sampler knows the full alphabet and may
return unseen labels. The sampler does not know p. The upper bound does not
need to know K. This is a worst-law statement, not an instancewise or latency
result, and no claim of literature priority is made.

## Upper bound

Truncate an eventually exact Wald run after n draws and use any valid
fallback. Couple the output to the uncapped output; their TV distance is at
most P(T>n). The repository's [Wald moment bound](../../../Claude_worksapce/theory_extension_20261204/MOMENTS_AND_EXPONENTIAL_TAIL.md)
at s=alpha gives E[T^alpha] <= C_alpha Z_0 / Z_alpha <= C_alpha K^alpha,
since the support has at most K atoms and Z_alpha >= K^(1-alpha). Apply
Markov. For integer alpha, this polynomial obstruction is absent: taking
independent alpha-tuples and accepting all-equal batches gives an
exponentially small cap error uniformly for fixed K (single-batch success
Z_alpha >= K^(1-alpha)).

## Lower bound even on two labels

Let f_n(p) be the probability of returning the first label for a binary
source (p,1-p). Pad any stopped computation to n draws and ignore unused
observations. Conditional on the count j, the strings are equiprobable and
independent of p, as are the algorithm coins. Thus f_n is a Bernstein
polynomial with coefficients b_j in [0,1]. Under p=z/(n+z), the function

    G_n(z) = n^alpha (1+z/n)^n f_n(z/(n+z))

is a polynomial in z with nonnegative monomial coefficients. All its
forward differences at zero with positive step are nonnegative: this is
immediate by repeated differences of monomials, or integration of the
corresponding nonnegative derivative. This includes the zero polynomial.
The transformed true first-label probability is

    H_n(z) = z^alpha (1+z/n)^n / (1+(z/n)^alpha).

Set m=floor(alpha)+2 and let D=-Delta_1^m(x^alpha)(0)>0. For x>0 the
m-th derivative of x^alpha is strictly negative (exactly one factor is
negative). The integral expression for the forward difference passes to
zero: the integrand is proportional to (sum_{i=1}^m t_i)^(alpha-m),
integrable near the cube's origin because alpha>0. Equivalently restrict
to a cube away from the origin to get a uniform strictly negative
contribution, then take x down to zero for the difference.

For 0<=z<=1 and n>=1, |H_n(z)-z^alpha| <= 2 z^(alpha+1): the multiplier is
between 1-z and e^z, and e^z-1<2z. Define M=sum_{j=0}^m binom(m,j) j^(alpha+1)
and choose h=min(1/m,D/(4M)). Then
Delta_h^m H_n(0) <= -D h^alpha + 2 M h^(alpha+1) <= -D h^alpha/2.
Meanwhile Delta_h^m G_n(0)>=0. If the original output has worst-case TV
error epsilon_n, each of the m+1 grid points obeys
|G_n(jh)-H_n(jh)| <= n^alpha e^(mh) epsilon_n. Summing with the absolute
finite-difference weights yields

    epsilon_n >= [D h^alpha / (2^(m+1) e^(mh))] n^(-alpha).

This proof is non-asymptotic and applies to arbitrary adaptive algorithms
with internal randomization and a hard cap, not only Wald-style algorithms.
In particular the obstruction at finite cutoff is quantitative, not merely
the observation that a noninteger target is not a polynomial. The extremal
witness compares a short grid of source laws whose rare probability is of
order 1/n. It does not imply a TV lower bound on a particular model context.

## Matching alphabet dependence: independent rare-coordinate witnesses

Take n>=K and s=floor(K/2). Use s known bulk atoms with weight 1/s each
and s known rare atoms with weights z_i/n. Normalize by the total S.
Independently put every z_i on the uniform grid {0,h,...,m h}. Fix all
coordinates except i and put S0=1+sum_{j!=i} z_j/n. Padding as before
and expanding over length-n strings, the probability of output i
multiplied by (1+z_i/(n S0))^n is a nonnegative-coefficient polynomial
in z_i. Every raw string probability has denominator S^n and its
numerator is a nonnegative monomial in z_i.

Write A=s^(alpha-1)/n^alpha. The powered target's mass of atom i is

    A z_i^alpha / (1 + A sum_j z_j^alpha).

After multiplying by (1+z_i/(n S0))^n, the resulting function differs
from A z_i^alpha by at most 2 (m h) A z_i^alpha for m h<=1: the
numerator multiplier is between 1 and e^(m h); the added denominator
term is at most (s/n)^alpha (m h)^alpha <= m h, and S0>=1. Let
L=sum_{j=0}^m binom(m,j) j^alpha. Then choosing
h<=min{1/m,D/(4 m L)} ensures its m-th difference is at most
-D A h^alpha/2, uniformly in the other coordinates. The sampler's
difference is nonnegative. Since the multiplier is at most e and
the difference coefficients are at most 2^m, the mean *absolute*
coordinate error over the m+1 grid values is at least
D A h^alpha/[2^(m+1) e (m+1)]. It is important here to average over
each coordinate, not to pick a different worst-case law for every i.

Average over the product grid and sum these s independent-coordinate error
bounds. Some law has TV ≥ c_alpha s A = c_alpha (s/n)^alpha, which is
≥ c'_alpha (K/n)^alpha. For n<K use monotonicity in budget on this same
alphabet and the lower bound at n=K. If exactly K positive labels are
required, take a limit with arbitrarily small positive weights at the
zeros: both the algorithm's output probabilities (finite transcript
polynomials) and q are continuous. The proof places no restrictions on
the internal coin distribution or adaptive stopping.

In particular on arbitrary countable laws without a support bound, uniform
TV cannot be driven to zero by increasing a finite hard budget. This is
consistent with instancewise eventual exactness. The K-dependent theorem
does not quantify the effective vocabulary of a real logit law.

## Why this changes the research direction

At fixed vocabulary size the same Wald truncation already attains the worst
case exponent among all algorithms; a better gate can only change constants
or exploit the actual spectrum. For real workloads, the measurable question
is now whether the cap/TV frontier is better than well tuned approximations on
the intended context distribution. No worst-case result here guarantees that
empirical win. Conversely, a strong cheap approximation on CALM does not
invalidate the finite-alphabet matching theorem. For growing vocabularies, this is a uniform worst-case result; it does not make
K alone an accurate cap predictor for a specific workload.

## Numerical binary check (not a replacement for the sign proof)

At alpha=2.75, m=4, step h=.02, the limiting transformed target
has fourth forward difference -3.8984179873e-6. For n>=32 its
difference from the finite-n target is bounded by 3.88e-7 via
log(1+u)>=u-u^2/2 and 1-(1+v)^(-1)<=v. Using an absolute weight
sum bounded by (1+exp(h))^4 yields a binary numerical lower coefficient
about 2.1076e-7 on n^(-2.75). The generic symbolic proof above does not
need this small numerical coefficient; it is not a practical constant.

## Closest checked prior art (not exhaustive)

[Taylor, Dice enterprises and polynomial approximation, Theorem 1.1](https://arxiv.org/html/2610.38964v1)
relates uniform query tails of an exact scalar simulator to polynomial
approximation in a fixed finite dimension. Its converse assumes scalar
values uniformly in the interior of (0,1); powered coordinates can reach
0 and 1. It does not state the minimax vector-TV rate of arbitrary capped
approximate samplers jointly in alphabet and draw budget. Compare also
[Holtz–Nazarov–Peres](https://arxiv.org/abs/0808.1936) for positive polynomial
approximation and exact scalar Bernoulli factories. The distinct proof
ingredient here is summing per-coordinate obstructions over one product
family of normalized dice, while preserving the nonnegative coefficients
of an actual bounded sampler.

A corollary is the same sharp worst-law deadline-tail order for eventual
exact algorithms: truncating any such algorithm and substituting an
arbitrary label bounds its TV error by its tail probability, so the
minimax approximation lower bound also lower-bounds its worst tail.
The same Wald program attains the upper bound simultaneously for all n.
The worst witness law may change with n.

## Selective delivery: abstention cannot remove the fixed-yield obstruction

Allow any sampler to return either a label or an abstention within $n$
IID calls. Write $E$ for delivering a label and measure TV *only among
deliveries*, not by pricing an abstention as an error. Suppose
$\inf_{p:\,|\operatorname{supp}p|\le K}\Pr_p(E)\ge\rho$, for some
$0<\rho\le1$. For any fixed noninteger $\alpha>1$, $K\ge2,n\ge1$,
there is $c_\alpha>0$, independent of $\rho,K,n$, such that
$$
 \sup_{p:\,|\operatorname{supp}p|\le K}
 d_{\rm TV}(\mathcal L_p(Y\mid E),q_\alpha(p))
 \ \ge\ c_\alpha\min\{1,(\rho K/n)^\alpha\}.
$$
The sampler may be randomized, know the alphabet and guess unseen labels.
The yield must hold **for every law**, not just averaged over a benchmark.
The always-return upper bound above remains feasible. Thus at each fixed
positive $\rho$ the joint $K,n$ order is sharp, with constants that
may depend on $\rho$; sharp dependence as $\rho\to0$ is not claimed.

**Proof.** Let $m=\lfloor\alpha\rfloor+2$,
$D=-\Delta_1^m x^\alpha|_{x=0}>0$ as above, and
$L=\sum_{j=0}^m {m\choose j}j^\alpha$. Fix
$0<\eta\le\min(1/4,D/(4L))$, and choose $c\in(0,1]$ with
$e^c-1\le\eta$ and $c^\alpha\le\eta$. Put
$s=\min(\lfloor K/2\rfloor,\lfloor n/\rho\rfloor)$,
$u=c\rho,\ h=u/m,\ a=s^{\alpha-1}/n^\alpha$.
Use the bulk/rare alphabet above, with independent rare-atom weights
$z_i/n$, where $z_i=hJ_i$ and $J_i\sim\mathrm{Binomial}(m,1/2)$.
Fixing the other coordinates, write $z=z_i$,
$S_0=1+\sum_{j\ne i}z_j/n$,
$M(z)=(1+z/(nS_0))^n$, and $D_i=1+a\sum_{j\ne i}z_j^\alpha$.

Let $G_i=M\Pr(Y=i,E)$ and $G=M\Pr(E)$. Padding to $n$ draws and
summing over strings, both polynomials have nonnegative coefficients,
coefficientwise at most those of $M$. Hence $G(0)\ge\rho$, and on
$0\le z\le u$,
$$
 1\le G(z)/G(0)\le 1+(e^{c\rho}-1)/\rho\le1+\eta .
$$
The last inequality uses convexity of the exponential on $[0,c]$.
Also $1\le D_i\le1+c^\alpha\le2$, since $s\rho/n\le1$; and
$az^\alpha/D_i\le c^\alpha(s\rho/n)^\alpha/s\le\eta$.
Thus $Gq_i=(aG(0)/D_i)z^\alpha H(z)$ with
$(1+\eta)^{-1}\le H(z)\le1+\eta$. At the grid points the perturbation
of the $m$-th difference of $z^\alpha$ is at most $\eta L h^\alpha$.
It follows that
$$
 \Delta_h^m(Gq_i)(0)\le
 -\frac{aG(0)}{2D_i}D h^\alpha,\qquad
 \Delta_h^m G_i(0)\ge0 .
$$
Take the difference of these inequalities and bound it above by the
absolute finite-difference weights times
$G(z)|G_i(z)/G(z)-q_i(z)|$. The binomial weights sum to $2^m$ and
$G(z)\le(1+\eta)G(0)$, so $G(0)$ cancels: the *mean* conditional
coordinate error over $J_i$ is at least $c'_\alpha a h^\alpha$,
uniformly over all other coordinates. Average over their product grid,
sum over the $s$ rare atoms, and divide by two. Some single law has TV
at least $c''_\alpha(s\rho/n)^\alpha$. Finally
$s\ge\min(K/3,n/(2\rho))$, which gives the stated bound.

**Zero-bias corollary, even without uniform yield.** On a binary alphabet
there is no finite-cap sampler whose delivered label is exactly
$q_\alpha$ whenever it delivers and which has any positive chance of
delivery at an interior law, if this exactness is required for all
interior laws. In odds $t=p/(1-p)>0$, its two output subprobabilities
multiplied by $(1+t)^n$ are nonnegative polynomials $P_1(t),P_0(t)$.
If it delivers anywhere in the interior then it delivers throughout it;
universal conditional exactness gives both polynomials nonzero and
$P_1/P_0=t^\alpha$. The ratio of two nonzero polynomials has an
*integer* order of zero or pole at $t=0$, a contradiction. This is
not a claim of bias at every individual law, nor about fixed wall-clock
deadlines permitting an unbounded number of oracle calls.
