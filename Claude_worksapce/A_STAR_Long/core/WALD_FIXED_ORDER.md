# Sharp all-law cost of a fixed-order Wald gate

Extension of [Wald-stopped powering](WALD_STOPPED.md), Theorems 1–3.
This result concerns the fixed collision order of that gate, not adaptive
powering methods or a lower bound on every exact sampler.

Let p be an unknown countable IID law, alpha=k+beta>1 noninteger,
s=alpha−1, Z_t=sum_x p_x^t, and R=Z_s/Z_alpha. Assume an exact integer
candidate sampler of cost Theta_k(Z_k^(-1/k)) and the independent gate of
the base theorem. Statements in terms of R concern R finite.

**Theorem.** For each fixed integer r>=k, the total mean raw-draw cost is
Theta_(alpha,r)(R), uniformly in p. For each fixed 1<=r<k it is at most
O_(alpha,r)(R^(1+eta)), and a family attains that order, where

    eta = beta*(s-r)/(r*(s-1)).

Thus r=k is the smallest fixed stopping order in this construction with a
uniform O(R) guarantee. Constants are allowed to depend on alpha and r;
this is not a growing-exponent guarantee.

**Upper bound.** Write mu_r for the mean time to the first r-collision.
For r>1, the probability of an r-collision in t draws is at most
choose(t,r) Z_r, so mu_r >= c_r Z_r^(-1/r); use mu_1=Z_1=1 for r=1.
The integer candidate term in the exact cost identity, divided by R,
is therefore at most a constant times

    Z_k^((k-1)/k) Z_r^(beta/r) / Z_s.

If r>=k then k and r exceed s. Monotonicity of sequence norms bounds
this expression by Z_s^(((k-1)+beta)/s-1)=1. The remaining term is rR,
which also supplies the matching lower bound.

If r<k then 1<=r<s<k. Use norm monotonicity on Z_k, and log-convexity
of moments between 1 and s on Z_r:

    Z_k <= Z_s^(k/s),    Z_r <= Z_s^((r-1)/(s-1)).
    (k-1)/s + beta*(r-1)/(r*(s-1)) - 1 = -eta/s.

Because Z_alpha <= Z_s^(alpha/s), R >= Z_s^(-1/s). The candidate term
is thus O(R^(1+eta)); rR is no larger in order since R>=1.

**Sharp family.** Set a=(s-1)/s. Take one head of mass m^(-a) and m
uniform tail labels sharing the rest. For t>s the head dominates Z_t,
for t<s the tail dominates, and at s both contributions have the same
order. Thus R=Theta(m^a), Z_k=Theta(m^(-ak)), and Z_r=Theta(m^(1-r)).
The integer candidate cost is Theta(m^a). Further, mu_r is
Theta(m^(1-1/r)). The union bound already supplies the lower bound.
For the upper, discard head draws (constant expected overhead), and
embed the uniform tail draws in a unit-rate Poisson process. In a time
block of length m^(1-1/r), each of the m independent label processes
has Poisson mean m^(-1/r), so its probability of at least r arrivals
is at least a positive constant depending on r divided by m. The
probability that some label reaches r within a block is bounded below
uniformly in m. Independent blocks give an expected O(m^(1-1/r))
elapsed time; independent exponential interarrivals identify this
with the expected draw count. The r=1 case is immediate.

Inserting these scales into the exact cost identity gives the ratio
of the candidate term to R as Theta(m^(beta*(1/r-1/s))) =
Theta(R^eta), establishing sharpness.

**Illustrations.** At alpha=3.5, r=2 is linear on uniform laws but
has sharp worst-case cost Theta(R^(13/12)). At alpha=2.75, r=1 has
sharp worst-case cost Theta(R^(7/4)); r=2 stays linear. These are
raw query counts. Whether the inputs used by CALM approach this
worst case, or what the resulting wall time is, is a separate question.
