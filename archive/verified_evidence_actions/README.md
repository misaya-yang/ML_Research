# Verified evidence actions: measured outcome, 2026-11-25

**The requested main result is not established.** This continuation implemented and tested three different actions under explicit equal-information controls. The new work does not establish a reliable increase in correctly delivered answers at the same total inference budget. No manuscript or Oral claim is produced.

## Actual source and scope

The source checkout was read through the user's connected JupyterLab, on Apple M4 Max / Darwin / arm64, at `~/paper_project/ICML_2027`, HEAD `fe40af4d9168f204c06e809a774f0a278dd44d94`. The local, Git-ignored continuation was readable. The initial four requested documents, complete checkpoint, recent proof notes, finite-domain compiler, Lean source and its kernel receipt were read. Original F2 trajectory and Goedel proof/verdict rows were read with SHA-256 fingerprints. `TAKEOVER.json` preserves that source receipt. Those older experiments were not rerun or relabeled as new findings.

Three separately spawned `gpt-6.2-astra` agents at `max` did theory construction, independent alternatives and prior attack, and independent evaluation. The parent separately checked all new delivered planning witnesses with a coordinate-based simulator that imports none of the search implementation, rechecked the scalar result tables, and checked the optimization vectors with exact arithmetic.

## Decisive results

| Action and real task | Strongest relevant comparison | Outcome |
|---|---|---|
| Compile a dual/defect certificate into an improving optimization search; complete Petersen `mknap1` suite | HiGHS with original cutoff and classical reduced-cost fixing, same certificate, 1 second and 64 nodes | All three return all 7 published optima; 0 wins, 0 losses, 7 ties. |
| Regress an unexecuted suffix of a failed plan, verify a goal-reaching state, and connect a verified prefix to it; 20 boards × 8 archived models | Color-aware push A*, same verified prefixes; ordinary backward search and shuffled suffix controls; 50 ms CPU including setup and final verification | Exact bridge directly repairs 4 outputs on 3 boards, but strong prefix control solves all four. Both full policies solve 89/141 failed rows; paired 0 wins and 0 losses. |
| Construct answers from fragments across three paid GPT-4-Turbo explanations; 1,000 Guardian development and 1,000 held-out clues | Same full text, same lexical resources and clue grammar, independent readers, same-trace construction control | Pooled 290/1000, same-trace 289/1000: 4 wins, 3 losses, +0.1 pp, paired 95% −0.4 to +0.6. All 290 correct pooled deliveries were already in the conventional literal-plus-clue candidate set. |

The planning suffixes contain real information: 16 failed outputs on 10 boards yield checked goal-reaching entry states at least four pushes away by a sound lower bound. This is a mechanism observation. The actual start may not reach those entry states cheaply or at all. Directing search toward apparently close entries lost four rows against the prefix baseline. The exact restricted connector avoids such speculative jumps but produces no incremental fixed-budget delivery in this archive.

In Guardian, the literal-plus-clue support contains the correct answer in 463/1000 cases, same-trace construction in 470, and cross-trace construction in 471. None of the eight new correct candidates above the conventional support was actually delivered. The unique cross-trace-exclusive case, ID 126997, can mechanically construct AWOKE from AWE and OK, but the policy delivers CAMEO. A stricter provenance contract also cannot certify the required semantic relations with the frozen dictionary. `theory_agent/span_contract_audit.json` and the accompanying theory note expose that failure rather than silently adding relations after seeing the answer.

Published three-sample majority gives 202/1000 on this archive. Repairing its answer extraction alone gives 247. The 290−202 difference therefore cannot be attributed to a new reasoning mechanism. The more relevant matched controls are 286 and 289.

## What was proved

`root_validation/BRIDGE_THEORY.md` proves soundness of regressed-suffix composition and completeness of exhaustive one-box bridge search within its explicitly restricted family. It gives minimal counterexamples to start reachability, unrestricted completeness and no-cost assumptions. The standard unrestricted planning problem is not claimed to be quadratic.

`theory_agent/WORDPLAY_THEORY_AND_RESULT.md` proves that, over the same finite vocabulary and relation, sound and complete inverse execution returns exactly the set obtained by forward substitution. It also separates new candidate support from a delivered correct answer, and states the extra conditions needed for any pathwise no-loss claim under a hard deadline. These are correctness and boundary statements for this implementation, not claims that finite inversion, grammar parsing or plan repair are new mathematical ideas.

## Cost and uncertainty

- Planning is a deterministic CPU replay of a fixed public archive with one sample per model/board. Source model token and time fields are retained. The twenty boards, not 160 independent tasks, define the task breadth. The later mechanism modifications are exploratory on that same archive. Repeated 50 ms trials report majority-of-three output stability, not new independent samples or a deployment policy.
- Guardian uses the identical three complete archived texts for every arm on each clue. Visible held-out generated text is 913,622 `cl100k_base` tokens. Per-question use varies from 214 to 2,359 tokens; this is not a fixed hard-token budget experiment. Server framing, latency, hidden retries and actual prefill cache work are not identified by the archive. No additional model calls were made.
- The Guardian split, per-arm prediction freezes, all successes and failures, paired clue-bootstrap intervals and support attribution are recorded. Model weights are frozen; small readout rankers are fitted only on the declared development half. This is not a zero-training readout claim.
- The optimization test has zero model calls. It is a real-task classical control, not evidence for a model-assisted optimization gain.

## Further positive construction and its limits

After those three actions failed their strong controls, the agents independently constructed and attacked a different action: redraw only independently generated modules implicated by a sound failure certificate. This is a constructive theorem, not another impossibility result. It allows each module's actual additive generation cost to depend arbitrarily on its generated text and length. Under the stated local selection rule, recycling and full IID retries can be coupled to deliver the same accepted object, with recycling's total generation cost no larger. The joint deadline comparison holds for every hidden-correct subset of the visible acceptance set. Module prompts, dependencies, certificate soundness, choice probabilities and extra verification costs are explicit assumptions. It does not give a guarantee conditional on every specific already-observed failed object.

The proof is in `theory_agent/cylinder_recycling/THEORY.md`. A separately written forward dynamic program and backward cost convolution agree on all 478 accepted-object/deadline pairs in `validation_agent/weighted_resampling/receipt.json`. These are exact mathematical checks, not 478 benchmark tasks. A further exact checker is provided with the theory. Selecting a repair according to the values of modules that will be retained can violate the guarantee; a two-bit counterexample is included.

This theorem does not yet justify a new main algorithm. When the certificate weights sum to at most one, a conventional lazy generator has exactly the same joint output/cost law. Elementary examples beyond that condition coincide with classical partial rejection sampling. The independent attack also checks equivalent constraint representations and stronger conditional sampling, rather than fixing a weak representation of the prior method. `independent_agent/recycling/` records those comparisons. Novelty and a real-task advantage over all relevant controls remain unestablished. ClassEval's compositional archive is a verified possible input interface, not a new performance result; no ClassEval model runs or outcome claims are included.

## Native reproduction

All three standard-library audits ran successfully through the connected JupyterLab on the user's Apple M4 Max. The full Guardian rebuild also ran there in a newly created virtual environment with the pinned requirements. It downloaded and hash-checked the public inputs, regenerated all predictions and independently reran scoring, support attribution and visible-token accounting. All frozen semantic outputs matched, including treatment SHA-256 `fdfc4abd6230155a6ce2f3d417f1cb9fd001911d40330605c9c8c168d9efc572`.

On that Mac, the treatment plus same-family controls took 29.690 seconds wall time and the independent readers took 3.432 seconds. The former includes development fitting as well as evaluation, and neither includes historical model serving. `NATIVE_VERIFICATION.json` retains the collected native receipt and environment. The original reproduction script's hard-coded platform label was corrected to report `sys.platform`; its numerical results were unaffected.

## Files and immediate verification

Run from this directory; the quick audits need only the Python standard library:

```bash
python3 root_validation/audit_summary.py
python3 root_validation/verify_planning.py
python3 validation_agent/audit.py
python3 validation_agent/weighted_resampling/verify.py | cmp - validation_agent/weighted_resampling/receipt.json
```

The full Guardian reproduction uses a fresh output directory and retrieves missing public inputs from pinned revisions, checking their hashes:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python validation_agent/guardian/reproduce.py --out replay_guardian
```

Recompute the complete planning control in a separate receipt:

```bash
.venv/bin/python independent_agent/colour_control.py --ms 50 --repeat 3 --arms colour_prefix,bridge_tail,bridge_shuffle,bridge_reverse --out replay_planning.json
```

Recompute the optimization comparison, retaining the original measurements:

```bash
.venv/bin/python validation_agent/validate.py --output replay_petersen.json
python3 validation_agent/audit.py replay_petersen.json
```

`MANIFEST.json` records the delivered bytes. Guardian's raw sources and lexical assets are reproducibly downloaded into the reproduction directory; no model weights or credentials are included. The source protocols and final per-item receipts remain intact under `theory_agent`, `independent_agent` and `validation_agent`. This deliverable records a failed main hypothesis and completed decisive checks; it must not be cited as satisfying the requested main-result acceptance standard.
