# Exact decisions for a fixed-direction rank reversal

Fix one model pair, its direction, and a task mixture before inspecting the evaluation pool. There are $T$ tasks, with equal weights $u_t=1/T$ and fixed mixture weights $w_t\in[u_t/2,3u_t/2]$ summing to one. Write $d_t$ for the full-pool mean of the oriented item difference in task $t$. Two scores in $[0,1]$ yield an oriented difference in $[-1,1]$. The event of interest is

$$
U=u^\top d<0<W=w^\top d.
$$

Equality at either endpoint means the event fails.

## Exact certificate for partial scores

Let $N_t>0$ be the total item count, $n_t$ the verified count, and $s_t$ the sum of the verified oriented differences. With $r_t=N_t-n_t$ unread items, the possible task means form the box

$$
d_t\in[L_t,R_t],\qquad
L_t=\frac{s_t-r_t}{N_t},\quad R_t=\frac{s_t+r_t}{N_t}.
$$

The box is exact when every unread item difference can be any real number in $[-1,1]$ without additional constraints. For $r_t>0$, each $d_t$ in its interval is achieved by setting every unread difference in that task to $(N_t d_t-s_t)/r_t$. One item difference $x$ can be realized by the two oriented scores $\max(x,0)$ and $\max(-x,0)$. This is a statement about feasible completions. It requires no stochastic independence of the model scores.

All completions reverse precisely when $u^\top R<0$ and $w^\top L>0$. These are the attained worst values of the two inequalities because the weights are positive. When the first test fails, $R$ witnesses a nonreversal. When only the second fails, $L$ witnesses a nonreversal.

To determine whether **any** completion reverses, first check $u^\top L<0$. If this fails, the box has no point with strict negative $U$. Otherwise let

$$
M=\max\{w^\top d:L\le d\le R,\ u^\top d\le0\}.
$$

This closed problem is a fractional knapsack. Start at $L$ and allocate increases $x_t=d_t-L_t$ with caps $R_t-L_t$ and total budget $-\sum_t L_t$. Fill in decreasing order of $w_t$ until the budget or the capacity is exhausted. Equal $u_t$ gives each unit of increase the same budget cost. If a lower-weight task receives mass while a higher-weight task has spare capacity, moving mass to the latter improves the objective. This exchange proves optimality of the sorted allocation.

A reversal is feasible exactly when $u^\top L<0$ and $M>0$. One direction follows from inclusion in the closed problem. For the other, let $d^*$ be a maximizing point. If $u^\top d^*<0$, it is already a reversal. Otherwise let $d'=(1-\lambda)d^*+\lambda L$, where

$$
\lambda=\frac{M}{2(M+|w^\top L|)}.
$$

Then $u^\top d'<0$ and $w^\top d'\ge M/2>0$. This step supplies a strict witness even when the closed optimum lies on $U=0$. Marginal feasibility of $U<0$ and $W>0$ in isolation is insufficient.

The decision is **certified** when all completions reverse, **excluded** when none do, and **undetermined** when both outcomes have feasible completions. The certificate applies regardless of how the verified items were chosen. The algorithm takes $O(T\log T)$ arithmetic operations. Extra constraints such as binary-only scores or shared score relations across several model pairs can shrink the feasible region. The box's universal certificates and exclusions remain sound on any such subset, while its feasibility witnesses then require a check against the smaller set.

## Before reading the pool and near a boundary

Suppose no evaluation difference has been revealed and the observed data impose no further restrictions on the unread scores. For any $w\ne u$, set $a=w-u$ and $q=\|a\|_2^2>0$. Then $u^\top a=0$ and $w^\top a=q$. For sufficiently small $c>0$, the means

$$
d^+=c(a-\tfrac q2\mathbf 1),\qquad d^-=-d^+
$$

are both attainable with every item difference in $[-1,1]$. The first completion gives $U=-cq/2$ and $W=cq/2$. The second gives the opposite signs. The discovery observations and frozen endpoint can be identical in the two worlds. The equality $w=u$ makes a reversal impossible.

This construction is for a fixed pair and endpoint with no evaluation scores read. It gives no ambiguity guarantee at every query budget. A partial panel can already certify or exclude some events, and a fully read panel fixes the answer. The construction also gives no bound on the number of successes in every slate of size $K$. Worlds constructed pair by pair may be incompatible when they share model scores. For example, the three oriented differences on one item satisfy $D_{ab}+D_{bc}=D_{ac}$.

A one-item construction locates the ambiguous cases close to a decision boundary. Choose $d^0=c(a-q\mathbf 1)$ with small enough $c>0$ that all its coordinates are in $(-1,1)$. Its gaps satisfy $U^0=-cq<0$ and $W^0=0$. Start with every item in task $t$ equal to $d_t^0$. Pick one unread item in task $j$. Set its difference to $d_j^0+\eta$ in one world and $d_j^0-\eta$ in the other, choosing $\eta>0$ small enough to maintain the item bounds and $\eta u_j/N_j<cq$. The uniform gap stays negative. The weighted gaps are $+w_j\eta/N_j$ and $-w_j\eta/N_j$. These two worlds differ in one item and lie arbitrarily close to the boundary.

For a uniformly drawn size-$n_j$ subset without replacement in task $j$, the pivot is missed with probability $1-n_j/N_j$. On a miss, even the sampled item identities and scores are identical in the two worlds. A sound certificate must abstain on that event. With equal prior mass on the two worlds, a forced binary decision has error at least $(1-n_j/N_j)/2$ averaged across them, so its worst-world error is at least as large. The same bound holds for at most $n_j$ adaptive distinct queries in task $j$ if the pivot index is uniform and hidden independently of the sign, with no side information about its location. Before a hit, the common-data query path can visit at most $n_j$ candidate indices. This is a worst-case bound for continuously valued, near-boundary instances under the stated access model. Changing a single item can move the two gaps by at most $2u_j/N_j$ and $2w_j/N_j$, respectively. A sufficiently large decision margin rules out a one-item reversal, and side information exposing the pivot can defeat the adaptive bound.

## Optimal selection at a fixed slate size

Let $E_{p,+}$ and $E_{p,-}$ be the two directional events for pair $p$, including both strict inequalities in each event. Suppose their true probabilities $q_{p,d}=\Pr(E_{p,d}\mid\mathcal I)$ are known conditional on the information used to select a slate. A slate of size $K$ includes at most one direction per pair. Its conditional expected hit count is $\sum_{(p,d)\ \mathrm{in\ slate}}q_{p,d}$ by linearity of expectation. For each selected pair, replacing its direction by a maximizer of $q_{p,d}$ cannot lower the sum. Selecting the $K$ largest values of $\max_d q_{p,d}$ then gives the maximum, since any selected smaller value can be exchanged with an unselected larger value. Cross-pair dependence is unrestricted. The objective is expected hit count, and the probabilities are for the joint strict reversal event within each pair and direction.

## API and synthetic verification

Call **certify(total_counts, verified_counts, verified_sums, weights)** in **src/certificate.py**. The four inputs are aligned by task. The verified sums already use the chosen orientation. Pass integers, fractions, finite decimal objects, or strings for exact weights and sums. If recorded scores are binary floats, **Fraction.from_float** on each recorded score represents that value exactly before subtraction and summation. Supply the actual frozen weights as exact rationals that sum to one. The API rejects bare floats.

The result contains **status**, **uniform_bounds**, **weighted_bounds**, and **max_weighted_at_nonpositive_uniform**. The last field is **None** when the closed half-space misses the box. The two witness fields, **reversal_witness** and **nonreversal_witness**, contain the possible task means, exact gaps, and the per-task constant that fills all unread items. An unavailable witness is **None**, and the undetermined status includes both.

For the CLI, run **python src/certificate.py INPUT.json** from this directory. Supply a JSON object with the four argument names. The CLI preserves JSON decimal values exactly and emits the gaps and witness scores as rational strings. With no input path, the script checks exact extreme cases and compares synthetic boxes with an independent SciPy LP. The LP maximizes simultaneous slack in the two strict inequalities. Rational arithmetic checks equality, arbitrarily small nonzero gaps, and completions on either side of a one-item boundary. The selfcheck uses no score files.
