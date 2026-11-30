# Sample-dependent costs in partial resampling

This is a finite mathematical audit. It uses explicitly specified product measures and exact rational arithmetic. It contains no model generations, archived model traces, or empirical benchmark scores.

## Claim and coupling

Draw independent modules with joint law \(\mu=\bigotimes_i\mu_i\). A module value may include its entire random tape, output and generation length. Generating value \(x_i\) has nonnegative cost \(\ell_i(x_i)\). Write \(L_S(x)=\sum_{i\in S}\ell_i(x_i)\) and \(L=L_{[d]}\). A verifier accepts \(G\), with \(0<\mu(G)\), and the hidden correctness set satisfies \(H\subseteq G\). Both procedures first generate all modules and stop at the first accepted complete object.

On an assembled failure \(x\), label \(j\) resamples the coordinates \(S_j\) with probability \(w_j(x_{S_j})\). Each weight is nonnegative, is zero outside a cylinder contained in \(G^c\), and reads only coordinates it would discard. The sum of all active weights is at most one at every state. Remaining probability resamples every coordinate. The requested fixed-weight rule has \(w_j=\lambda_j1_{C_j}\). Overlaps between cylinders and a global sum of \(\lambda_j\) above one are permitted.

For each real deadline \(b\), the probability of delivering a member of \(H\) by \(b\) is at least its value under complete IID retries. A single coupling gives the same accepted object and attempt count, with the partial scheme's total cost at most the full scheme's cost.

To see this, let \(F=G^c\), \(q=\mu(F)\), and \(a_j=\mathbb E_\mu w_j\). Under an incoming product sample, routing failure to local label \(j\) and drawing a fresh \(S_j\) sends mass \(a_j\mu(dy)\) to the next state \(y\). Indeed, before the redraw the selected old \(S_j\) has law proportional to \(w_j\,d\mu_{S_j}\), the complementary coordinates have their original product marginal, and the redraw restores an independent product. The full-reset label sends mass \(a_0\mu(dy)\), where \(a_0=q-\sum_j a_j\). Thus the number of failures has law \(P(N=n)=q^n(1-q)\). Given \(N\), sample the endpoint from \(\mu(\cdot\mid G)\). Draw each past label independently with probabilities \(a_j/q\), including the full-reset label. Zero-mass labels can be omitted. When \(q=0\), both methods return their common first draw.

Construct the history backwards from that endpoint. For local \(j\), replace its scope with an independent old value drawn proportionally to \(w_j\,d\mu_{S_j}\), leaving the successor's complement in place. For label zero, draw the old full predecessor proportionally to \(1_F(1-\sum_jw_j)\,d\mu\). This produces the forward partial scheme's joint law by the preceding transition identity. Its total charge is the final object's cost plus the cost of each discarded old scope. Each generated coordinate copy contributes once to this accounting, either at the endpoint or at its last use. Construct the full-retry history with precisely these old discarded draws and the same endpoint. For each local label, add a new, independent product complement to that old scope. Marginalizing labels now produces independent failed samples with law \(\mu(\cdot\mid F)\), as required for ordinary IID retries. Those extra complement charges are nonnegative. This argument accommodates a correlation between a module's cost and its acceptability. It never conditions a retained complement on having a particular observed cost.

An alternative computation uses the subprobability measure of discarded costs

\[
K=\int_F\!\left[(1-\textstyle\sum_jw_j)\,\delta_{L(x)}+\textstyle\sum_jw_j\,\delta_{L_{S_j}(x)}\right]d\mu(x).
\]

For a finite-state accepted atom \(h\), the exact delivery-time measure is \(\mu(h)\,\delta_{L(h)}*\sum_{n\ge0}K^{*n}\). For a measurable hidden set, integrate the same expression over \(h\in H\). When full expected generation cost is finite, expected savings relative to IID are \(\sum_j a_j\,\mathbb E_\mu L_{[d]\setminus S_j}/\mu(G)\).

## Exact checks

`verify.py` computes delivery probabilities by an ordinary forward Markov recurrence over currently assembled states, remaining budget, and retained values. It separately computes the scalar convolution above. Across six constructed fixtures, the two calculations agree at all **478** accepted-atom/deadline pairs. Against complete IID, 255 comparisons are strict and 223 are ties. The separate invalid-gating counterexample is excluded from these counts. These are correlated deterministic checks of the equations, with no sampling uncertainty.

The first stress fixture has nonuniform marginals, overlapping cylinders with global weights summing to \(8/5\), active load at most one, and an uncovered failure requiring a full reset. Each accepted state has the rare third-module value with cost six. The three accepted objects cost 8, 22, and 16, respectively. All 168 accepted-atom/deadline comparisons through cost 55 satisfy dominance and 98 are strict. At cost 30 the success rates are about 0.394045 for partial and 0.354931 for full retry. For the particularly expensive hidden target \(101\) the probabilities are \(7523/364500\) and \(133/7290\), respectively. Exact probabilities for every target at that deadline are in `receipt.json`.

**A gate that reads the retained coordinate can lose hidden-correct mass.** For independent fair bits \(a,b\), let \(G=\{a=1\}\) and \(H=\{11\}\). On a failed draw, redraw only \(a\) if \(b=0\), and redraw everything if \(b=1\). With unit costs and deadline four, the forward program gives \(5/16\) for this policy versus \(3/8\) for full retry. Its eventual probability of \(H\) is \(1/3\). Starting at a fresh draw gives an immediate \(11\) with probability \(1/4\), a full retry with probability \(1/4\), and otherwise a permanent endpoint with \(b=0\). Full retry's eventual probability is \(1/2\).

## Lazy generation and the classical partial-rejection control

When \(\sum_j\lambda_j\le1\), an IID sampler can first preselect gate \(j\) with probability \(\lambda_j\). On that trial it generates \(S_j\) first and stops the trial as soon as that certificate holds. The remaining mixture arm and trials where the chosen gate fails to fire generate every module. Each failed trial has exactly the cost measure \(K\) and the accepted trial is fully generated. This gives exactly the same joint law of delivery time and accepted answer as the partial scheme. The construction also works for local weights with envelopes \(u_j\ge\sup w_j\) summing to at most one. Preselect using \(u_j\) and fire after reading the scope with probability \(w_j/u_j\). The audit directly implements coordinate-by-coordinate lazy generation and confirms equality for each accepted atom and deadline in a 144-pair fixed-weight fixture and a 36-pair variable-local-weight fixture.

The next controls use unit costs and a deadline of five. The lazy dynamic program can inspect any next coordinate, knows the full acceptance predicate, and may abandon the current trial. It has to produce one fully sampled accepted object. Allowing it to abandon even still-viable partial objects produced the same optimum in all three rows. General PRS uses Guo, Jerrum and Liu's Algorithms 5–6, including closure of the dependency boundary in the listed event order. [Primary paper](https://homepages.inf.ed.ac.uk/hguo/papers/PRS.pdf)

| Finite problem | Complete IID | Optimal lazy fresh trials | Weighted rule | General PRS |
| --- | ---: | ---: | ---: | ---: |
| Fair bits, mutually exclusive triangle | 1/4 | 3/8 | 7/16 | 7/16 |
| Ternary third coordinate, overlapping event list | 11/40 | 33/80 | 363/800 | 319/800 |
| Same ternary distribution and target, disjointized event list | 11/40 | 33/80 | 187/400 | 187/400 |

The binary triangle rejects \(ab=00\), \(bc=10\), or \(ca=11\). All three gates have weight one. Only \(011\) and \(100\) are good. The full weighted kernel and the classical extremal PRS kernel coincide. The ternary instance sets \(P(c=0,1,2)=(9/20,9/20,1/10)\) and adds bad event \(ac=02\), which overlaps \(ab=00\). The weights on \(ab=00\) and \(ac=02\) are \(3/4\) and \(1/4\), with unit weight on the other events. Subtracting the overlap from the new event leaves the single bad point \(abc=012\). All four resulting cylinders are mutually exclusive and can have unit weights. This elementary re-expression preserves the full target and pushes classical PRS above the original weighted rule. Improvement against a particular event encoding does not establish advantage over PRS with equivalent certificates.

## Applicability to paid model generation

The verified statement requires independent fixed-prompt module samples, scope-sound certificates, an unchanged full acceptance predicate, and additive charges for each module drawn. Fixed per-draw prompt/read costs may be included in the corresponding module costs. Any fixed per-assembled-attempt overhead shared by both schemes can also be coupled since their number of attempts agrees. Actual parsing, certificate discovery, checking, state serialization, cache initialization, model calls, and verifier retries must be included wherever they incur additional cost. Extra treatment-only work can reverse a tight deadline comparison. Shared caches, batching, and context-dependent generation can make wall time nonadditive. A generated program method may read sibling methods at execution time and would then require a certificate scope that includes every relevant sibling. No measurements of native decoder costs or real-case effect sizes are provided by these constructed fixtures.

## Reproduction

From the directory holding `validation_agent`, run the following with Python 3.10 or later. An empty `cmp` output and exit status zero establish bit-for-bit identity with the stored receipt.

```sh
python3 validation_agent/weighted_resampling/verify.py | cmp - validation_agent/weighted_resampling/receipt.json
```

To print the full exact fractions and hashes, run `python3 validation_agent/weighted_resampling/verify.py`. All dependencies are in the Python standard library.
