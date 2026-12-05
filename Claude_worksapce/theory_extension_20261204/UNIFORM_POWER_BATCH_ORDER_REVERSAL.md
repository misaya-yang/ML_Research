# Same target on the uniform instance, opposite cost ordering at different batch sizes

Let α>1 be fixed, computable, and noninteger, and k=ceil(α).
Fix a common countable alphabet; the simulator is given the exponent and
M, sees raw IID samples only, and must be exact on **all** source laws.
Evaluate its expected cost pointwise at a source that is uniform on N
labels, without telling the algorithm the source is uniform.
At this input **both** exponents request exactly the same distribution
U_N^M. Nevertheless, for fixed growth exponent γ and M≈N^γ:

- If 0<γ<1/k, the integer optimum is smaller than the fractional
  optimum by at least a factor Ω(N^(1/k−γ)).
- If γ>1/k, the fractional optimum is smaller than the integer
  optimum by a polynomial factor, at least
  Ω(N^min(γ−1/k,1/α−1/k)/log N).
- No ranking at γ=1/k is implied. There, the integer order is Θ(N)
  and the fractional mean is between Ω(N) and O(N log N).

For α=3/2 and k=2, this gives fractional Θ(N) versus integer Θ(√N)
at M=1, and fractional Θ(N^(4/3)) versus integer Θ(N^(3/2)) at M=N.
The latter fractional lower uses the M/λ term of the one-log theorem.

This is a statement about algorithms with different universal validity
requirements, not about knowing U_N, two unknown-oracle tasks that are
identical on every input, or a latency claim.

## Derivation

The exact integer cyclic batch-collision engine (or repeated fresh
constant-success collision blocks) costs O_k(N^(1−1/k)) in expectation
per integer output; see the integer ingredient of
[the one-log theorem](EXACT_JOINT_ONE_LOG_MAIN_THEOREM.md).
For any *joint* exact integer sampler, compare U_N to the following
alternate law: increase one label's raw mass to θ such that its kth
power-normalized mass is 3/4, and spread the remainder uniformly.
Solving θ/(1−θ)=[3(N−1)^(1−k)]^(1/k) gives
θ=Θ_k(N^(1/k−1)). The raw KL D(U_N||p') is O(θ), by writing out
the two class masses; the negative special-label term can be dropped.
The output KL is M times a positive constant lower bound, because the
target special-label mass is 1/N versus 3/4. The stopped transcript KL
identity and data processing give Ω_k(M N^(1−1/k)), even allowing
fully shared work. A direct proof of the identity uses the predictable
increment of cumulative log likelihood at each requested raw draw; both
one-draw laws here have positive masses on the same finite support,
so bounded increments and E[T]<∞ justify optional stopping. Infinite
means satisfy the lower bound trivially.

For α noninteger, projecting onto the first coordinate and applying the
scalar singleton-witness lower gives Ω_α(N), including at U_N when
tested against all input laws. The universal one-log exact simulator
gives O_α(M N^(1−1/α)+N[1+log((M+2)N^(1−1/α))]) at U_N:
λ=N^(1/α−1) and W_M=N exactly. For polynomial M, the log is O(log N).
Compare the two displayed cost scales. For the high-demand ratio,
the integer exponent γ+1−1/k strictly exceeds both 1 and
γ+1−1/α. This is what changes the order; it is not a comparison
with a weak independent integer baseline.

The same-alphabet support cap, a known flatness promise, the public
pair-assisted integer frontier, and disclosing the unordered exact
spectrum are different oracle contracts. In particular, disclosure
that all positive masses are equal lets a universally promised-uniform
algorithm simply return M raw samples; the tilt and this reversal do
not survive that disclosure.
