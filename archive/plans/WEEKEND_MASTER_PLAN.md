# Weekend master plan: the resolution law of test-time steering

Version 1.0 · written 2026-11-27 by Claude (planning session) · executor: Codex GPT-6.2-Astra in goal mode on the M4 Max (36 GB) · window: ~44 h of compute plus a 4 h buffer.

Workspace: `experiments/resolution_law/` (code, state, ledger) · raw outputs: `results/local_runs/resolution_law_20261128/` (git-ignored, "RUNS" below) · theory: `theory/proofs/resolution_law.md`.

Frozen thresholds: `experiments/resolution_law/PREREG_GATES.json`, SHA-256 `a94ff91a7063d284d88acc9660e470a01117500de2ed4c6fb0e7b83e0f2f20f6`. The authoritative completion check is `python3 experiments/resolution_law/tools/check_done.py`.

---

## 0. Hard rules

Re-read this section at the start of every turn that follows a context compaction, and whenever you are unsure what to do next. These rules override everything else in this file.

1. **Numbers.** Never invent, alter, round for effect, or carry forward a number. Every number you report is printed by a script into a JSON under `RUNS/analysis/`, registered in `experiments/resolution_law/claims.json`, and checked by `tools/verify_claims.py`. Numbers from earlier days are labeled "prior receipt (path, date)".
2. **Frozen files.** Never edit `PREREG_GATES.json` or a manifest once its ledger entry exists. A necessary change goes to `DEVIATIONS.md`, and the affected gate can then only be reported as `AMENDED-<verdict>`.
3. **Blind test split.** Test-split banks are generated only after `predictions_frozen.json` exists and its hash is in `LEDGER.md` (§6, Phase 3). Never tune anything on test. Analysis code calls `rl_guard.require_prediction_freeze()` before it reads a test outcome.
4. **No quiet weakening.** Never go below a minimum in `PREREG_GATES.json` (`minimums`). Never drop or weaken a baseline. Never change the grader, sampler, cap or budget accounting without a deviation entry and a full re-analysis of every affected run.
5. **Sealed evidence only.** Analyses read runs through `rl_guard.load_sealed_rows`. Anything else is labeled `PARTIAL` with its row count. Never edit a sealed rows file.
6. **One GPU job at a time**, launched only through `tools/gpu_job.py`. Never kill, stop or renice a process you did not start (the stopped `first-proof-study` / Goedel processes from Monday belong to someone else: leave them alone). Never delete a lock held by a live process. Keep at least 6 GB RAM and 20 GB disk free.
7. **Keep going.** Do not stop to ask questions, hand back a plan, or post a partial summary while any authorized step remains. The user-level instruction to ask when a prompt is ambiguous is suspended for this goal: pick the most conservative reversible option, log it in `ASSUMPTIONS.md`, and continue. Stop only for a hard blocker in §9.6.
8. **No destructive or outward actions.** No `git commit/push/reset/checkout/clean/stash/rebase`. Do not delete, move or overwrite anything outside `RUNS/` and `experiments/resolution_law/`. Do not edit `RESEARCH_QUESTION.md`, `RESEARCH_INDEX.md`, `README.md`, `EXPERIMENTS_README.md`, frozen `results/*` folders, or other agents' files. No `pip install` into existing environments (create `RUNS/venv` if you need a package). No paid APIs: no OpenAI, Anthropic, Gemini or `claude` CLI calls. No uploads, posting, Kaggle, cloud GPUs, cron jobs or Codex automations. Public datasets and weights may be downloaded with their hashes recorded.
9. **Caps.** At most 3 attempts per job (`gpu_job.py` enforces this). At most 2 fix attempts per bug class; the third step is a max-effort root-cause subagent (§9.3). Any blocker older than 90 minutes means you descope through the §8.4 ladder or switch to the CPU backlog (§8.3).
10. **No reruns from the graveyard.** `GRAVEYARD.md` lists falsified sub-paths. They may be *explained* by the law; they may not be relaunched as "a new method that beats i.i.d.". New directions need an authorizing branch in §7.
11. **Write state as you go.** Append to `LEDGER.md` after every finished run, gate, freeze or descoping step. Update `STATE.json` whenever the phase, queue or running set changes.
12. **Completion.** Mark the goal complete only when `check_done.py` exits 0 (or `check_done.py --terminal-kill` exits 0 after a terminal KILL) and `RUNS/reviews/auditor/FINAL_SIGNOFF.json` contains `"agree": true`. A nearly exhausted budget is not completion.

---

## 1. Mission and thesis

**Mission.** By the end of the weekend, produce the complete evidence package for an ICML 2027 paper. That means verified theory, a cross-domain measurement atlas, a pre-registered prediction test on held-out problems, and a safe allocator. Each gate verdict must be independently audited, and every number must be traceable.

**Thesis.** Consider any sequential generator with a terminal success signal: an LLM reasoning toward a verifiable answer, or a diffusion sampler producing an image that does or does not satisfy a reward event. Four families of intermediate-state intervention exist. You can resume after a checked failure, branch siblings from a shared prefix, couple parallel samples early, or select and resample partial trajectories. All four are governed by one measurable curve.

That curve, **G(c)**, is the share of outcome variance resolved after spending a share c of the compute. The diagonal **G = c** is the neutrality line. It is exact for resume-after-failure (successes per unit cost) and first-order exact for pair branching, where g < c is necessary for any gain (T1, T3). Below the diagonal, information arrives later than you pay for it, and sharing prefixes wins. Above it, information arrives early, and diversifying early wins; early coupling's gain is capped by the variance resolved at the coupling depth (T5). On the diagonal, none of the *blind* families (resume, branch, couple) beats i.i.d. sampling to first order. Selection and resampling are governed by the upper tail of the same V-law (T6), so for them the diagonal is a measured prediction, not a theorem.

The curve is cheap to estimate from nested rollouts. The identities linking it to each family are exact, and Claude checked them in rational arithmetic on 400 random trees with zero error.

**Why this is not incremental.** The literature reports conflicting results. Tree search beats best-of-N on Game of 24 but not on math (arXiv 2510.20272). QMC coupling helps short puzzles but not long chain-of-thought (CoT) (QuasiMoTTo, 2607.01179). SMC steering helps diffusion but misses rare modes (2610.08652, PATHS 2605.30991). Restarting rarely beats continuing (2609.03436). This repository adds about 40 matched-budget nulls. One curve predicts all of them before any method is run, and it says where real gains are.

**Falsifiable predictions, pre-registered:**
- **P1.** Long-CoT math lies near the diagonal, so every blind family has gain Γ ≈ 1 there.
- **P2.** Short structured outputs (Countdown with a direct answer) lie above it. Early coupling wins and branching loses.
- **P3.** Diffusion reward events lie below it, so branching and resampling win. A rare mode whose own curve stays near 0 until late is under-represented by every steering method. This would explain the repository's "corridor underestimation".
- **P4.** A pilot costing about 3% of the budget picks the winning family. The profile-gated allocator is non-inferior to i.i.d. on every cell and captures at least 70% of the available gain.

**The three seats, kept in view all weekend:**
- **Oral author.** The paper shows one figure: about a dozen measured curves for LLMs and diffusion against the diagonal, then predicted against realized gains for every family. If that figure holds, the thesis feels inevitable.
- **Skeptical AC.** The decisive plain-language control is this: "If the law is right, then on cells that hug the diagonal, no branching, resume or coupling configuration, including published heuristics we did not design, beats i.i.d. at matched tokens. On cells off the diagonal, the predicted family wins by the predicted amount." Both halves are pre-registered (G2), and bound violations are hunted for, not hoped against.
- **Executor.** Every phase has a 4-part contract, a frozen gate, a time box and a descoping ladder. Nothing is decided by reading a log by eye.

**Strongest competing baselines, all at matched generated tokens or NFE:**
- i.i.d. pass@k / best-of-N with a dev-checked temperature.
- Fixed-depth branching (Thought Branches-style resampling).
- Entropy-triggered branching (forking-token heuristics).
- Restart curves (Bulut 2609.03436).
- Lattice coupling (QuasiMoTTo's strongest variant).
- Diffusion: i.i.d. plus importance reweighting, FK-steering SMC with Tweedie potentials, and antithetic noise coupling.

---

## 2. Strategic verdict

- **Track A (LLM verification-guided and tilted sampling) as a method search: stop.** About 15 sub-paths were falsified at matched budget: PowerMH and first-passage acceleration, certificate tricks, first-answer steering, cutoff and Luby restarts, refuted-answer exclusion, resume-from-failure, Sobol coupling, repulsion, routers, verified evidence actions. The audits measured the headroom itself at about 1× on long CoT. PreSTO and the power-sampling critiques occupy the rest. The **A1 two-source exact product-sampling theory** is real and elegant, with a tight Θ(N·sqrt(log N / log log N)) rate. But naive pairing wins on real model pairs, and the best measured saving is 7.41% [2.33, 12.14]. That makes it a theory poster: it is fallback F2, not the Oral bet.
- **Track B (training-free diffusion reward guidance) as-is: stop.** More than 25 matched-budget gates failed. The robust phenomena are rare-mode underestimation and early proxies that carry no information (Tweedie-feature correlation of about 0 at early steps, prior receipt `mf_sds_killgate_20261127/cpu_gate_results.json`). Recent papers crowd the method space (2610.08652, PATHS, VASR, IPG, Stein guidance 2611.28654), and CIFAR-32 color rewards read as toy.
- **Decision: a new Track C built from A and B's evidence.** Both tracks failed for the *same* measurable reason: outcome information arrives no earlier than the compute you pay for it, while the sampler's freedom to move mass is spent early. The law turns those nulls into the core evidence of a predictive theory. It also names the regimes where real gains exist, and it ships a safe allocator. It runs on the M4: archives, two local 4-bit LLMs, and two local DDPMs.
- **Novelty check (web, 2026-11-27).**
  - Resampling-based localization exists: Thought Anchors 2506.19143, Thought Branches 2510.27484, and commitment probes 2606.13603.
  - Restart-versus-continue confounds exist: Bulut 2609.03436.
  - No source found states a formal law connecting a measured resolution curve to the matched-compute gain of the branching, resume, coupling and selection families. A subagent must re-verify this (§9.3, R5) before the paper claims it.
- **Honest odds.** If G1 and G2 pass cleanly, a Solid Accept is plausible (roughly 35–45%). An Oral needs the cross-domain prediction figure to hold *and* at least one positive regime with a clear gain (P2 or P3). The Oral chance is real but small (≈10–15% conditional on acceptance). If G2 fails, the result is a measurement and limits paper (fallback F1).

---

## 3. Definitions, theory targets and pitfalls

### 3.1 Objects

- **Cell.** A cell is (model, sampler, cap, task, success event). Success Y ∈ {0,1} is decided by a verifier or grader at the end.
- **State.** X_t is the state after t steps: generated tokens for an LLM, or the noisy image x_j for diffusion.
- **Stopping times.** Interventions act at stopping times τ: absolute generated-token positions, causal sentence counts, entropy-triggered first-passage times, or diffusion step indices. **A cut at a fraction of the realized final length is not a stopping time.** It may be used for policy outcomes, but never for identity-based estimates.
- **Value.** V_τ = P(Y = 1 | X_τ) under the cell's frozen sampler, with the remaining cap = CAP − τ. If a trace ended before τ, then V_τ = Y. Also p = E[V_0].
- **Per-problem quantities.** g_i(τ) = Var_i(V_τ) / (p_i(1 − p_i)) for 0 < p_i < 1. Cost fraction c(τ) = E[tokens or NFE spent by min(τ, end)] / E[total].
- **Task profile.** G(τ) = Σ_i Var_i(V_τ) / Σ_i p_i(1 − p_i).
- **Signed area.** A = ∫_{0.1}^{0.9} (G − c) dc. Exact definitions are in `PREREG_GATES.json`.
- **Gain.** Γ(B) = P(success | method, budget B) / P(success | i.i.d., B), with B ∈ {2, 4, 8} × E[L]. The budget counts decode tokens (or NFE), including every pilot, discarded and shared-prefix token. Prefill tokens and wall-clock are reported separately.

### 3.2 Theory targets

Write `theory/proofs/resolution_law.md`. A theorem may carry the tag `[PROVED+CHECKED]` only when all of these exist:
- (i) a statement with explicit assumptions;
- (ii) a proof;
- (iii) a line `check: experiments/resolution_law/tests/<file>.py` naming an exact-enumeration or exact-arithmetic script that passes on at least 2,000 random instances with maximum error ≤ 1e-9, or with rationals;
- (iv) a red-team review in `RUNS/reviews/redteam/`.

Claude verified T1–T5 and the T7 hazard closed form in planning (rational trees, error 0). Re-verify them independently anyway.

| ID | Statement (target) | Notes |
|---|---|---|
| T1 Resume identity | For any bounded stopping time τ: E[V_τ \| Y=0] = p − Var(V_τ)/(1−p) = p(1 − g_τ). Expected successes per unit cost when resuming at τ after a checked failure, relative to fresh sampling = (1 − g_τ)/(1 − c_τ) under proportional cost. Exact version: E[V_τ \| Y=0] / E[remaining cost \| Y=0] versus p / E[L]. | Optional stopping plus the tower rule: E[V_τ·Y] = E[V_τ²]. |
| T2 Two-sided identity | E[V_τ \| Y=1] = p + (1−p)·g_τ. Together with T1, an archive containing one success-conditioned and one failure-conditioned trace per problem gives two independent estimates of g. | This is the G0 archive consistency test. |
| T3 Pair branching | Two siblings sharing X_τ fail together with probability (1−p)(1 − p(1−g_τ)). A gain over i.i.d. at equal expected cost (2 − c_τ fresh samples) requires h(p(1−g)) > (1−c)·h(p), with h(x) = −log(1−x). Because h is convex this **requires g_τ < c_τ**, and it is sufficient as p → 0. The diagonal is the exact neutrality line. | |
| T4 m-branching | m siblings at τ succeed with probability 1 − Φ_τ(m), where Φ_τ(m) = E[(1−V_τ)^m]. Unbiased bank estimator: with s successes among K continuations, use C(K−s, m)/C(K, m). Characterize the optimal (τ*, m*) at budget B. Small-p expansion: a gain needs g_τ < 2c_τ/m (verify the range of validity). | Requires the law of V_τ, not just its variance. |
| T5 Coupling bound | Any coupling of two lanes that preserves their marginals and makes them conditionally independent after depth d has a pass@2 gain of −Cov(V¹_d, V²_d) ≤ Var(V_d) = g_d·p(1−p). The bound is attained by the countermonotone coupling of V-values. The depth profile does not determine the point value; see the counterexample in `theory/proofs/prefix_sampling.md`. | Applies to "lattice for the first d tokens, independent afterwards" and to antithetic noise in diffusion. |
| T6 Selection bound | For selection or resampling at τ among n partial trajectories, followed by continuation: the success of any rule that sees only X_τ is at most the oracle top-r selection, E[mean of the top r of n i.i.d. copies of V_τ], with the cost of reaching τ charged. Bank estimates from noisy V̂ are upper bounds in expectation, because the top-r mean is convex. Derive the budget-matched Γ bound. | Bound-only family. FK-SMC is the test case. |
| T7 Mechanistic families | Hazard model (one fatal error at rate λ): g(t) = (e^{λt} − 1)/(e^{λL} − 1), convex and below the diagonal for hard problems. With λL = 5 at the midpoint, g = 0.076 and resume efficiency is 1.85. Uniform commitment time: linear, on the diagonal. Approach chosen at the start: a step at 0, above the diagonal. Constant-rate independent evidence: linear. | Gives a mechanistic reading of each atlas shape. |
| T8 Aggregation | Task-level Γ is computed by aggregating exact per-problem formulas, never from G alone. State when G is the right visualization (small p_i, weighting by p_i(1 − p_i)) and bound the Jensen gap. | Prevents the most likely reviewer objection. |
| T9 Estimators | U-statistics: E[V²] ≈ s(s−1)/(K(K−1)); p² from distinct base traces; Φ via T4. Give the variance of each, the finite-K bias of the g ratio, and the cluster-bootstrap CI recipe. | |
| T10 Safe allocator | A pilot of size n₀ plus an LCB decision rule is never worse than i.i.d. by more than (pilot cost + δ) with probability 1 − α. State it precisely and check it by simulation. | Feeds G3. |

### 3.3 Pitfalls (each must have a unit test or a runtime assertion)

1. **Stopping times.** Cut LLM prefixes at absolute token positions frozen in the manifest. Never cut at a fraction of the realized length for profile estimates. Plots against c use expected cost, not realized length.
2. **Remaining cap.** A continuation's `max_tokens` = CAP − τ, so the total cap is identical. A trace that ended before τ is resolved: record V = Y and spawn no continuation.
3. **Exact token IDs.** A continuation input is `prompt_ids + generated_ids[:τ]`. Never decode and re-encode. Assert equality on every row.
4. **Same prompt and sampler.** Use the same chat template, system prompt, temperature, top-p, EOS set and stop rules for base traces and continuations. Store a sampler-config hash in every row.
5. **Independent randomness.** Check that sibling continuations are not duplicates caused by RNG reuse. Their exact-duplicate rate must not exceed the duplicate rate among independent fresh samples by more than 0.05. Seed every row, and record the seeding scheme MLX actually supports.
6. **KV memory (MLX, fp16 KV).** Qwen3-1.7B uses ≈ 28 layers × 8 KV heads × 128 dims × 2 × 2 bytes ≈ 112 KB per token. Keep batch × max_len ≤ ~120k tokens per step, or use `kv_bits=8` if supported. Qwen2.5-Math-1.5B uses ≈ 28 KB per token.
7. **Grader.** Use math-verify 0.9.0 via `PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader`. Extract the last `\boxed{}`; for Qwen3 thinking mode, extract only after `</think>`. A truncated thinking trace counts as a failure. Write golden fixtures (≥ 30 cases, including equivalent forms) and store the grader hash per row.
8. **Unbiased moments.** Never estimate E[V²] by (s/K)². Use s(s−1)/(K(K−1)).
9. **Variable lengths.** Budgets use actual generated tokens. Matched-budget comparisons use the exact replay of §5.4. Prefill tokens are logged separately.
10. **Diffusion.** Continue from x_j with DDIM η = 1 (stochastic) and fresh noise. Depth-0 continuations must reproduce the i.i.d. event rate within its CI. Cost is the remaining NFE, which is deterministic.
11. **Splits.** Each problem's split is fixed by the SHA-256 of its id plus one global salt, so a problem has the same split in every cell that uses it (L2 ⊂ L5 ⊂ the L1 pool, nested within each split). Freeze `splits.json` in Phase B. Dev is used for everything tunable. Test is generated after the freeze. Pilot subsets for G3 are drawn from dev.
12. **No test leakage in logs.** Runners never print accuracy, pass rates or event rates for the test split to stdout. They write rows only.

---

## 4. Cells

Priority P0 must be completed. P1 should be completed. P2 is a stretch goal, attempted only if the schedule in §8 is on time.

| ID | Model (local path) | Task / event | Sampler, cap | Split sizes (dev / test) | Bank: B, K, depths | Prio | Predicted regime |
|---|---|---|---|---|---|---|---|
| A-TA14, A-TA8 | archive: DeepSeek-R1-Distill-Qwen-14B and -Llama-8B (Thought Anchors, `uzaymacar/math-rollouts`) | MATH, 20 problems each | T=0.6, top-p 0.95 (archive) | n/a (descriptive + G0 consistency) | 1 correct + 1 incorrect base trace per problem; per-chunk accuracy over 10–100 resamples | P0 | near diagonal (prior receipts: g(0.5) ≈ 0.45–0.73) |
| A-PC-* (7) | archive: Prefix Consistency (5 models; AIME25, BRUMO, HMMT) in `results/local_runs/restart-live-20261125/` | competition math | archive settings | descriptive only: the cuts are fractions of the realized length (§3.3.1) | 64–128 i.i.d. samples per problem plus 75/50/25% regenerations | P0 (CPU) | near diagonal |
| L1 | `QM15` = `results/local_runs/ancestry-budget-20261125/models/qmath-4bit` (Qwen2.5-Math-1.5B-Instruct, MLX 4-bit) | MATH-500 levels 3–5 (367 available), boxed answer | T=0.7, top-p 0.95, cap 1024 | 80 / 100 | B=4, K=8, depths {0.15, 0.35, 0.6, 0.85} × dev median length (frozen as absolute positions), plus K=8 fresh samples at depth 0 | P0 | near or above (short CoT) |
| L2 | `Q3` = `.../models/qwen3-1.7b-4bit` (Qwen3-1.7B, MLX 4-bit), **thinking mode** | the L5 problem subset (hash-chosen from L1's pool) | T=0.6, top-p 0.95, cap 4096 (log the truncation rate) | 24 / 36 | B=4, K=6, depths {0.15, 0.4, 0.7} × dev median, plus K=6 fresh | P0 | near diagonal (live long CoT) |
| L3 | QM15 (or Q3 non-thinking; choose on dev in G0 by format compliance ≥ 90%) | Countdown, 3–4 numbers, direct-answer format (grader: `experiments/prefix_sampling/e1p/countdown_control.py:grade`) | T=1.0, cap 32 | 120 / 150 | B=8, K=8, depths {1, 2, 4, 7} tokens, plus K=8 fresh | P0 | above (approach decided at once) |
| D1 | `~/models/particle-research/google/ddpm-cifar10-32`, DDIM 25 steps, η=1 | two events from TEST2 features (`results/local_runs/kl-mis-doob-20261127/newrewards.py`); thresholds set on dev to give p ≈ 0.10 and p ≈ 0.02 | NFE | 1024 / 1024 roots | K=16 at steps {0, 3, 6, 10, 14, 18, 22} | P0 | below (late resolution) |
| L3b | same model as L3 | Countdown with a short CoT before the answer | T=0.7, cap 384 | 80 / 120 | B=4, K=8, 4 depths, plus K=8 fresh | P1 | contrast with L3: same task, CoT moves the curve? |
| L5 | Q3, **non-thinking mode** | same problems as L2, plus extra levels 3–5 from the L1 pool | T=0.7, top-p 0.95, cap 1024 | 40 / 60 (contains all L2 problems) | as L1 | P1 | same weights as L2: does thinking move the curve? |
| D2 | `~/models/particle-research/anton-l/ddpm-butterflies-128`, DDIM 25, η=1 | one or two color/brightness events set on dev | NFE | 256 / 256 roots (lower to 128 via the ladder if NFE/s is too low) | K=8 at steps {0, 5, 10, 15, 20} | P1 | below? |
| L4 | Q3, non-thinking | MBPP (`results/local_runs/native-firstpass-1qr7b1va/mbpp_source.json`; executor modeled on `check_mbpp.py`; sandboxed subprocess, 10 s timeout) | T=0.7, cap 512 | 80 / 120 | B=4, K=8, 4 depths, plus K=8 fresh | P2 | below? (bug-hazard-like) |

**Data notes.**
- MATH-500 lives at `~/.cache/huggingface/hub/datasets--HuggingFaceH4--MATH-500/snapshots/6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be/test.jsonl` (500 rows; levels 1–5 = 43/90/105/128/134).
- Thought Anchors metadata (13 MB) is fetched with the command in `results/local_runs/restart-headroom-20261124/README.md`, into `RUNS/archives/thought_anchors/`. Record the dataset revision and hashes.
- Countdown instances: write a seeded generator with brute-force solvability checks, and freeze the instances' hash.
- Do **not** use `qwen3-8b-4bit`; its download is incomplete.

---

## 5. Estimators and policies

### 5.1 LLM nested bank (one runner, used for every LLM cell)

```
for problem in split (fixed order, hashed seeds):
    prompt_ids = chat_template(problem)            # identical for every row of the problem
    fresh  = K samples from prompt_ids (cap CAP)   # depth-0 continuations = i.i.d. samples
    bases  = B samples from prompt_ids (cap CAP)   # also i.i.d.
    for b in bases:
        for tau in DEPTHS (absolute positions, from the manifest):
            if len(b.gen_ids) <= tau:                    # trace ended before tau: V_tau = Y, nothing to sample
                record K rows kind="resolved" (Y=b.Y, gen_len=0); continue   # keeps the row count deterministic
            conts = K samples from prompt_ids + b.gen_ids[:tau] with max_tokens = CAP - tau
            assert every continuation input == prompt_ids + b.gen_ids[:tau]
            record rows(problem, split, b.id, tau, cont_id, gen_len, Y, seed, sampler_hash, grader_hash)
```

- Batch with `mlx_lm.generate.BatchGenerator`; the pattern is in `results/local_runs/repulsive_passk_kg_20261127/gen.py`.
- Write rows incrementally to `$RL_RUN_DIR/rows.jsonl` (environment variable set by `gpu_job.py`).
- The runner must support `--resume`. On resume it drops the trailing rows of the last incomplete problem (allowed only because the run is not yet sealed), skips complete problems, and continues. A retry therefore continues rather than restarts.
- One run per (cell, split). Every (base, τ) pair writes exactly K rows, either continuations or `resolved`. The expected row count is therefore deterministic, n_problems × (K + B + B·|DEPTHS|·K), and is passed as `--expect-rows`.

### 5.2 Diffusion nested bank

For each root, draw x_T, run stochastic DDIM, and save x_j at the bank steps. From each saved x_j, run K continuations with fresh noise and record the event indicator and the feature values per continuation. Depth-0 continuations are i.i.d. samples. Reuse the TEST2 code by copying the needed functions into `src/` with a provenance comment and the source file's hash. Never import from another day's run directory at runtime.

### 5.3 Profiles

For each cell, split and depth, compute per-problem p̂, unbiased E[V²], Var, g, Φ(m) for m ≤ K+1, and c(τ). Then compute task-level G(τ), the signed area A, and 95% cluster-bootstrap CIs (2,000 replicates). Output: `RUNS/analysis/atlas/<cell>_<split>.json`, plus `atlas.json`, which merges the dev profiles of every cell with `{cell, regime, A, A_ci, G, c, n_problems, run_ids}`.

### 5.4 Exact replay of the blind families (no new generation)

- **Unit.** For each problem and each policy, define a unit with expected cost C_u and success probability S_u, both estimated without bias from the bank:
  - i.i.d.: one fresh sample;
  - branch2@τ: one base trace plus one sibling at τ;
  - branchM@τ,m: one base trace plus m − 1 siblings at τ;
  - resume@τ: a base trace, and on its checked failure one continuation from its τ-prefix.
- **Budget.** P_i(B) = 1 − (1 − S_u)^(B / C_u) for the policy and for i.i.d. Then Γ(B) = mean_i P_policy,i(B) / mean_i P_iid,i(B).
- **Applicability.** Resume requires a deployable verifier. It is valid for L3, L3b, L4, D1 and D2. For math cells it is reported only as "oracle-checked coverage" and labeled as such.

### 5.5 Live arms (test split, generated only after the freeze)

- **couple@d (L1, L3, L3b).** k lanes share a lattice code point for the first d tokens (arithmetic sampling over probability-sorted tokens; reuse `experiments/prefix_sampling/e1p/e1p_lattice.py`), then sample independently with fresh randomness. d comes from dev. T5 bounds the gain; a violation of the bound after audit triggers branch K2.
- **full lattice (L3 only).** QuasiMoTTo-style reference, reported but not used for the gate.
- **entropy-branch (L1, P1).** Branch m − 1 siblings at the first position ≥ 8 where the token entropy exceeds the dev 90th percentile. The point prediction applies the fixed-position profile at the dev distribution of trigger positions. A miss means "entropy spikes carry information beyond position", which is a finding in itself.
- **antithetic@d (D1).** Use noise (z, −z) for the first d steps, then independent noise. T5 bound.
- **FK-SMC (D1).** Resample at steps {6, 12, 18} with potential exp(λ·r(x̂₀)) built from the event's soft reward; λ is chosen on dev. Bound-only via T6.

### 5.6 Prediction freeze (Phase 3)

`RUNS/analysis/predictions/predictions_frozen.json` holds, for every (cell, family, parameters, budget), the point prediction Γ_pred with a 95% prediction interval and the bound, plus the dev run ids and their hashes. It is computed from dev rows only.

After writing it:
1. run `shasum -a 256` on it;
2. paste the hash into a `FREEZE` ledger block;
3. only then queue the test-split runs.

### 5.7 Profile-gated allocator (Phase 5)

1. **Pilot.** 16 dev problems with B=2, K=4 at the frozen depths, plus 4 fresh samples per problem.
2. **Choice.** Estimate Γ for each family available in the cell (resume only where a deployable verifier exists) with a bootstrap lower confidence bound (LCB). Choose the family with the largest LCB if that LCB exceeds 1.0; otherwise choose i.i.d.
3. **Evaluation.** Evaluate on test: by replay for the blind families, and with the live test runs for coupling. Charge the pilot cost divided by n_test to every test problem.
4. **Compare** against i.i.d., each fixed family at default parameters (branch2@middle depth, resume@middle depth, couple@d=4), and the oracle-best family chosen on test (reported as a ceiling only).

---

## 6. Phases (4-part contracts)

Hours are wall-clock from launch (H0). The GPU must never be idle while a queued GPU item is runnable. CPU work proceeds in parallel.

### Phase B: bootstrap (H0 → H1.5)

**Goal.** A verified environment, a frozen split, runner skeletons, and filled-in state files.

**Context.**
- MLX: `MLXPY=results/local_runs/ancestry-budget-20261125/mlx_env/bin/python` (Python 3.13.11, mlx 0.32.5, mlx-lm 0.32.2).
- Torch and diffusers: `PYTHONPATH=$HOME/models/particle-research/runtime $HOME/miniconda3/envs/aidemo/bin/python` (torch 2.10, MPS available, diffusers 0.35.2).
- The grader path is in §3.3.7.
- Tools are already written and self-tested by Claude: `tools/gpu_job.py`, `tools/rl_guard.py`, `tools/check_done.py`, `tools/verify_claims.py`. Their SHA-256 at planning time, which R1 re-checks at every gate (a mismatch needs a `DEVIATIONS.md` entry):
  - `check_done.py` 08b34abf1f3f67b58532708a6b7bebb70b5cc6b4011f4fd516df77a241a75c12
  - `gpu_job.py` c2fb1ccf9ccdaac6643f4f46ba74d9869ae6c42e9601161b3d2b09f4f7846bc0
  - `rl_guard.py` 204318ad993f21f2197e91bc1e0e08680dc4216461d358643a5be2653b883aab
  - `verify_claims.py` 7b131ac97edb47dfa23f0ee0bb73a440e5444b5d336f213244e96781b3237007

**Constraints.** Rules in §0. Do not modify the tools except to fix a demonstrated bug, and log any such fix in `DEVIATIONS.md` (the auditor re-checks the tools).

**Steps.**
1. `mkdir -p` RUNS with the subfolders `runs/`, `analysis/`, `archives/`, `reviews/`. Record `date -u` in `STATE.started_utc`.
2. Run `ps -axo pid,stat,pcpu,rss,command | grep -i python` and record any foreign jobs. Record free RAM and free disk.
3. Smoke-import MLX, load QM15 and Q3, and generate 16 tokens with each. Import diffusers and run one CIFAR UNet forward pass on MPS. Import math-verify and run the golden fixtures.
4. Write `splits.json`: ids, salt and hash for every cell's pools. Write the manifests in `manifests/*.json`, with every field the runner reads. Record their hashes in a ledger block.
5. Spawn R3 (code review) on the runner skeletons before the first GPU launch.

**Done when.** All imports pass. `tests/test_golden_grader.py` passes. `splits.json` and the P0 manifests have ledger entries. `STATE.json` shows phase 0.

### Phase 0: Kill-Gate 0 (H1.5 → H4.5)

**Goal.** Within 3 hours, show that the identities hold, that real archived data are consistent with them, that the live pipelines produce valid nested banks at a usable rate, and that at least one cheap cell shows an off-diagonal signal.

**Context.** §3 and §5. Prior receipts are in `results/local_runs/restart-headroom-20261124/` and `claude-cutoff-restart-20261125/`. Their numbers are context only; they are never reused as results.

**Constraints.** Smoke runs are dev-only and are never counted in the atlas.

**Steps.**
- **0a (CPU, 30 min).** Write `tests/check_identities.py` covering T1–T5, the hazard closed form and the U-statistic unbiasedness. Use rational trees (≥ 2,000 instances, depth 2–6, branching 2–4, leaves with random rational success probabilities) and random marginal-preserving couplings.
- **0b (CPU, 45 min).** Fetch Thought Anchors. For each model and each chunk-index bin {1–2, 3–5, 6–10, 11–20, 21–40, 41+}, estimate task-level g twice: from the correct traces using T2, and from the incorrect traces using T1. Use p from the chunk-0 resample accuracy. Compute the problem-bootstrap CI of the difference. Also reproduce the prior early-variance receipt within its stated noise as a golden check.
- **0c (GPU, 40 min).** Small L1 bank (16 dev problems, B=2, K=4, 3 depths) and small L3 bank (32 dev problems, B=4, K=8). Assert prefix exactness, the remaining-cap rule, and the duplicate rate. Measure decode tokens per second, then resize every later run with the ladder in §8.4.
- **0d (GPU, 30 min).** Small D1 bank (256 dev roots, K=8, steps {0, 6, 12, 18}). Check the depth-0 rate against i.i.d. Measure NFE per second. Calibrate the two event thresholds on these dev roots.
- **0e.** Compute A with a CI for each smoke cell. Run the gate script `src/gates.py G0`, which reads `PREREG_GATES.json`. Spawn R1 (auditor) to recompute the verdict independently.

**Done when.** `RUNS/analysis/gates/G0.json` exists with each check's value and threshold, `reviews/auditor/G0.json` agrees, `STATE.gates.G0` is filled, and the ledger has a block for it.

**Verdicts:** `PASS`, `PIVOT_C`, `DEGRADE_ARCHIVE` or `KILL_THEORY`; see §7 for what each means.

### Phase 1: theory (CPU, continuous H2 → H24, interleaved)

**Goal.** At least 6 theorems from T1–T10 are tagged `[PROVED+CHECKED]` (T1, T3, T4, T5 and T8 are mandatory), with T6, T7, T9 and T10 as completely as time allows.

**Context.** §3.2, and `theory/proofs/prefix_sampling.md` for the existing coupling identity and the counterexample.

**Constraints.** A proof that a check script cannot exercise is marked `[PROVED]` only. A claim is downgraded the moment a red-team counterexample appears. Never claim that a theorem is new without the R5 memo.

**Done when.** `check_done.py` reports at least 6 tags and that every cited script exists, and `RUNS/reviews/redteam/*.md` covers each tagged theorem.

### Phase 2: dev atlas (GPU H4.5 → ~H16, then the G1 analysis)

**Goal.** Dev nested banks for every P0 cell (then P1), profiles with CIs, and the G1 verdict.

**Context.** §4, §5.1–5.3, the manifests, and the GPU queue in §8.2.

**Constraints.**
- No test-split generation in this phase.
- Every run goes through `gpu_job.py` with `--expect-rows`.
- Analyses start the moment a run is sealed (CPU), while the next GPU job runs.

**Done when.** `atlas.json` has at least 8 cells (archives included). `RUNS/analysis/gates/G1.json` and the auditor's agreement exist. Figure `figures/atlas_dev.png` exists: every cell's G(c) against the diagonal, with CI bands.

**Gate G1** (thresholds in `PREREG_GATES.json`): `PASS`, `PARTIAL` or `FAIL`; see §7.

### Phase 3: freeze (H16 → H18, hard deadline H18)

**Goal.** Freeze the predictions for every cell that has a dev profile by H18.

**Steps.**
1. Compute Γ_pred, the prediction intervals and the bounds for every family, parameter set and budget (§5.6).
2. Spawn R1 to check that only dev rows were read: compare the run ids against the split.
3. Hash the file, then write the `FREEZE` ledger block.
4. Only then add the test manifests to the GPU queue.

**Done when.** The freeze hash is in `LEDGER.md` and `STATE.phase` = 4. Cells without dev profiles at H18 are dropped from G2; this is logged as a descoping step.

### Phase 4: test banks, live arms and validation (GPU H18 → ~H32)

**Goal.** Realized Γ for every frozen prediction, bound checks, and the G2 verdict.

**Context.** §5.4–5.5 and the frozen manifests.

**Constraints.** `validation.json` must contain `prediction_sha256`. Every analysis calls `require_prediction_freeze()`. Post-hoc analyses go into `RUNS/analysis/exploratory/` and are never mixed into G2.

**Done when.**
- `validation.json` and `G2.json` are written, and the auditor agrees.
- `figures/pred_vs_real.png` exists: Γ_pred against Γ_real with CIs, colored by family and with a marker per cell.
- `figures/bounds.png` exists: realized gains of the bound-only families against their bounds.

### Phase 5: allocator (H28 → H38, mostly replay)

**Goal.** The G3 verdict.

**Done when.** `allocator.json`, `G3.json` and the auditor's agreement exist, and `figures/allocator.png` exists.

### Phase 6: consolidation and write-up (H36 → H44)

**Goal.** A paper-ready evidence package.

**Deliverables (all in `experiments/resolution_law/`):**
- **`FINAL_REPORT.md`:** verdict per gate; the claims table; what is proved; what failed and why; and a scale-up plan for one cloud cell (7–14B live long CoT) if G2 passed.
- **`PAPER_SKELETON.md`:** title, abstract built from claims only, figure list and related work. Cite every paper in `GRAVEYARD.md`'s occupied list.
- **`RESEARCH_QUESTION_PROPOSAL.md`:** a proposed replacement for `RESEARCH_QUESTION.md`. Do not edit the original; the user approves it.
- **`claims.json`**, plus a run of `verify_claims.py`.
- The R1 final sign-off.

**Done when.** `check_done.py` exits 0.

---

## 7. Decision tree

```
Phase B ── environment broken ──► fix ≤ 90 min ──► still broken? MLX dead → torch-MPS fallback
   │                                               (aidemo + HF Qwen/Qwen2.5-Math-1.5B in ~/.cache); diffusion dead →
   │                                               LLM-only scope (D cells removed, logged); both dead → HARD BLOCKER §9.6
   ▼
G0 (≤ H4.5)
   ├─ PASS ─────────────────────────────► Phase 2 as planned
   ├─ PIVOT_C (no smoke cell off-diagonal) ► Phase 2 with queue re-weighted: D1 full, L3b, L4, D2 and two extra
   │                                         diffusion events first; L2 last. The law may end up one-sided.
   ├─ DEGRADE_ARCHIVE ──────────────────► Phase 2; Thought Anchors cells descriptive, excluded from G1 counts
   └─ KILL_THEORY (identity fails after a max-effort red-team fix pass) ──► K1
G1 (≤ H18, dev only)
   ├─ PASS ─────────────► Phase 3
   ├─ PARTIAL ──────────► Phase 3; the missing side is framed as a limit; try one extra candidate cell from the ladder
   └─ FAIL (< 6 classified after one +50% extension) ──► if ≥ 4 classified: freeze those, continue with a reduced G2
                                                         (logged); else K3
G2 (≤ H34)
   ├─ PASS ─────────────► Phase 5 (paper = law + validation + allocator)
   ├─ PARTIAL ──────────► Phase 5 (framing: "directional law"); explain misses in exploratory/
   ├─ FAIL, no bound violation ──► 3 h diagnosis with an R1 subagent at max effort. If between-problem heterogeneity
   │                               (aggregation, T8) explains it, write a stratified re-analysis labeled EXPLORATORY;
   │                               the headline G2 stays FAIL; Phase 5 limited; fallback framing F1
   └─ bound violation persists after audit ──► K2
G3 (≤ H40) ── any verdict ──► Phase 6

KILL labels written to STATE.json: K1 → G0.verdict = "KILL_THEORY"; K2 → G2.verdict = "KILL_LAW"; K3 → G1.verdict = "KILL_ATLAS".
Each K-branch ends with `check_done.py --terminal-kill` exiting 0.

K1: stop new GPU work. KILL_REPORT.md (sections: What was tested, Evidence, Why killed, What survives,
    Next step, Fallback). Fallback F2 on CPU: consolidate the A1 two-source theory
    (theory/proofs/two_source_*.md): audit every proof with R2, list the gaps, write PAPER_SKELETON_A1.md.
K2: the bound is a theorem, so a persistent violation means a definition or code bug or a false theorem. Freeze GPU work.
    R2 and R3 at max effort on the theorem and on the code path. Bug found → fix, re-run only the affected analysis
    (logged deviation). Theorem false → KILL_REPORT (law falsified as stated) → F1 with the corrected statement if one
    exists, else F2.
K3: KILL_REPORT; F1 = atlas + identities as a measurement note; no allocator.
```

---

## 8. Compute budget and schedule

### 8.1 Throughput assumptions (all re-measured in G0)

- QM15 decode: ≈ 600–1,400 tokens/s aggregate in batches of 64–128. Prior receipt: 1,090,301 tokens in 1,838 s, 593 tokens/s average with long tails (`repulsive_passk_kg_20261127/gen.log`).
- Q3 thinking with long contexts: ≈ 300–500 tokens/s (memory-bound batches of ≤ 24).
- CIFAR UNet: ≈ 300–400 image-NFE/s in batches of 512. Prior: 79,140 calls in about 270 s (`mf_sds_killgate2_20261127/kg2_main.log`).
- Butterflies-128: measure it; assume about 20–40 NFE/s.

### 8.2 GPU queue (serial, in this order; hours at the assumed rates)

| # | Run | Split | Approx. size | Est. h |
|---|---|---|---|---|
| 1 | G0 smoke: L1, L3, D1 | dev | §6 | 1.2 |
| 2 | D1 bank | dev | 1.67M NFE | 1.3 |
| 3 | L3 bank | dev | ~0.1M tokens | 0.2 |
| 4 | L1 bank | dev | ~3.6M tokens | 1.5 |
| 5 | L2 bank | dev | ~3.7M tokens | 2.5 |
| 6 | L5 bank (P1) | dev | ~1.8M tokens | 1.0 |
| 7 | L3b bank (P1) | dev | ~1.5M tokens | 0.6 |
| 8 | D2 bank (P1) | dev | ~0.15M NFE | 1.5 |
| 9 | L4 bank (P2) | dev | ~1.2M tokens | 0.8 |
| — | **FREEZE (H18 at the latest)** | | | |
| 10 | D1, L3, L1, L2 banks | test | as dev × 1.2 | 6.5 |
| 11 | Live arms: couple@d (L1, L3, L3b); full lattice (L3); antithetic and FK-SMC (D1) | test | ~2M tokens + 0.4M NFE | 2.5 |
| 12 | P1/P2 test banks (L5, L3b, D2, L4) | test | | 4.0 |
| 13 | entropy-branch (L1, P1) | test | ~1M tokens | 1.0 |

The total is about 25 GPU-hours, leaving about 15 hours of slack for failures, retries and the buffer.

### 8.3 CPU backlog (do these whenever a GPU job is running or a refusal code 75 occurs)

Ranked:
1. Theory proofs and check scripts (Phase 1).
2. Analysis of sealed dev runs.
3. Prefix Consistency descriptive analysis.
4. The replay engine (§5.4) with synthetic fixtures.
5. The prediction and freeze code.
6. Figures.
7. Allocator code, simulated against T10.
8. Report and skeleton drafts (no numbers until claims exist).
9. Prior-art memo (R5).

### 8.4 Descoping ladder (apply in order and log each step; never skip ahead)

1. Drop L4 if it has not started by H14.
2. Reduce D2 to 128 roots, or drop it if not done by H16.
3. Drop the entropy-branch arm.
4. Lower L2's cap to 3072 and set dev/test to 20/30 (these are the minimums).
5. Drop L3b.
6. Reduce bootstrap replicates to 1,000.

**Never:**
- reduce L1, L3 or D1 below their minimums;
- reduce K or B below the minimums for any cell that feeds a gate;
- drop the i.i.d. baseline, the coupling arm on L1/L3, the freeze, or any auditor check.

### 8.5 Time boxes (hard)

| Phase | Time box |
|---|---|
| B | 1.5 h |
| 0 | 3 h |
| Freeze | must happen by H18 |
| G2 | decided by H34 |
| G3 | decided by H40 |
| Consolidation | starts by H38 at the latest, whatever the state |

Within a phase, no single bug may consume more than 90 minutes.

---

## 9. Guardrails for GPT-6.2 (failure mode → mechanical defense)

### 9.1 Failure-mode table

| Failure mode | Defense in this run |
|---|---|
| Declares victory early or ends a turn with a plan or question | `check_done.py` is the only completion test. §0.7 suspends clarification questions. Every turn ends with a GPU job running *and* a CPU backlog item in progress, or a logged deliverable. |
| Claims PASS without CIs or raw outputs | Gates are computed only by `src/gates.py` from `PREREG_GATES.json` and sealed rows, and written to `analysis/gates/Gx.json`. R1 independently recomputes from raw rows (its own code, in `reviews/auditor/`). Verdicts recorded without the auditor's file fail `check_done`. |
| Silently shrinks n, K or depths, or weakens baselines | `rl_guard.assert_min` uses the pre-registered minimums. Manifests are hashed in the ledger. `--expect-rows` makes truncated runs FAIL instead of seal. The descoping ladder is the only legal way to shrink anything, and it is logged. |
| Changes metric, grader, cap or budget accounting mid-run | The grader and sampler hashes are stored in every row; analyses assert that a single hash value is present. Changes go to `DEVIATIONS.md`, all affected runs are re-analyzed, and the gate is marked AMENDED. |
| Loops on a broken script | `gpu_job.py` refuses a 4th attempt. Two fix attempts per bug class, then R2/R3 at max effort with a written root-cause note. A 90-minute cap, then the ladder or the backlog. |
| Hallucinates conclusions from stale logs | Analyses read only sealed runs of this weekend (`RUNS/runs/`). Prior receipts are cited by path as "prior". `verify_claims.py` ties every reported number to a JSON key. |
| Peeks at test outcomes, or tunes on them | Test banks do not exist before the freeze (§6, Phase 3). Runners never print test metrics. The freeze hash is in the ledger before test work. `check_done` checks the validation file's mtime and the hash it cites. |
| Fake bound-satisfaction, i.e. reporting only arms that fit | The bound-only families are fixed in `PREREG_GATES.json`, and every live arm that ran must appear in `validation.json`. R1 compares the run index against `validation.json`. |
| Context loss after compaction | §0 plus `STATE.json` plus the latest `LEDGER.md` block are re-read after compaction. Noisy output is summarized by scripts; never `cat` files of more than 200 lines (tool output is truncated at 10k tokens). R4 summarizes logs. |
| Concurrent edits by subagents | Subagents are read-only except for their own `RUNS/reviews/<role>/` folder. Only the main agent edits code, state, the ledger, manifests and the theory file. Subagents never launch GPU jobs or any CPU job longer than 10 minutes. |
| GPU collisions or a full machine | The `gpu_job.py` lock, busy-process refusal, RAM/disk guards, the heartbeat and the timeout. Finished jobs release the lock. `STATE.running` lists only your PIDs. Before H44, confirm that none of your processes is left. |
| Renamed rerun of a dead idea | `GRAVEYARD.md` plus a mandatory distinctness note in `IDEAS_PARKING.md` for any arm not in this plan. |
| Over-auditing (the opposite failure) | One independent audit per gate, one red-team pass per theorem. No third opinion unless the first two disagree. |
| Turning a null into a "trend" | The language rules in §9.5. Holm correction. Effects inside the CI are reported as null. "Directional" is used only under G2 PARTIAL. |

### 9.2 Turn protocol

- **Start of every turn:**
  1. `python3 experiments/resolution_law/tools/check_done.py --status`.
  2. Read the latest `LEDGER.md` block.
  3. Check the heartbeat of any running job (`RUNS/runs/<id>/heartbeat`; a heartbeat older than 3 minutes while the process is alive means investigate; a dead process without SEALED means FAILED, then the retry policy).
  4. If the GPU is idle and the queue is non-empty, launch the next job first.
- **End of every turn:** `STATE.json.next_action` names one concrete command or file, and the ledger is current.
- **Waiting:** never use a blind `sleep` longer than 300 s. Prefer backlog work, and check the heartbeat between tasks.

### 9.3 Subagents (spawn explicitly; all read-only outside their own review folder)

| Role | Reasoning effort | When to spawn | Output |
|---|---|---|---|
| R1 auditor | max | Each gate (G0–G3), the freeze, and the final sign-off | `reviews/auditor/Gx.json` = `{gate, agree, recomputed_values, discrepancies, files_read}`; `FINAL_SIGNOFF.json` |
| R2 theory red-team | max | Every theorem before tagging; K1 and K2 | `reviews/redteam/Tn.md` with counterexample attempts and verdict |
| R3 code reviewer | xhigh | Before the first launch of each new runner; on K2 | `reviews/code/<runner>.md` covering leakage, budget accounting, stopping times, remaining cap, seeding |
| R4 log summarizer | medium | Whenever a log exceeds 200 lines | `reviews/summaries/<run>.json` |
| R5 prior-art scout | high, web search | Once in Phase 1, once more before the write-up | `reviews/prior_art/memo.md` with links; tests the novelty of T1, T3, T5, T6 and of the "diagonal" framing |

Spawn template, prefixed to every subagent task:

> You are read-only. Do not modify any file outside `results/local_runs/resolution_law_20261128/reviews/<role>/`. Do not launch GPU jobs or any job longer than 10 minutes. Recompute from raw sealed rows with your own code; do not trust the main agent's numbers. Return exact file paths, values and any disagreement.

The main agent keeps only hypotheses, decisions, gate verdicts and state in its own context.

### 9.4 Resource hygiene

- GPU jobs only through `gpu_job.py`.
- CPU jobs: `nice -n 10`, with `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` ≤ 4 while a GPU job runs (≤ 8 otherwise).
- Delete only what you created inside `RUNS/`, and only after it has been superseded and logged.
- Large intermediate tensors are not kept. Banks store features, token ids and outcomes, not images or KV caches.
- Disk: alarm at 40 GB free; stop launching at 20 GB.

### 9.5 Statistics standard

- Paired problem-cluster bootstrap with 2,000 replicates; 95% CIs everywhere.
- Holm correction across the per-cell "beats i.i.d." claims.
- Report the minimum detectable effect before each test run.
- "No effect" means the CI contains 1 (or 0); never "trend" or "marginal".
- Seeds are recorded per row, and every number is reproducible from `RUNS` by one command listed in `FINAL_REPORT.md`.

### 9.6 Hard blockers (the only reasons to stop and wait for the user)

1. Both the MLX and torch-MPS inference paths are unusable after the full fix policy.
2. Free disk is below 20 GB and cannot be recovered from your own files.
3. The only way forward would delete or overwrite frozen or foreign data, or kill a foreign process.
4. A required step needs a paid API, cloud, Kaggle, an upload, or a git commit.
5. A frozen input's hash mismatches and cannot be explained.

Before stopping, write `BLOCKED.md` (what, evidence, what you tried, the exact command the user should run). Keep doing whatever CPU work is still authorized.

### 9.7 Where deep reasoning is required

- **R1 or R2 at max:** every gate decision, every root-cause diagnosis after 2 failures, the design of the freeze, and any K-branch.
- **Main agent at xhigh:** routine work.
- Write a short decision memo into the ledger block for every gate. The memo states the evidence, the alternative explanations considered, the verdict, and the action taken.

---

## 10. Deliverables and "done when"

`python3 experiments/resolution_law/tools/check_done.py` checks:
1. the `PREREG` hash;
2. that `RL_RUNS_ROOT` is unset;
3. that no running processes or lock remain;
4. that every sealed or failed run has a ledger entry;
5. that `claims.json` verifies;
6. gate verdicts in the allowed sets, each with an evidence file and the auditor's agreement;
7. at least 6 `[PROVED+CHECKED]` theorems with existing check scripts, plus a red-team folder;
8. an `atlas.json` with at least 4 cells (the G1 verdict records whether 8 were reached);
9. the freeze, its ledger hash, and a `validation.json` that cites it and was written after it;
10. `FINAL_REPORT.md`, `PAPER_SKELETON.md` and `RESEARCH_QUESTION_PROPOSAL.md`;
11. at least 3 figures;
12. `FINAL_SIGNOFF.json`.

A terminal KILL uses `--terminal-kill`.

---

## 11. Appendix

### 11.1 Layout

```
WEEKEND_MASTER_PLAN.md              this file (read-only for Codex)
AGENTS.md                           short pointer + integrity rules (read-only for Codex)
experiments/resolution_law/
  PREREG_GATES.json  STATE.json  LEDGER.md  ASSUMPTIONS.md  DEVIATIONS.md  GRAVEYARD.md  IDEAS_PARKING.md
  CODEX_GOAL_PROMPT.md  manifests/  src/  tests/  tools/{gpu_job.py, rl_guard.py, check_done.py, verify_claims.py}
  claims.json  FINAL_REPORT.md  PAPER_SKELETON.md  RESEARCH_QUESTION_PROPOSAL.md  (written in Phase 6)
results/local_runs/resolution_law_20261128/            (RUNS)
  runs/<RUN_ID>/{job.json, rows.jsonl, heartbeat, stdout.log, stderr.log, SEALED|FAILED}   runs/job_index.jsonl
  archives/  analysis/{atlas, gates, predictions, validation, allocator, exploratory, figures}  reviews/{auditor, redteam, code, summaries, prior_art}
theory/proofs/resolution_law.md
```

### 11.2 Schemas

- **LLM row:**
  ```
  {cell, split, problem_id, base_id, tau, kind: fresh|base|cont|resolved, cont_id, prefix_len, gen_len, finished,
   truncated, answer, correct, seed, sampler_hash, grader_hash, prompt_hash, prefix_sha}
  ```
- **Diffusion row:**
  ```
  {cell, split, root_id, step, kind, cont_id, features{...}, events{E1: 0/1, E2: 0/1}, seed, nfe_spent, nfe_total}
  ```
- **Manifest:**
  ```
  {cell, split, problem_ids_sha, model_path, model_sha (index file), sampler, cap, B, K, depths, seeds_rule,
   expect_rows, grader, created_utc}
  ```
- **Gate JSON:**
  ```
  {gate, prereg_sha256, inputs: [run ids + rows_sha256], checks: [{name, value, threshold, pass}], verdict,
   computed_utc}
  ```

### 11.3 Launch pattern

```sh
cd ~/paper_project/ICML_2027
MLXPY=results/local_runs/ancestry-budget-20261125/mlx_env/bin/python
python3 experiments/resolution_law/tools/gpu_job.py --run-id L1_bank_dev_v1 --max-hours 3 --expect-rows <N> -- \
  env PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader \
  $MLXPY experiments/resolution_law/src/llm_bank.py --manifest experiments/resolution_law/manifests/L1_dev.json --resume
# exit 75 = refused (BUSY/LOCKED/LOWMEM/LOWDISK/EXISTS): not a failure; do backlog work, retry later.
```

### 11.4 Prior receipts worth reproducing as golden checks (never as results)

- Thought Anchors early variance ≈ 0 for the first 10 chunks (`claude-cutoff-restart-20261125/early_variance.log`).
- Prefix Consistency inheritance: the same wrong answer at 24–62% with a 75% prefix, versus 2–11% fresh (`claude-cutoff-restart-20261125/inheritance.log`).
- Countdown engineering control: lattice +2.97 pp at pass@8 (`results/prefix_sampling/README.md`); different format and model, so it is context only.

### 11.5 References to cite and position against

2506.19143 (Thought Anchors), 2510.27484 (Thought Branches), 2606.13603 (commitment boundary), 2609.03436 (Bulut), 2510.20272 (PRM tree-search limits), 2603.21162 (Gumbel tree search), 2607.01179 (QuasiMoTTo), 2610.13653 and 2608.14420 (power-sampling critiques), 2610.08652 (rare-event diffusion SMC), 2605.30991 (PATHS), 2604.06779 (VASR), 2607.04780 (SMC-guided diffusion guarantees), 2609.37227 (IPG), 2611.28654 (Stein guidance), and Brown et al. 2024 (Large Language Monkeys: coverage scaling).
