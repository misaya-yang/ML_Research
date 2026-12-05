# Why the information bound is not attainable for K≥3

## Model and result

We observe a stopped sequence of IID labels from unknown p on K≥2
labels and independent private randomness. The provisional label Y
and final label Z have their exact marginals q_gamma and q_alpha,
respectively, for all p, where q_a(i) is proportional to p_i^a and
1≤gamma<alpha. Revising means Y≠Z. Write C for expected raw calls
and r for revision probability, both at the uniform law u. It is
not assumed that the expected budget is uniform in a neighborhood,
or that the tail of the stopping time has a second moment.

Let beta=alpha−gamma and b0=beta²(K−1)/(2K). The information
bound is Cr≥b0. For every K≥3 there is a constant δ_K>0 such
that any exact family with r→0 has liminf Cr≥b0(1+δ_K).
For K=3 the certified unconditional increment is log(25/9)/32 = 3.19266%. If the provisional cost is o(C), the stronger increment is 7.1797%. The earlier elementary witness below gives δ_3 = [(sqrt(617)−5)/296]^2 > .0044.

This is a strict obstruction for every causal algorithm, not just a
pairwise construction. It does not give the sharp K≥3 optimum.
The existing pair-walk upper bound is (K−1)b0.

## Stopped score, with only finite local mean

Work on the tangent subspace of vectors summing to zero. Set
D=e_Z−e_Y, M_n=Σ_{t≤n}(e_{X_t}−u), v=(K−1)/K and b=beta v.
Differentiating the exact marginals at u gives

    E_u[D M_N^T] = (beta/K) I_T,
    E_u⟨D,M_N⟩=b,   E_u||M_N||²=v C,   E_u||D||²=2r.

Justification of the derivative: for fixed m and a tangent increment
h, consider a hybrid source with first m potential draws at u+h,
then draws at u, and use the same stopping rule. The hybrid
expectation of any bounded terminal observable is differentiable
by its finite prefix likelihood with derivative equal to the stopped
prefix score times that observable. The KL from the hybrid stopped
transcript to the all-(u+h) stopped transcript is the one-step
KL(u||u+h) times E_hybrid[(N−m)_+]. The first-m likelihood ratio
under u is bounded by 1+o_h(1) for fixed m, so the latter tail mean
is at most (1+o_h(1)) E_u[(N−m)_+]. Pinsker thus controls the
difference between hybrid and full directional quotients uniformly
by a constant times sqrt(E_u[(N−m)_+]). Take m→∞ and use
stopped-score L² convergence from martingale isometry. This avoids
differentiating a likelihood sum with unbounded stopping time.
At u the escort-map differential on tangent directions is a I_T
for exponent a, giving the stated identity.

## A subharmonic witness separates three or more labels

Let A be the K(K−1) distinct roots e_j−e_i. For η>0 define

    f(x)=Σ_{a∈A} [log(η+||x−a||²)−log(η+2)].

It is smooth, f(0)=0 and ∇f(0)=0 by central symmetry. Its Hessian
and third derivatives are bounded. In dimension d=K−1 each
term has Laplacian 2[(d−2)||x−a||²+dη]/(η+||x−a||²)²,
nonnegative when d≥2. At any root, exactly one term tends to
minus infinity as η↓0, and the other terms remain bounded,
so choose η with f(a)≤−1 for all a.

Cauchy–Schwarz gives Cr≥b0=b²/(2v). Put
t=b/(2r), δ=Cr/b0−1 and E=M_N/t−D. The score identities imply
E||E||²=2rδ. At u each increment has zero mean and covariance
I_T/K. Taylor expansion has a nonnegative second-order term
for f, and the absolute third-order remainder per step is
O_K,η(t^-3). Summing to N, first truncate at a bounded time
and then use L² convergence of the stopped walk with bounded
Hessian, yields E f(M_N/t)≥−O(C/t³).

On the other hand, if G bounds ||∇f|| on the roots and L
bounds the Hessian operator norm, Taylor at D gives

    E f(M_N/t) ≤ −r + G sqrt(r E||E||²) + (L/2)E||E||².
    Thus √2 G sqrt(δ)+Lδ ≥ 1−O(Cr²).

If Cr is bounded and r→0, this forces a strictly positive
gap. If Cr diverges the lower bound holds trivially.

For K=3 the squared distances from one root are 0,2,2,6,6,8.
At η=1/64 the exponential of f at a root is
η(η+6)²(η+8)/(η+2)⁴ < 1/3, so f(a)<−1.
The root gradient is parallel to the root by symmetry; its norm
is at most 5/sqrt(2) from the exact radial contributions
R²/(η+R²). Globally, at most one root is within distance
sqrt(2)/2 of x, so the Hessian norm is ≤
2/η+10/(η+1/2)<148. Therefore 5sqrt(δ)+148δ≥1 in the
asymptotic limit, giving the displayed δ_3.

## Interpretation

The Fisher argument pretends one can spend nearly all stopped
score energy on the rare directions that cause actual revisions.
For a single tangent direction (binary source) an excursion can
indeed do this. In two or more dimensions the subharmonic test
rules it out, even if the procedure is not pairwise and can
adaptively decide when to stop. This is a qualitative barrier,
not predictive of a GPU speedup. A separate restricted-class
result may explain exactly why the independently proposed
pair-walk construction cannot be improved within its class.

## Stronger K=3 witness with a checked exponential envelope

Identify the tangent plane with C and scale it by 1/sqrt(2), so
the six roots project to sixth roots of unity. Set
f(x)=log[(1+|z(x)^6−1|²)/2]/log 2. This f is subharmonic
(log(1+|holomorphic|²)), with bounded second and third derivatives
globally, f(0)=0 and f(root)=−1. For t=|z(x)−z(D)|,
at any root D we have |z(x)^6−1|≤(1+t)^6−1, hence

    f(x) ≤ f(D)+24 ||x−D||²/log 2.

To verify the displayed bound, 1+((1+t)^6−1)^2≤exp(48t²)
for t≥0: expand the square and use
180t³≤12t²+675t⁴ and 780t⁵≤12t⁴+12675t⁶, both perfect-square
inequalities. Absorb each remaining odd monomial by the average
of its even neighbors. The even coefficients are bounded by
those of the Taylor series of exp(48t²). At D=0 the same bound
follows from (1+|z^6−1|²)/2≤1+t^6+t^12/2≤exp(48t²).
Thus E f(M_N/t_scale)≤−r+48rδ/log 2 (where t_scale is
the score scale previously called t). The subharmonic lower
bound implies δ≥log(2)/48>0.01444 in the asymptotic limit.
For K=3 this improves the elementary log-well constant above.
It is a lower bound relative to Fisher, not the value of the
best sampler.

## Why preassigning the two candidate labels cannot close the gap

There is an independent, stronger obstruction within the class that
starts with independent Y~q_gamma,V~q_alpha and always keeps Y
or switches to V. After startup the correction learns only their
unordered pair and orientation, then receives fresh raw draws.
The bound applies also when the retained startup trace has a
uniformly bounded expected raw cost across the algorithm family.

Uniform random relabeling preserves revision and cost at u. For the
resulting permutation-equivariant scheme let F_ij be signed accepted
flow from i to j, summed over both orientations of the preassigned
pair. Global exactness forces the net inflow to j to equal q_alpha(j)
−q_gamma(j). By the stopped-score lemma F is differentiable at u.
Its derivative has shape a(v_j−v_i) by equivariance and antisymmetry,
and net inflow fixes a=beta/K. Conditional on B={i,j}, perturb using
theta=p_j/s, s=p_i+p_j=2/K fixed. At theta=1/2 the probability
of B is 2/K² and F_ij=0, so the derivative of the conditional
signed revision is 2beta. The orientation carries Fisher
information 4beta² and each fresh raw label carries 4s.
The conditional signed revision takes values in {−1,0,1} with
zero mean at the centre. Stopped score Cauchy–Schwarz therefore
gives r_B≥beta²/(beta²+s C_B), where C_B is the mean post-startup
raw cost. If a bounded-cost startup trace is retained, its
conditional Fisher information contributes only an additional
bounded term in the denominator by conditioning the stopped
startup score and using its L² isometry. Jensen over pairs,
whose total mass is W=(K−1)/K, gives the asymptotic lower
bound beta²W²/s = (K−1)b0. This matches the pair-walk upper
bound in this class. The proof does not require preserving each
pair's flux away from u or restricting available raw draws to i,j.

## Faster-than-total previews incur a stronger penalty

Suppose the first label costs o(C) raw draws in expectation at u,
with no requirement to discard its raw transcript, and C is the
expected total cost there. In this class,

    liminf Cr ≥ beta² (K−1)^3 / [K+(K−2)sqrt(K)]².

For K=3 the constant is 8β²/(3+√3)², 7.18%
above the Fisher constant (rather than the general 3.193%
bound). This is a conditional lower bound, not an achievable
constant. It applies to any final exact algorithm, without a
fixed pair or a separately drawn proposal.

For proof, symmetrize under label permutations and put d=K−1.
Given Y=i at u, all revisions to j≠i have probability r/d.
Write u_i=(e_i−u)/sqrt(d/K) and P_i=u_i u_i^T in the tangent
space. Conditional D=e_Z−e_Y has variance r(1−r)K/d along
u_i and r/d along each unit tangent direction orthogonal to u_i.
The derivative A_i of E[D|Y=i] at u has the form
aP_i+b(I_T−P_i) by invariance under permutations fixing i.
All i have equal conditional continuation cost by symmetry.
Conditional continuation score covariance is K times that
expected continuation cost times I_T by stopped isometry,
and its covariance with the startup score is zero by conditioning
on the startup transcript. Conditional startup Fisher operator
norm is at most K² times unconditional expected startup calls:
use the probability 1/K of Y=i and subtract its conditional
mean. Thus it is o(C) even if the entire prefix is retained.
Stopped conditional score Cauchy–Schwarz yields

    |a| ≤ K/sqrt(d) · sqrt(Cr)(1+o(1)),
    |b| ≤ sqrt(K/d) · sqrt(Cr)(1+o(1)).

Here the conditional derivative is valid by the same finite
prefix hybrid argument followed by differentiating conditional
expectations with the positive denominator P_u(Y=i)=1/K.
Since E[D|Y=i]=−r K(e_i−u)/d and the derivative of the given
provisional marginal is gamma I_T, the derivative of the
mixture weights contributes −r gamma K I_T/d. Averaging A_i
with uniform weights and using Σ_i P_i/K=I_T/d gives

    [a+(d−1)b]/d = beta + r gamma K/d.

Combine both bounds and take the limit along bounded Cr
sequences (then r→0 as the budget grows). If Cr diverges the
bound is automatic. This demonstrates a cost specifically
associated with having the provisional result much earlier
in sample work, not with all causal correction.

For the unconditional ternary result, keeping the Taylor
remainder gives (1 le (48/log 2)(Cr/b0-1)+O(Cr^2)).
Since the explicit pair strategy is feasible with r=O(1/C),
the same analysis gives a lower bound on optimal ternary risk
(b0(1+log 2/48)/C-O_β(C^{-2})), not just a subsequential
strictness statement.

### A continuous startup-vs-revision lower frontier

More generally let the expected provisional cost be at most η
times the **actual** total expected raw cost C at u, for
0≤η<1/2. Then the same centered argument gives

    liminf Cr ≥ beta² d³ /
      [ K sqrt(1+(d−1)η) + (d−1)sqrt(K(1−η)) ]²,   d=K−1.

For a prescribed total cap one may multiply the resulting lower
bound by the ratio of cap to actual total cost, provided the
startup-fraction assumption is stated for actual cost. This lower
frontier does not assert attainability.

To see the interpolation, the conditional mean of the full
stopped score given Y=i is K gamma(e_i−u), from the derivative
of the first marginal (future raw scores have zero conditional
mean). Total covariance gives average conditional score
covariance K(C−gamma²)I_T. Under relabeling symmetry the
longitudinal and transverse conditional score variances divided by
KC, s and t, thus satisfy s+(d−1)t≤d. Independent fresh
continuation contributes the isotropic fraction at least 1−η
to both eigenvalues. In the previous proof the right hand side
of the summed derivative bound is then proportional to
K sqrt(s)+(d−1)sqrt(Kt). On the trace boundary its unconstrained
maximum is t=1/2, s=K/2. For η≤1/2 the feasible maximum is
t=1−η, s=1+(d−1)η. Inserting these into the same conditional
derivative inequality gives the bound. In K>2 a sub-half startup
fraction has an information penalty over the unconstrained
Fisher heuristic, quite apart from the additional universal
subharmonic obstruction already proved.

### Verified ternary improvement to 3.19% above Fisher

The simpler sixth-power witness can be strengthened without changing
the stochastic argument. Use the same scaled tangent coordinate z,
let (P(z)=(1-z^6)(1-z^6/8)^3), (ε=3/4), and set
(f(x)=log[(ε^2+|P(z)|^2)/(ε^2+1)]/
log(25/9)). Again f is smooth and subharmonic, equals zero at 0
and −1 at all six roots, and has bounded second and third
derivatives. For both types of contact points D the polynomial
certificate gives the uniform quadratic envelope

    f(x) ≤ f(D) + [32/(2 log(25/9))] ||x−D||².

At a unit root, rotational invariance reduces to z=1+w. Bound
(|P(1+w)|/ε) by the nonnegative polynomial of absolute
Taylor coefficients evaluated at (|w|). Let (c_j) be the
coefficients of its square. To majorize this by
(exp(32|w|^2)-1), at each even power (2j) use
ℓ = floor(1024s)/1024 of the remaining slack (s)
to absorb (c_{2j+1}|w|^{2j+1}) by AM–GM and charge
c_(2j+1)²/(4ℓ) to the next degree. All 24 residual
even slacks are strictly positive by exact rational arithmetic.
At 0, bound (|P(z)|) by ((1+|z|^6)(1+|z|^6/8)^3)
and compare its normalized square with the same exponential;
all eight positive coefficients pass directly. Run
`python3 -B test_ternary_revision_polynomial.py` to check both
claims, without models, floating-point tolerances or GPU work.

The stopped test therefore gives
liminf Cr ≥ (β²/3)[1+log(25/9)/32] for K=3.
The 3.19266% is a certified increment over Fisher for general
causal samplers at uniform, not an assertion that this bound is
attained. Stronger fast-preview bounds have an extra premise and
remain separate.
