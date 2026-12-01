# Conditional runtime transforms for mean-optimal binary monomial factories

Let a globally exact sample-only Bernoulli factory output r jointly IID bits
with odds equal to the product of its input odds to positive integer powers
α_j. For a particular *ordered* output tuple y, let s count its heads and
U=2s−r. Let N_j and D_j be input query counts and signed counts. Write
d=Σα_j, fix w_j>0, and put A=Σα_j w_j. Suppose at fair input the factory
attains the mean lower bound E[Σw_j² N_j]=rA².

**Conclusion.** Every tuple has exactly the same transformed count law:
```text
E_fair[∏ cosh(θw_j)^(−N_j) | Y=y] = cosh(θA)^(−r)  (θ real).
E_fair[∏ sec(tw_j)^(N_j)   | Y=y] = sec(tA)^r       (|t|A<π/2).
```
These one-dimensional transforms need not identify the full joint count
law at unequal weights. At equal weights they identify the conditional
total query-count law, which is then independent of the complete output.
For w_j=arccos(exp(−λc_j)), t=1, mean optimality at squared angles implies
moment optimality at original prices throughout the finite range A<π/2,
with no restriction on rA. The reverse for large angles is not asserted.

## Proof

The stopped-score equality gives Σ w_jD_j=A U. Under source log odds
2θw_j, the likelihood of a finite transcript relative to fair is
exp(θΣw_jD_j) times ∏cosh(θw_j)^(−N_j). The exact target tuple has
likelihood relative to fair exp(θAU)/cosh(θA)^r. Summing over finite
transcripts for this tuple uses global validity and almost sure termination
under the tilted input; cancel the common numerator. This proves the real
identity without any moment bound beyond that used in the stopped score.

At fair input the stopped real angle process W_n=Σw_jD_j(n∧T) is the
conditional expectation of its terminal value (finite expected counts
give L² convergence), so |W_n|≤rA. For any t_0>0 with t_0 rA<π/2,
exp(i t_0 W_n)∏sec(t_0w_j)^(N_j(n∧T)) is a complex martingale of
expectation 1, by conditioning on the selected source. Its real part
dominates cos(t_0rA) times the positive product, so monotone convergence
gives an integrable terminal product. Since all w_j>0, that product
also bounds exp(δΣN_j) for some δ>0. On a sufficiently small complex disk
around θ=0, each |cosh(θw_j)^(-1)| is ≤exp(δ), justifying termwise analytic
continuation. Substituting θ=it proves the second identity locally.

For integer counts N_j the series of each product of secants has
nonnegative coefficients (the tangent and secant differential equations
and their initial values give this recursively). Its radius is at least
π/(2 max w_j), beyond the stated open range. The expectation of each
coefficient equals the corresponding coefficient of sec(tA)^r by the
local identity and uniqueness of power series. Sum by Tonelli at every
0≤t<π/(2A), and use evenness for negative t. This also gives conditional
divergence at the first right-hand pole when each individual secant
remains finite there, by monotone convergence from below.

## Concrete consequences

Write C_2=Σw_j²N_j and C_4=Σw_j⁴N_j. The expansions of log sec give,
conditionally on *each* tuple,
```text
E C_2 = rA².
Var(C_2) = (2/3)(rA⁴ − E C_4).
```
There is also a sharp first-deadline identity. Every finite transcript
outputting y has at least α_js heads and α_j(r−s) tails from input j.
Indeed send p_j to 0 or 1 while fixing all other biases in (0,1), and
compare the order of the transcript probability with the target. Thus
N_j≥rα_j everywhere. Multiply the real identity by exp(θrA) and send
θ→+∞. For large θ each e^(−θw_j)·2≤1, so the integrand is bounded by
2^(rd): separate the minimum counts and bound the factor for every
excess query by 1. Its pointwise limit is 2^(rd) for the minimum count
vector and zero otherwise. The right-hand side tends to 2^r, giving
```text
P_fair(T=rd | Y=y) = 2^(r−rd).
```
The event T=rd and Y=y has probability k_y ∏p_j^(α_js)(1−p_j)^(α_j(r−s))
at any interior biases, since the counts are fixed on that event.
The fair identity gives k_y=1. Therefore for all interior p,
P_p(T=rd | Y=y)=Z(p)^r, where
Z(p)=∏p_j^α_j + ∏(1−p_j)^α_j. In particular the first feasible deadline
indicator is independent of the output at *every* input bias, not merely
the fair input. This is an exact-law constraint on candidate optimal
multi-output constructions, not evidence that a multi-output 3:2
construction exists.

[Two-source classification](binary_weighted_two_source_classification.md) ·
[Weighted moment bound](binary_weighted_moment_attainment.md)
