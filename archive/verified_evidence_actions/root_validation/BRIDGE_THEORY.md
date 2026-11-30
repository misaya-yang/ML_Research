# Verified suffix contracts and exact local bridges

This describes the executable action tested in this research continuation. Soundness and restricted completeness are proved below. No claim of novel general program logic, plan repair, or bidirectional search is made.

## Contract

Let a finite deterministic task have states S, actions A, a partial transition T, start s0 and goal predicate G. T-star is defined only when every intermediate action is legal. A failed proposed action word w has a maximal executable prefix p. Its verified state is s = T-star(s0,p). An arbitrary remaining suffix v is not assumed to work from s.

Regress v from the actual task goal. Retain any explicitly checked state b for which T-star(b,v) is defined and satisfies G. A sound under-approximation of this preimage is enough; neither complete backward enumeration nor an optimal suffix is required. Save b and v together. A connector u is accepted only after every transition from s is checked and its endpoint equals b, or after an exact legal zero-push walk reaches b's player position without changing the box layout. Deliver p followed by u followed by v, rechecked from s0.

### Proposition 1: sound delivery

If T-star(s0,p)=s, T-star(s,u)=b, and T-star(b,v) belongs to G, all three defined, then T-star(s0,puv) belongs to G.

**Proof.** Inducting on the length of a word gives associativity of defined finite transition composition: T-star(x,ab)=T-star(T-star(x,a),b). Apply it first to p and u, and then to pu and v. The legality hypotheses ensure no undefined intermediate transition occurs. The terminal goal follows from the third hypothesis. A task that accepts at its first goal can stop even earlier. No original complete model proposal needs to be correct. QED.

### Proposition 2: restricted one-box bridge is decidable in quadratic state count

Fix two box layouts with equal color counts. Suppose their placements differ in at most one box of the same color. Keep every shared box fixed. If the floor contains n cells, the bridge state is the position of the player and, when present, the position of that one movable box. There are at most n(n-1) primitive states. With four directions each state has at most four candidate transitions. Exhaustive graph traversal with the exact original legality rule and a visited set terminates and finds a connector if and only if one exists in this restricted family. With no movable box this reduces to ordinary reachability of at most n player cells.

**Proof.** An executable restricted bridge visits only these states. Breadth-first traversal enumerates every reachable one by induction on path length, and predecessor pointers reconstruct an actual legal word. The converse follows from checking each generated transition. The fixed-box and color conditions ensure the reconstructed bridge is also legal in the original task. QED.

The implementation groups player positions reachable without pushing, which is a quotient of this finite state graph. Every quotient transition retains the actual zero-push walking word. Quotienting therefore preserves bridge existence. The quadratic statement concerns a fixed pair of layouts and a fixed movable box; enumerating many prefixes or many regressed endpoints has additional, measured cost. It does not claim that full Sokoban is quadratic.

## What these propositions do not establish

**A goal-reachable state need not be start-reachable.** Let S={s0,d,b,g}, G={g}, with only s0→d and b→g available. The latter action is a perfect suffix certificate. There is no connector from either actual prefix state s0 or d to b. Regressing an impeccable suffix cannot create the missing edge.

**Failure of the restricted connector is not global impossibility.** In the two-bit state space, start (0,0), goal (1,1), with legal actions that set either bit, a two-action solution exists. A connector restricted to changing at most one coordinate rejects this pair. Likewise fixing shared boxes can exclude an original-task solution that must temporarily move one of them.

**An optimistic distance is insufficient.** A minimum assignment using independent one-box distances ignores other boxes and joint player access. It is a lower bound, not a connector or a feasibility witness. Using it to steer the 50 ms search lost four previously solvable archived rows in this run.

**No new model tokens does not mean zero cost.** Regression, choosing goals, bridge search and final validation consume time. Replacing part of a successful baseline's deadline with this work may lose a solution. A universal no-loss claim would require an explicit coupling and a verified amount of genuinely removable baseline work, or an externally supplied resource budget; it does not follow from the three soundness hypotheses.

## Empirical contract

The actual experiment charges setup and final replay to each 50 ms post-failure CPU allowance. All arms receive the same full archived action word. The exact bridge creates four complete solutions on three boards, retaining a real original suffix. The matched prefix-seeded conventional solver solves those same rows within the allowance. Its 89/141 majority-of-three result equals the bridge-plus-fallback result with zero paired gains or harms. Therefore these propositions support a correct transformation and a real reusable-information observation, not the user's requested incremental main result.

The regression census starts at the first unexecuted action, which includes the first rejected action. It is not restricted to action indices strictly after that rejected action. The independently implemented coordinate checker replays the original verdicts, every saved delivered witness and each saved concrete suffix contract.
