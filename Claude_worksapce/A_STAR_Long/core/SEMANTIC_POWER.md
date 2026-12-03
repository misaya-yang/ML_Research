# A*: Black-box temperature should act on the decision, not its spelling

## A specific defect rather than another sampler

Let X be a raw completion/response, A=g(X) the externally observable decision (next complete word, normalized final answer, canonical tool request). With a fixed input distribution, let p_a = P(A=a). There are two distinct interventions:
- **Raw-power then group**: Q_raw(A=a) ∝ Σ_{x:g(x)=a} p(x)^α.
- **Group then power**: Q_act(A=a) ∝ p_a^α, keeping possible concrete responses within a unchanged.

The first is the second multiplied, before normalization, by
\[
h_a=\sum_{x:g(x)=a}P(X=x\mid A=a)^\alpha
=\exp\big((1-\alpha)H_\alpha(X\mid A=a)\big).
\]
Thus the dominant action can flip even if its original mass is greater. With p_a=0.6, single spelling for other action B, and 8 equiprobable spellings for A, at α=2.75 A goes from 75.31% under group-then-power to 7.42% under raw-power (verify exact numeric in code). Varying the refinement of A without changing its value lets the penalty go to zero. This is not finite Monte Carlo error or just a choice of temperature. It is a **different target**. Tokenwise and global sequence-power are also different; do not substitute one for the other.

### Exact output of the original raw object, no extra model calls

Feed any eventual-exact action-power sampler the keys g(X_i), keeping the first original X for every key (or any choice of observed index that uses only the key trace and independent randomness). Given the complete key trace and those coin tosses, the original X at that index still has law P(X|A), because stopping and index choice never inspect within-key marks. If the key sampler sees the selected key before emitting it, the output therefore has exact raw law
\[
Q_*(x)=\frac{p(x)\,p_{g(x)}^{\alpha-1}}{\sum_a p_a^\alpha}.
\]
This preserves the original conditional variability. It is not just returning a class identifier. Exact noninteger action sampler complexity is inherited for the action marginal (fixed α>1; finite expected cost iff Z_(α−1)/Z_α is finite under the established theorem); retain/account for memory and parsing. Invalid or truncated output is a declared category or a separately charged rejection contract. Do not silently discard it.

The primitive solves a well-defined target. It does NOT make stochastic powering better than majority vote or a calibrated decision rule when a user just wants a correct answer. Guard against that with both experiments.

### Why semantic granularity cannot be implicit

Suppose a family of distribution transforms commutes with every deterministic many-to-one map, including merging, relabeling and projection to two categories. Let f(u) be its transformed probability for a named binary event of mass u. Collapsing to a binary event makes every transformed event of mass u equal f(u). Using a three-way partition of masses u, v, 1-u-v gives f(u+v)=f(u)+f(v); f is nonnegative and f(1)=1, hence f(u)=u. Only identity respects *all* coarse-grainings. So "just apply temperature at an arbitrary representation level" cannot be an invariant nontrivial operation; the contract has to say at which level.

This is a short algebraic result, not a first-in-literature claim. Finite-alphabet factories, semantic entropy, minimum Bayes risk/majority, and marginal temperature are relevant comparisons. The research claim needs the actual CALM / finished-answer observable loss and evidence that changing granularity fixes it.

## Reviewer-facing gates

1. On the same frozen prompts/transcripts compare raw-vs-action powered **reference** distributions, report predeclared ranking/abstention flips and gold-directed net changes. Stemming or semantic grouping is not tuned on held-out errors.
2. Prove practical incremental value with T=1, action plurality/empirical power, and strong equal-work approximate labels; exact action sampler is primary only for a declared probability/coverage contract not already satisfied cheaply. For plain accuracy, changing target can matter while exact sampling can still be unnecessary.
3. Separate exact eventual sample fidelity, output quality, and hard-deadline policy. A completed-only stream cannot serve as an exact reference. Use full frozen bank where the estimand is empirical, or finish prespecified exact streams irrespective of early winners for live-law references.
4. If real coarsening changes no stable decisions beyond random split/test noise, close this application. If it flips decisions but no better quality or controllability, publish a bounded diagnostic or keep the theory clean rather than claiming an application win. That is distinct from the old timing/PoE/temperature sweep.

### Closest disclosed prior

[Stanford NLP's original semantic-temperature note](https://www-nlp.stanford.edu/blog/maximum-likelihood-decoding-with-rnns-the-good-the-bad-and-the-ugly/) explicitly gives the same category-temperature distribution, including a temperature of one within the class, with probability access. That kills novelty of the target and generic grouping idea, not the black-box sample complexity, the no-extra-draw record lift, or matched practical evidence. Those require separate prior-work checks. If empirical action-count baselines already do the job, this lane will not be packaged as a new application method.
