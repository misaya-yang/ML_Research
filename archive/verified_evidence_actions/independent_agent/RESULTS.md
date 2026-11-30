# Frozen Sokoban plans contain verifiable evidence starting at the first unexecuted action

The measured effect is in the ordering of failed answers. The unexecuted tail of an already-paid action sequence can specify a valid route from a previously unknown state to the correct goal. A short exact connection from the actual start turned four failed answers on three boards into complete plans. At the common 50 ms allowance a strong conventional solver given the same paid prefix solved all four as well. The result supports the existence of reusable evidence. This archive does not establish incremental fixed-budget success for the proposed planner.

## Data and outcome contract

We used all eight published model runs on each of the twenty boards in [the authors' repository](https://github.com/priori-labs/sokoban-eval-toolkit/tree/34cf1bdb1009db02769a794b766dc2111ce6fad6/data/eval-results). The archive records the input and output token counts, model ID, moves, stopped step, success and time. Local raw subsets retain exactly those fields and their Git blob identifiers. We regenerated the original 160/160 success flags and stopped-step counts from the published board and verifier rules. Nineteen plans succeeded initially, 141 failed, and 50 of the failed attempts had empty move lists. An invalid move stops execution, and reaching a goal at any intermediate move succeeds. All ten custom multicolor boards additionally prohibit a moved box from becoming adjacent to another of its color. The ten Microban boards use ordinary Sokoban rules.

Every compared post-failure arm receives the same board and full archived attempt. Its timer starts before goal enumeration, reverse distances, reachability checks, any shuffle, bridge search and final replay. Reported time is local process CPU. Source extraction and parsing of the common input, the warm Python interpreter and shared imported libraries are outside that per-instance timer. The former generation cost is identical for each matched row. One historical call had no model-usage metadata despite a zero exported token count, so the 160-row reported token aggregates are descriptive. The fixed archive contains one attempt per model and board. The analysis uses no fresh model completions, new prefill, paid APIs, retry distribution or independent held-out model evaluation.

## Checked tail evidence

Define the goal (G) by the benchmark checker. For a word (w_j\cdots w_T), compute its exact preimage by stepping backward through the word starting from every admissible goal color assignment and terminal player cell. A reversed walk leaves the boxes fixed. Reversing a push moves the box in front of the player back onto the player's current square and reconstructs the former standing position. The original forward legality constraints must hold. Any retained pair of state and suffix therefore supplies an executable continuation. A connecting walk may move the player inside its reachable component without moving boxes. Neither the goal nor its preimages use reference solutions.

For the census we used only actions beginning at the original checker’s first unexecuted action, a maximum tail of 32 actions and a work cap of 100,000 predecessor-state operations per word. We measured the greatest *lower bound* on pushes from any retained state to its goal. The bound is the best color-preserving assignment of boxes to legal goal cells, with costs from backward one-box push distances on an otherwise empty board. All high-water witnesses and original outcomes were replayed. A positive lower bound can belong to a state unreachable from the given start. Requiring a color-preserving assignment of independently possible geometric push paths from the actual initial boxes preserves all sixteen cases with lower bound at least four.

| Minimum number of future pushes certified | Natural tail, failed rows | Natural tail, different boards | One fixed action shuffle, failed rows | Shuffled boards |
| --- | ---: | ---: | ---: | ---: |
| 1 | 73 | 20 | 72 | 19 |
| 2 | 42 | 16 | 33 | 16 |
| 3 | 25 | 13 | 11 | 8 |
| 4 | 16 | 10 | 1 | 1 |
| 6 | 7 | 5 | 0 | 0 |

We reran 63 fixed randomizations per type, scoring the same failed rows on the same boards. The equal-board mean of the maximum push lower bound was 1.249 for the natural sequence. Global shuffling averaged 0.77, shuffling whole constant-direction runs averaged 0.82, and cyclic rotation averaged 0.80. None of the 63 replicates for any type reached the natural statistic. The number of failed rows with a bound of four or more had respective maxima of 6, 10 and 10 across the replicates, versus 16 in the observed order. These comparisons condition on these specific words and boards. Word selection and thresholds remain exploratory. Files `receipts/regression_census.json`, `receipts/start_compatible_census.json`, and `receipts/ordering_controls.json` record the witnesses and complete summarized randomizations.

## Delivering the original task

The ordinary forward control uses a quotient over freely reachable player cells, exact simulator legality, backward one-box distances, color-respecting minimum-cost goal assignment, and a weighted A* queue. Its stronger prefix version includes all distinct layouts legally reached by the paid native attempt as free initial search states, retaining a matching action prefix as a witness. Goal regression supplies alternative terminal states for the remaining search. We tested detection upon contact, direct multi-goal targeting, and an exact connector. Ordinary backward push BFS and shuffled original tails used the same search interfaces and shared the per-row computation allowance.

| Post-failure action, 50 ms CPU per row | Correct out of 141, majority of 3 runs |
| --- | ---: |
| Color-aware forward planner from fresh root | 85 |
| Same planner seeded by verified prefixes | 89 |
| Prefix planner with exact natural-tail endpoints checked on contact | 89 |
| Same contact check with shuffled tail | 89 |
| Same contact check with ordinary backward push BFS | 89 |
| Forward priority directed to an admissible-distance-selected true endpoint | 85 |
| Identical priority with shuffled tail | 87 |
| Identical priority with ordinary backward BFS | 80 |
| Exact one-box bridge from prefix to verified natural tail, followed by prefix-planner fallback | 89 |
| Same bridge with shuffled tail | 89 |
| Same bridge with ordinary backward BFS | 85 |

The targeted arm lost four previously solved rows and gained zero relative to the matched prefix control. Its matching lower bound cannot certify that the other boxes and player can realize the projected route. For the exact connector we require every box but at most one to occupy the same cell and preserve its color at both bridge endpoints. Keep these shared boxes fixed and perform a one-box push search, including the exact player component. Success constructs the full action string. For an (n)-cell floor the bridge's full primitive state space is at most (n^2) for a fixed start and movable box. If a bridge exists within this family, an unbounded exhaustive traversal will find it. The experiments allocate one quarter of the total CPU to certificate setup and bridge work and check the original terminal condition again.

| Original failed attempt | Real suffix preserved | New pushes in exact connector | Median connector-arm CPU | Median prefix-only CPU |
| --- | ---: | ---: | ---: | ---: |
| GPT-5.2, Microban #6 | 25 actions | 4 | 0.98 ms | 1.55 ms |
| Grok 4.1 Fast, Microban #5 | 31 | 0 | 1.05 ms | 1.52 ms |
| Grok 4.1 Fast, Microban #6 | 25 | 4 | 0.82 ms | 1.45 ms |
| GPT-5.2, Row Order 1 | 11 | 1 | 0.83 ms | 1.55 ms |

The shuffled-tail exact connector itself solved zero cases. The ordinary backward BFS supplied 47 direct connectors, mainly on small boards, and reduced overall 50 ms success through overhead. All four real bridges produced verified complete original solutions, with zero paired gains or harms at 50 ms versus prefix-only search. The earlier zero-push arbitrary walk patch produced three direct repairs at both 50 and 250 ms, of which a one-character edit alone already repaired two. Discarding a superseded 49-action prefix sufficed for the third. Repeated CPU measures near a deadline vary, so the table uses majority of three completed verifications. Raw per-row timers and plans are in `receipts/exact50.json`, `receipts/targeted50.json`, and `receipts/strict_colour50.json`.

The unconditional comparison is much less favorable. The ordinary unseeded planner solved 19 of 20 boards in two CPU seconds each. The single remaining board, Conclave, also timed out after a 12.363 s budget. The historical model call had a median elapsed time of 278.50 seconds and a median logged output of 21,355 tokens. These are different resources and machines. We made no token-to-host-CPU conversion. An independent hash-selected eight boards from DeepMind’s Boxoban hard split were all solved by the same ordinary planner in 1.5–22.4 milliseconds. No native model generation was used or needed on those boards. The authors' hard split targets weaknesses of a trained reactive policy and does not impose a lower bound on search runtime. [Official Boxoban data](https://github.com/google-deepmind/boxoban-levels) and [selection procedure](https://proceedings.mlr.press/v97/guez19a/guez19a-supp.pdf).

## Novelty boundary

The closest planning formulations are concrete. Komenda and colleagues already search for a new prefix that meets a retained suffix, including the original goal as an alternative. Their Back-on-Track definition and Algorithm 2 assume a previously valid plan which is disrupted by an execution event. Here the supplied word already fails globally, so inverse transitions from the actual goal establish which suffix entries would be valid. Shoham and Elidan train a backward agent that produces trajectories and use distance to those trajectories plus box-order features for the forward agent, reaching 88/90 XSokoban levels versus 60 without those features. The present intervention extracts exact endpoints from a paid failed forward word with no backward model inference. Neither backward guidance nor multi-goal search is introduced by this experiment. [Komenda et al., §3.1](https://www.aronde.net/uploads/tx_pubdb/maplan-repair-jnca2012-rev1.pdf) and [Shoham and Elidan, 2021](https://cdn.aaai.org/ojs/18580/18580-77-22099-1-2-20210721.pdf).

Plan-and-Patch preserves prefix and suffix during generative infilling. Its Natural Plan headline 53.7% versus 27.0% uses 2,661 constructed blanks retained after validating reference restoration and rejecting a nonsense control. Its interactive ALFWorld and TextCraft settings also include naturally failed planner output and execution-history-based selection. The absence of a new model call and the exact entry witnesses distinguish the present tests from infilling. Both methods use ideas with prior history. [Kumar et al., §4.2 and Appendix A.3.3](https://arxiv.org/html/2610.10786v1).

The central optimization-certificate proposal has a similar boundary. On the feasible domain the equality (U-f(x)=\sum_i d_i(x)) makes the slack budget identical to the original objective cutoff. For linear duals the cumulative constraint is a conventional dual proof constraint, including SCIP’s published formulation, and individual-variable pruning is reduced-cost fixing. For nonlinear finite factors, an exact extended formulation with local tables (y_i=d_i(x_{S_i})) and one sum has the same projected feasible set. Local branching instead restricts distance to the incumbent and may discard far improvements. With two Boolean variables, (f=x_1+x_2) and incumbent 00, the threshold keeps 11 while a unit Hamming ball excludes it. A claim about extracting and exploiting a representation must give the conventional comparison the very same evidence. [SCIP dual proof, eq. 13](https://link.springer.com/article/10.1007/s12532-021-00202-0) and [Feng et al., Lagrangian underestimate cuts](https://doi.org/10.1016/j.cor.2026.107715).
