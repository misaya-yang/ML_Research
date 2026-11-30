# Reusing independently generated modules after a certified failure

An exact coupling makes the eventual outputs of the recycling procedure and full independent retries identical, with the former using weakly less realized total module-generation cost. The cost can depend on the generated text, including its length. The construction belongs to the established field of exact randomness recycling and partial rejection. Its originality and its advantage over strong methods on a language-model task remain open. The tests here use finite probability models. The ClassEval check establishes data availability.

## Interface

Let $I$ index finitely many modules. An atom $X_i\sim\mu_i$ carries its nonnegative measurable cost $\ell_i(X_i)$. Fix the problem, model, decoding parameters, module prompts, assembly and visible checker before the run. A fresh proposal has law $\mu=\bigotimes_{i\in I}\mu_i$, and each new call uses independent randomness. An atom can be a whole autoregressive completion, including generated token count and any per-call random metadata. Text and cost may be arbitrarily dependent within an atom. If one generated module affects another prompt, the joint proposal requires a different argument. Slicing a single autoregressive transcript does not give independence.

Let $G$ be the measurable set accepted by the visible checker, with $p=\mu(G)>0$. A hidden measurable $H\subseteq G$ can measure stronger correctness. The algorithm stops at its first visible acceptance and never uses $H$.

For each of finitely many certificates $j$, fix $S_j\subseteq I$ and a bad cylinder $C_j=\{x:x_{S_j}\in D_j\}\subseteq G^c$. Thus every completion of a certified restriction fails. Certificates may leave failures unexplained. Choose constants $\lambda_j\ge0$ such that for every supported $x$,

$$
\sum_j\lambda_j{\bf1}_{C_j}(x)\le1 .
$$

Execution needs a valid packing, without requiring exact event masses. The catalogue and weights are fixed for the run. An independent pilot may select them. Conditional on that pilot the following theorem applies to fresh subsequent draws. Any comparison using a pilot must charge it, and retaining modules seen during it needs a different proof.

Draw all modules. Return $x$ if it belongs to $G$. Otherwise select one mark. A local mark $j$ has probability $q_j(x)=\lambda_j{\bf1}_{C_j}(x)$ and replaces just $S_j$ by fresh independent calls. Global mark $0$ has probability $q_0(x)={\bf1}_{G^c}(x)-\sum_jq_j(x)$ and replaces every coordinate. Repeat. The selection procedure assigns each active event its prescribed probability even when several are active. Disjoint intervals of the corresponding lengths under one uniform random draw implement this choice. The comparator generates full independent proposals until first acceptance with the identical per-module law.

## Theorem on realized cost and output

Write $(W_R,Y_R)$ and $(W_F,Y_F)$ for total additive generation cost and delivered object under recycling and full independent retries, respectively. There exists a coupling with $Y_R=Y_F$ and $W_R\le W_F$ almost surely. Each output law is $\mu(\,\cdot\mid G)$, and each number of checked states, counting success, has the geometric law with parameter $p$. For every fixed $T\ge0$ and measurable $H\subseteq G$,

$$
\Pr(W_R\le T,\ Y_R\in H)\ \ge\ \Pr(W_F\le T,\ Y_F\in H).
$$

The terminal cost and object can be dependent. The deadline truncates the same underlying policy, which does not change its choices on observing time or remaining budget. Nonnegative costs make its successful deliveries exactly those of the full run with $W\le T$.

For $c_i=\mathbb E_{\mu_i}\ell_i<\infty$,

$$
\mathbb E W_F=\frac{\sum_i c_i}{p},\qquad
\mathbb E(W_F-W_R)=
\frac{1}{p}\sum_j\lambda_j\mu(C_j)\sum_{i\notin S_j}c_i .
$$

The expected saving is positive exactly when some positive-mass local mark has a complement of positive mean cost. A particular $H,T$ can have equality. Given event masses and mean module costs, maximizing the displayed linear objective under pointwise feasibility optimizes *mean spend within the stated family*. A different deadline or a larger class of exact samplers can have a different optimum.

### Proof

For each coordinate prepare an independent infinite stack of atoms with law $\mu_i$. The state uses the current top on each stack. Local marks pop the indicated stacks. A global mark pops all stacks. Accepting consumes every top and stops.

Suppose conditional on the previously recorded sequence of failure marks the current law is $\mu$. On a local mark $j$ of positive probability, the pre-update law is $\mu(\,\cdot\mid C_j)$ because its mark likelihood is constant on $C_j$. Its complementary coordinates have their original joint marginal, independently of the values in $S_j$. Replacing $S_j$ restores $\mu$. A full refresh restores $\mu$ directly. Induction gives the same pre-check law at every reached iteration conditional on prior marks. Thus each conditional chance of acceptance is $p$ and the eventual output law is $\mu(\,\cdot\mid G)$. The statement conditions on mark history. Revealed complete proposals and their elapsed costs usually contain more information.

For the stronger joint assertion, fix any finite mark sequence $k_1,\ldots,k_n$ ending in acceptance $*$. Earlier marks are local or global. Set $A_j=S_j$ and $f_j(u)=\lambda_j{\bf1}_{D_j}(u)$ for a local mark. Set $A_0=I$, $f_0=q_0$, $A_*=I$ and $f_*={\bf1}_G$. Let $u_t$ denote the values of the **old** state on $A_{k_t}$ that are consumed by the mark. For a fixed mark sequence, every generated atom appears in exactly one $u_t$. A retained top is ultimately replaced or accepted. On every stack the appearances preserve generation order, giving a bijective relabeling between the generated stack segments and the arrays of consumed values.

The unnormalized joint law of this mark sequence and these arrays is

$$
\prod_{t=1}^{n} f_{k_t}(u_t)\,\mu_{A_{k_t}}(du_t),
\qquad \mu_A=\bigotimes_{i\in A}\mu_i .
$$

Indeed, start from the independent stack measures and multiply each step's conditional mark probability. Each local mark uses only the values it consumes. Global and terminal marks consume the complete state on which their probabilities depend. The independent uniforms used to select marks have already been integrated out.

Now decorate ordinary independent full rows with identical mark probabilities without changing whether a row is rejected. Delete the complementary coordinates of every locally marked rejected row. The mark likelihood is independent of these complementary coordinates, whose integration gives precisely the same displayed law. Conversely, complete the consumed transcript by drawing its deleted complements independently from their original marginals. This realizes a valid marked full-rejection history with an identical terminal object. Recycling paid for exactly the consumed atoms, including the final row. Full rejection also paid for every deleted atom. Each additional realized cost is nonnegative. Summing over the countable finite terminating mark sequences proves the coupling and hence the deadline statement. Infinite runs have probability zero by geometric termination. The coupling is a construction on completed histories. It does not identify the two algorithms' previously exposed whole proposals at each forward iteration.

Finally, row $t$ of full rejection is reached with probability $(1-p)^{t-1}$. Its expected total generation cost, conditional on being reached, is $\sum_i c_i$. Its expected deleted cost is $\sum_j\lambda_j\mu(C_j)\sum_{i\notin S_j}c_i$ by independence between each local mark and its complementary coordinates. Summing the two geometric series proves the expressions for means.

### Local mark probabilities and variable charges

The same proof covers any pre-fixed measurable $q_j(x)=h_j(x_{S_j})$ supported on a sound bad restriction with $\sum_jq_j(x)\le{\bf1}_{G^c}(x)$. Replace $f_j$ by $h_j$ and $\lambda_j\mu(C_j)$ by $\mathbb E q_j$. This permits a fixed verifier to name individual failing transcripts online. Its ex ante rule for reporting a particular transcript must give that transcript the same mark probability for *every completion* of its scope. Fixing the program that computes an arbitrary first failure is insufficient if it inspected other modules before choosing the reported scope. If, under a mark, the retained complement must have its original joint law independently of the discarded values, local dependence of the mark probability is also necessary up to null sets. Relative to $\mu_S(ds)\mu_{\bar S}(dz)$ the marked measure has density proportional to $q_j(s,z)$. The required factorization forces this density to depend only on $s$. Restoring just a marginal after discarding $s$ is a weaker condition. The result does not justify arbitrary adaptation to an observed complete failure, to overhead, or to past elapsed time.

Per-module prompt/prefill, generated tokens and per-call fees can be included when their realized charge adds across issued calls. A common per-mark cost can be added on both sides because their mark transcripts coincide. So can a common charge measurable on the consumed arrays. Proof generation, test execution, computation of weights, solver time, cache reuse, scheduling and parallel wall time require explicit accounting whenever they differ. If treatment incurs an additional constant $d$ per checked state and the comparator does not, the expected advantage requires the expected deleted cost per reached row to exceed $d$. A mean saving does not suffice for a deadline guarantee with unmatched overhead.

For nonnegative integer generation costs put $L_A(x)=\sum_{i\in A}\ell_i(x_i)$. For $0<z<1$ the failure and success transforms are

$$
F(z)=\mathbb E_\mu\!\left[q_0(X)z^{L_I(X)}
             +\sum_j q_j(X) z^{L_{S_j}(X)}\right],\qquad
B_H(z)=\mathbb E_\mu[{\bf1}_H(X)z^{L_I(X)}].
$$

The factorized transcript law gives $\mathbb E[{\bf1}_{Y_R\in H}z^{W_R}]=B_H(z)/(1-F(z))$ by summing over the number of failures. The accompanying checks independently compare this renewal computation against forward state evolution.

## Two binary counterexamples

**Choosing among active cores can bias the output.** Take independent fair bits and accept $10$ or $11$. Certificate 1 is $x_1=0$ with scope $\{1\}$, and certificate 2 is $x=00$ with scope $\{1,2\}$. Choose uniformly among the active certificates and redraw the selected scope. Starting at $01$ can never deliver $10$. From $00$ let $u$ be the probability of returning $10$. The two equally likely updates imply $u=(u+1)/4+(u+1)/8$, hence $u=3/5$. From a fresh initial draw the terminal probabilities of $10,11$ are $2/5,3/5$ respectively instead of $1/2,1/2$. The probability of choosing certificate 1 depends on the retained second coordinate. One bit cannot offer both a rejected state and two acceptable endpoints, so two binary coordinates are minimal. The three-bit fixture in the check removes the redundancy of the nested certificates and still shows bias.

**Conditioning on a particular observed failing proposal changes the comparison.** Keep $G=\{10,11\}$ and use only $x_1=0$ with weight one, which satisfies the theorem. Fix the first observed failure to $00$ and let $H=\{11\}$. Local redraws keep the second bit zero forever and can never deliver $H$ on this conditional history. A fresh full retry has probability $1/4$ of delivering $H$ in the next two unit-cost module calls. Start-of-run domination for every hidden $H$ does not imply improvement for every known failure.

## Strong same-information controls

If $\sum_j\lambda_j\le1$, choose an index before generating a row, giving $j$ probability $\lambda_j$ and assigning the remaining mass to no index. When $j$ is chosen, generate $S_j$ first and reject immediately on $C_j$. Otherwise complete the row and use the visible checker. A local failed row has the same scoped atoms and probability as above, a full failed row has likelihood $q_0$, and a terminal row has likelihood $\mathbf{1}_G$. Consequently the conventional lazy generator has exactly the same joint distribution of output and additive generation cost as recycling. Even total weight greater than one is insufficient by itself to establish a gain over lazy evaluation. For mutually exclusive failure leaves of a single test tree, first choose that test and instantiate methods only when called. With test-level weights summing to at most one this reproduces the corresponding marked law even when total weight over individual leaves exceeds one.

Ordinary partial rejection can be much cheaper. With $n$ independent fair bits suppose all must equal one. Each bad cylinder fixes one bit to zero. All are jointly compatible, forcing $\sum_j\lambda_j\le1$. The formula gives at least $(n+1)2^{n-1}$ expected module calls for the weighted kernel. Repeatedly redrawing each failing bit until it passes costs $2n$ in expectation, including the initial draws. This is exact classical extremal partial rejection. A comparison should account for semantically equivalent bad-event representations. A separation against one event syntax or order can disappear after simplification.

A feasible fractional packing need not correspond to one ex ante choice among mutually incompatible event collections. This observation concerns feasible kernels only. Predicate checking, visibility of the tests, adaptive lazy generation, ordinary partial rejection, normal repair and search over paid component libraries all matter. No real task here establishes superiority over those controls.

## ClassEval source audit and a sound test interface

At the pinned FudanSELab/ClassEval revision, the public DeepSeekCoder 6.7B Instruct compositional file contains 100 classes and 410 method slots. Every class has five raw strings per method in a nested raw_output[replicate][method] array, totaling 2,050 recorded strings, and five assembled predictions. The method counts are 12 classes of size 2, 27 of size 3, 27 of size 4, 18 of size 5, 9 of size 6, 5 of size 7, 1 of size 8 and 1 of size 10. The archive also includes reference solutions and test text. Fields intended for scoring must be withheld from selection, with visible and hidden checks distinguished. The official procedure gives each method call a fixed class constructor, peer signatures and the requested method description. No earlier generated bodies enter compositional prompts. For a class with $m$ slots, drawing one independent index for each slot from its five archived strings defines an empirical product distribution. The archive does not provide per-call random tapes, token IDs, actual generated-token counts, timing or billing. Its DeepSeek path decodes full input plus output with special tokens skipped, so raw character count is not a generated-token bill. The archive validates finite-support recombination and permits cost estimates from re-tokenization. It cannot measure fresh-model inference or recover exact live charges. The pinned files, object hashes and shape assertions are in the accompanying source receipt. [Official project](https://github.com/FudanSELab/ClassEval) · [Generation code](https://github.com/FudanSELab/ClassEval/blob/eaeac44d0d5dcd8a95feec50726d66fedc73a98f/generation/inference_pipeline.py#L263-L291) · [Sample archive](https://github.com/FudanSELab/ClassEval/blob/eaeac44d0d5dcd8a95feec50726d66fedc73a98f/output/model_output_v1.0.0/deepseek-coder-6.7b-instruct_method_C_t0.2.json)

A sufficient automatic certificate interface is deterministic execution with opaque candidate slots. Fix a trusted class shell, constructor, runner, source extraction, test input and deterministic environment. Make the only permissible operation revealing a method slot's contents a tracked read of that slot. For a visible failing test, leave exactly a set $S$ of slots instantiated and replace the others by opaque values that abort certification on any observation. A replay certifies a bad cylinder if it reaches the same test failure before observing an opaque slot. Proof is by induction on interpreter transitions. Each step sees identical prior state and identical values for the slots it observes, so every completion takes the same transitions through the witnessed failure. The restriction can specify exact method bodies. Widening it to equivalent behavior requires a verified simulation covering prestate, writes, return values and exceptions for every reached call.

The access discipline must include class loading and reflection. Python decorators and default expressions can execute at class creation. Introspection, dynamic name binding, mutation, globals, ambient I/O, nondeterministic tests and timeout failures can reveal or depend on extra slots. An implementation needs either an admitted candidate language and assembly with inert unobserved bodies, a proved dependency closure including these effects, or abstention from certifying that failure. A list of called method names and authored dependency metadata are insufficient. On a finite candidate library one can alternatively verify *every* completion of a partial assignment. That certificate is sound over the enumerated library. Generalizing to unseen bodies requires a semantic proof.

If certificates are named by test and trace, a selected test can lazily reveal the same closure. Across multiple tests, a policy choosing the first failing test can have inspected extra slots. Such reads generally belong to the certificate scope unless the actual selection probabilities satisfy the local-dependence argument. An independently paid pilot can freeze a catalogue and valid weights before a fresh run. A deterministic reporting policy can instead define valid, locally gated events from the outset. A comparison of pilot-derived repair with an uninformed baseline would confound new evidence with its use.

A model-based comparison needs the same independently prompted modules, visible tests and already paid candidates at each policy's decision point plus a separately scored target. Full retries, adaptive lazy test evaluation, multiple partial-rejection representations, and ordinary finite-library test-guided search or CEGIS are real comparators. Exhaustive recombination of already-paid method candidates is a particularly strong control. It can explore all combinations without additional generation, with solver and test CPU separately recorded. No ClassEval program was executed, no held-out correctness was scored, and no fresh inference was performed in this source audit. We have no empirical overlap coverage or advantage against these controls.

## Exact checks and prior work

The standard-library check enumerates 86 two-coordinate weighted fixtures and one three-coordinate overlapping fixture, including nonuniform module laws and value-dependent costs. For every checked terminal object and time through each horizon it equates a forward distribution over physical states and costs with the erased-row renewal law. It checks 2,749 cumulative fixed-deadline inequalities for individual endpoints, solves independent rational absorbing chains for eventual probabilities and expected costs, and reproduces the two-bit scope-selection bias and an irredundant three-bit version. In the three-bit fixture the five accepted objects have probabilities $(1/6,7/36,2/9,7/36,2/9)$ under uniform active-core selection and $1/5$ each under the specified half-weight kernel. The variable-cost expectations are $64/5$ for full rejection and $117/10$ for recycling. These finite cases check the theorem implementation. Independently written checks are under validation_agent/weighted_resampling in the parent project.

Fill and Huber introduced the randomness recycler and its descriptor-history conditional invariant. The mark-history invariant above is an instance of that methodology. Harvey and Vondrák's resampling oracle condition R1 maps an input from $\mu(\cdot\mid E)$ back to $\mu$. Replacing the independent variables read by a bad cylinder gives an immediate example. Guo, Jerrum and Liu explicitly developed exact partial rejection for products conditioned on avoiding bad events, including the extremal method and a general method that expands resampling sets. These works establish the basic operation and exactness paradigm. The consumed-history coupling in this note treats realized additive variable costs and joint deadline delivery to an arbitrary hidden subset, followed by linear optimization over a stated family of gates. Priority of those refinements and superiority on real problems have not been established. [Fill and Huber, FOCS 2000](https://arxiv.org/abs/math/0009242) · [Fill and Huber, descriptor equation (1)](https://www1.cmc.edu/pages/faculty/MHuber/Research/papers/huber2001c.pdf) · [Harvey and Vondrák, Definition II.1](https://theory.stanford.edu/~jvondrak/data/LLL-resampling.pdf) · [Guo, Jerrum and Liu, JACM 2019](https://doi.org/10.1145/3310131)

Semantic feasibility checking in generated programs and conditioned redecoding already have direct precedents. ChopChop verifies realizability of semantic constraints on partial programs. DCCD conditions a constrained decoder on an unrestricted draft. The theorem above assumes independently resampleable whole modules. Its guarantee does not extend to arbitrary left-to-right completions. [ChopChop, POPL 2026](https://doi.org/10.1145/3776708) · [Draft-Conditioned Constrained Decoding, ICML 2026](https://proceedings.mlr.press/v306/reddy26a.html)
