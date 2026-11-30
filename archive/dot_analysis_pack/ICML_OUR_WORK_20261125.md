# ICML 2027 project: complete record of the work done so far

Compiled 2026-11-25, 08:25–09:10 EST, from a read-only pass over the work M4 Max copy `~/paper_project/ICML_2027` (GitHub `misaya-yang/ML_Research`, public), the gitignored `results/local_runs/` on the M4, and the box folders `/workspace/powermh-pilot` and `/workspace/powermh-wall`. I read the documents and receipts. I did not rerun experiments. Where I computed a number myself from a raw file, I say so.

**Scope.** This file records what was done. It does not recommend what to keep, archive or delete, and it does not rank directions. Where documents disagree with each other, I note the disagreement as a fact.

**Paths.** `repo/` means the M4 repo root. `LR/` means `repo/results/local_runs/`, which is gitignored and exists only on the M4. `BOX/` means `/workspace/` on the box.

---

## 0. Repository state and housekeeping facts

### 0.1 Git (M4, checked at 08:23 EST)
- Branch `main`. HEAD `fe40af4`. 0 ahead and 0 behind `origin/main` after a fetch. **The working tree is clean.** Ignored paths: `experiments/first_answer/panels/`, `experiments/first_answer_localized/dev24.json`, three `__pycache__/`, `numeric_receipts/` (1.5 MB), `results/local_runs/` (26 GB), `results/model_cache/` (2.3 GB).
- The briefing assumed the Codex and Claude edits were uncommitted. That is out of date: they were all committed and pushed. All commits after `ffa0e90` carry the author identity `Misaya Yang <misaya.yang@hejazfs.com.au>`:

| Commit | Time (EST) | Content |
|---|---|---|
| edae32d, 1a52228, f513623 | 11-22 06:48 / 10:08 / 20:18 | First commit; notes and audits; first-passage theory and robust audit (author `misaya-yang` noreply) |
| ffa0e90 | 11-23 02:17 | dots English translation of documentation, plus reproducibility sources |
| 595cbd4 | 11-23 20:11 | **Codex and Claude 11-23 work.** `first_answer/` (whole pipeline, frozen configs), `first_answer_localized/`, `check_lazy_mh.py`, `compare_serving_budgets.py`, `last_mark.py`/`marked_horizon.py` edits, `powermh_lazy_pilot.py`, `powermh_mbpp_pilot.py`, `replay_powermh_headroom.py`, `summarize_mbpp_pilot.py`, `oral_plan_claude_20261123.md`, `first_answer_steering_20261123.md`, `pro_jupyter_summary` edit, `forward_search.md` edit, `certified_thinning.md`, `lazy_power_mh.md`, `one_sided_first_hit.md` edit |
| b81bc43 | 11-24 07:11 | Speculative MH study: `experiments/speculative_mh/*` (engine, runners, 6 tests, panels), note and proof `speculative_first_passage` |
| 59bb6cc | 11-24 22:20 | Evidence reorganisation: `RESEARCH_INDEX.md`, `results/evidence/{single_pass.md,local_screening_snapshot.json}`, `results/first_passage/mbpp56_audit/` (code, raw, reference, SHA256SUMS), `check_three_vote_sampling.py`, `summarize_local_evidence.py`, .gitignore additions |
| 6af657d | 11-25 00:59 | **Main-line switch.** `RESEARCH_QUESTION.md` rewritten to "when should a frozen decoder branch or restart"; the old first-hit question moved to `paper/research_notes/first_hit_research_question_20261123.md` |
| fe40af4 | 11-25 08:05 | Claude's prefix-sampling theory and verified Mac experiments: `experiments/prefix_sampling/{e1p,transfer,archive}`, `results/prefix_sampling/*` (59 files, +5,172 lines), `theory/proofs/prefix_sampling.md` |

- Pro notebooks: `*.ipynb` is gitignored. RESEARCH_INDEX says the old Jupyter notebooks were cleaned up and are not reproduction entry points. Two Pro source notebooks are still on the M4: `LR/semantic-decoding-feasibility-8ds62rrm/Findings.ipynb` and `LR/first-proof-study-20261123/ICML2027_First_Proof_Current.ipynb`.
- Frozen directories `results/{disclosure,ewt,finite_state,diagnostics,pro}/` are unchanged; git shows no diff.

### 0.2 Actions I took (the only writes)
- **Wall-clock sync done.** I copied `BOX/powermh-wall/out` to `LR/POWERMH-wall-20261123-7d3a/`. It is a new directory with 29 files, and the tarball's sha256 matched (`8a02ebc3…`). Nothing was overwritten and nothing was committed. It is ignored by git, so git status is still clean.
- I briefly created four temporary bundle files `LR/.audit_*` on the M4 so I could copy text to the box, then deleted them. Local copies for reading are under `BOX/icml_audit/src/`.

### 0.3 Processes running on the M4 at 08:23 (I touched none of them)
- PID 78719, started 07:29: `ancestry-budget-20261125/mlx_env/bin/python -u e1p_sampling.py collect --arm iid --formats F2`. This is the **E1-P F2 IID collection**. The log showed 1,760/2,048 samples at last read. `e1p-20261125/STATUS.md` says a finisher (`finish_e1p.py`) is waiting on the IID collector.
- From Monday 11-23 (07:00–11:00), still alive: `first-proof-study-20261123/goedel-device/{goedel_original_budget.py (state T = stopped), goedel_challenger.py, official_last_shard.py, original_budget_with_device_lease.py}`, `verify_m4_decode.py`, and `paired-feedback-8b/power_smc/dispatch_power_smc.py --start-rank 1 --end-rank 32`. They show near-zero CPU. They are leftovers from the Goedel first-proof study.

### 0.4 Size of `results/local_runs` (26 GB)
The largest are `first-proof-study-20261123` (20 GB: Goedel zips, `bank367k.zip`, weights in `goedel-device/`), `pgcd-finite-policy-20261124` (2.9 GB), `ancestry-budget-20261125` (2.3 GB: the MLX env and Qwen3-1.7B 4-bit), `X9b-20261122-022f` (103 MB), `powermh-native-73eddb4b` (105 MB) and `native-firstpass-1qr7b1va` (76 MB). All 66 entries are listed in §9.

---

## 1. Timeline of research lines

| Dates | Line | Who led | Status now |
|---|---|---|---|
| ≤11-22 | **A. Cold-start IMH auditing** (two-resource frontier, Γ bound, disclosure) | Pro (GPT) theory, Claude theory, experiment agent X-series | Kept as a separate theory track. Claude's oral plan says "separate venue" |
| 11-22 to 11-23 | **B. Exact first-hit / first-passage acceleration** (carrier jumps, QW15, one-sided last-mark, forward search, MBPP56 Power-SMC certificates, coloring) | Codex, Pro, experiment agent | Was the main line from 11-23 until 11-25 00:59. Now "retained for provenance, not an active research track" |
| 11-23 | **C. PowerMH exact early rejection and certified thinning** (Claude oral plan) | Claude theory; box Kaggle runs; M4 native runs | R0 headroom measured. Wall-clock run partial (12/40). The value gate failed on MATH (see D and §4.6) |
| 11-23 to 11-24 | **D. Speculative first passage** (coin-conditioned cap) | Claude | Characterised plus a negative result. Coin cap saves 0.08% of rows |
| 11-23 | **E. First-answer steering at requirement forks** (FLEC), then execution-localized forks | Codex/Claude (experiment agent) | G1 failed. Localized forks: 15/24, the same as the draft; direct retry 16/24 |
| 11-24 | **F. Mechanism audits and side probes**: P-GCD, cached/verification decoding (1.41×), MATH cap continuation, LiveCodeBench 71,400-candidate selector replay, Goedel first-proof, miniF2F, DMS/Consilience prior art | Experiment agent (Codex/GPT), Pro | Recorded mostly as negative or boundary results |
| ≤11-24 | **G. Zero-training single-pass sampling** | Pro / experiment agent | Negative: did not beat Min-p |
| 11-24 to 11-25 | **H. Prefix restart / branching / correlated (lattice) sampling** (Claude audit; E1-P) | Claude design, Codex execution | **Current main line (RESEARCH_QUESTION, 11-25).** E1-P main experiment in progress (F2 IID collecting) |

---

## 2. Line A: cold-start IMH auditing (the oldest theory line)

### 2.1 Question
Take a fixed independent Metropolis–Hastings chain started from its proposal Q. Burn in b steps and average t states to get A. When is the ordinary time average's expected MSE below half the target variance? Formally, certify G = E[(A−Ph)²] − ½Var_P(h) < 0 from p independent target (P) draws and q proposal scores S = Z·dP/dQ with an unknown scale Z. False certification is allowed with probability at most δ whenever G ≥ 0, and power must be at least 1−δ whenever G ≤ −ε. Sources: `paper/research_notes/research_brief_zh.md`, `pro_result_zh.md`, `roadmap_zh.md`, `experiments/EXPERIMENT_PLAN_zh.md`.

### 2.2 Theory (all in `theory/proofs/`)
- **Pro moment frontier** (`pro_moment_frontier_original.md`; status: proved by Pro, archived). Assumptions: t ≥ 4, 0<r<1, δ ≤ 0.1, E_Q min(1,W) ≥ 1/8, E_Q W^{1+r} ≤ M, 2(32L)^r ≤ M ≤ K^r/2, ε ≤ M/(2000K^r), with L=b+t and K=q/p. Result: an auditor exists iff p^{1−r} q^r ≍ M ε^{−2} log(1/δ), up to absolute constants. The upper bound uses truncated two-source centering, Ph = θ + P[(1−g)(h−θ)] with θ = Q(vh)/Qv. The lower bound uses a three-group weight construction (low, 32L, K) calibrated to the true cold-chain threshold. Stated novelty boundary: Smith–Tierney (exact IMH kernel), Hesterberg/Veach, Meng–Wong and Zhang et al. ICLR 2025 are prior work. The new part is the executable finite-sample certificate at unknown scale together with the matching lower bound.
- **Fixed-overlap resource frontier** (`cold_risk_bound.md#fixed-overlap…`). With N = ε^{−2} log(1/δ)/v, the necessary and sufficient conditions are n_P + n_Q/T ≳ N and n_Q ≳ N/T². Proposal-only auditing needs about TN rows. The mixed certificate needs about N target rows plus N/T² proposal rows, so the saving factor is of order T at equal row prices.
- **Cold-start risk bound** (`cold_risk_bound.md`). Lemma H (height representation, exact), Lemma D (cold-law domination, constant 4, numerically 1.93), Lemma R (R_Q(b,t) ≤ 44 Γ_t, numerically ≤1.45), Lemma R′ (≤1520 Ξ, numerically ≤1.36), Proposition N, Theorem S (startup-label witness). Open: the band ε²/Γ_t ≲ ρ_B ≲ ε/max(ρ,ρ_B), Step-2 constants, and a literature check against Smith–Tierney 1996 and Wang 2022.
- **Fixed-target power** (`fixed_target_power.md`). Closed-form optimal certification power at a fixed target quota, plus an equality counterexample (a four-step fair binary chain where the power cap persists).
- **Two-source long-horizon frontier** (`long_horizon_two_source_frontier.md`). Centering, dynamics and normalization are distinct necessary constraints. Dynamics witness: the largest weight can move to 3T at the half-variance threshold. Verified by exact rational gridding (risk >0.5035 → <0.4962, derivative < −0.0922).
- Also: `three_channels.md`, `variance_scaled_floor.md`, `small_overlap_joint_frontier.md`, `tail_profile_frontier.md`, `fixed_target_extensions.md`, `normalization_disclosure_half_variance.md`, `normalizer_estimation_black_box.md`.
- **Novelty audit** (`theory/related_work/literature_review.md`, 11-22). Brown 2026 (§6 Thms 7–8, hidden-set IMH diagnostics), Deligiannidis et al. (Thm 3.1), Smith–Tierney/Wang, Chatterjee–Diaconis, Block–Polyanskiy, Meng–Wong and Micaletto 2026 ("Overlap, Not Moments") are all adjacent. The defensible new message is that revealing a common scale changes the joint resource frontier without changing the IMH kernel.

### 2.3 Experiments
**Frozen CPU results (Pro, `results/pro/`, `results/disclosure/`, `results/ewt/`, `results/diagnostics/`, `results/finite_state/`):**
- Finite-state family, full frozen quota grid (1,920 safe / 1,920 unsafe), counted as certified / false / abstain: two-source 116/0/3,724; ordinary replay 181/2/3,657; highest-mark 104/80/3,656. In the theorem regime √(pq)=2²³: 0/0/192, 2/1/189, 3/3/186. At 2³²: 96/0/96 vs replay 81/0/111. At 2³⁶: both 96/0/96. GUM held-out (16 safe), p=32, q=65,536: 0/0/16, replay 2/0/14.
- 32 old EWT failures under four oracle settings (none / target mean / normalizer / both): virtual jumping certifies 0/0/2/7, replay 24/32/24/32.
- 16 near-threshold HMM tasks (8 safe / 8 unsafe): replay 3/8, accepted-P 6/8, rejections 7/8, scale interval 8/8, zero false certifications. A white-box HMM DP decides all 16 without sampling.
- GSM8K temperature crossover 0/8. Adding target samples certified 114/127 safe windows.
- Failure case: GUM_news_nasa-40 with mild proposal, max weight 1.011861, true risk 0.064149. It needs a mean interval inside [0.548738, 0.973581]. The new method gave [0.533822, 0.963096] and replay [0.580522, 0.949134]; the lower endpoint flips the decision. Supplying the exact θ makes 16/16 pass; supplying the exact target residual makes only 1/16 pass.
- Pro's assessment (`pro_result_zh.md` §3): "potentially suitable as a theory main result for ICML; current evidence does not establish an Oral-level practical algorithmic advantage."

**Experiment-agent X-series, 11-22** (`LR/STATUS_zh.md`; configs frozen with sha256; code in `experiments/audit_lab/` and `experiments/audit_ext/`):
- P1 fail (X1a normalized ratio 1.043 vs threshold 4; c* ratio 2.000 vs 8; q cap truncated 16 and 26 points). P2 not run (too few points; right-segment slope +0.429). P3 fail (3/30 cells within 3 MC SE). **P4 pass** (slopes −1.000 / −2.004). **P5 pass** (known-Z power 1.0; unknown-Z max 0.05). P6 fail (gap slopes −0.318/−0.195/−0.320/−0.473 vs −0.233/−0.400). **P7 pass**.
- P8 synthetic part pass: 441 unsafe instances, 10,957,600 unsafe trials, 0 false issues, 95% CP upper bound 3.4e−7. The LLM part was not run.
- P9 fail (1/9 design points). **P10 pass** (slopes 0.931–1.046). **P11 pass** (max R/Γ_t 1.534 over 8,400 cases, far below 44). P12 not run (the frozen slope set was empty; the inconsistency between plan and theory was flagged before the run).
- P13 fail: 73/868 cells. Of these, 40 are float64 rounding (confirmed with 60-digit mpmath) and 33 are infeasible worlds. The criterion was not changed.
- P14 fail: 211 rows failed only the 1e−12 tolerance, from double-precision accumulation. X11b was "pass after correction": the frozen code had the ratio inverted, the result was recomputed from raw columns, and the frozen run was not overwritten.
- Kaggle: X0 SMOKE plus X0 full (GPT-2, 12/12 prefixes pass, head mass 0.0241); X0 with Qwen2.5-1.5B-Instruct (12/12 pass, but none of 98,304 samples emitted EOS, so the length channel was constant). X4 SMOKE done; full X4 never submitted; X9 bank part not run.

**Status.** Not active for ICML. Claude's oral plan puts it in a separate venue. No new runs after 11-22.

---

## 3. Line B: exact first-hit / first-passage acceleration (main line 11-23 to 11-25)

### 3.1 Question (now `paper/research_notes/first_hit_research_question_20261123.md`)
Take a useful but expensive verifier-guided search. Using only information that is actually available and affordable at runtime, can we skip parts of the search while **exactly** preserving the first verified answer, the logical stopping time and failure at the deadline? And at the same physical budget, does this deliver correct answers that the strongest cheaper alternative misses? There are three gates, in order: (1) value on the same workload; (2) what can be skipped, with a coverage proof, priced conditional draws and a lower bound; (3) a budget decision that changes on the same real task.

### 3.2 Theory
- **First passage core** (`first_passage_core.md`). The setting is K = αP + (1−α)R with a carrier D ⊇ E of known mass d, conditional draws from P|D and a reverse kernel R*. Activating blocks with probability dL and checking earlier hits backward gives exactly the same (τ, Z). For d ≤ α/4, expected carrier draws ≤ 1/(γU). Active-set caching preserves the paid verification ledger. Counterexample: without a reverse kernel, a forward witness gets the marginal age law but not the joint with prefix cost (three-cycle example). Lower bound: Θ(w_R/α + w_E/γ + min(w_R,w_E)/(αγ)) in a hidden fast/sticky reversible family. Label-uncertainty certification: the worst case over one erroneous positive label is s − max_x ℓ_x.
- **One-sided first hit / last mark** (`one_sided_first_hit.md`, Codex; edited in 595cbd4). Draw J from the "last 1 among B Bernoulli(c_i) marks" law. Run steps 1..J−1 natively, then make one amplified final step with subkernel H/c_J. The identity (1−R_i)F_i + c_i R_i (F_i/c_i) = F_i gives exactness. The last-mark law is forced (a uniqueness argument). Exact cost identity: saving = Σ_i R_i E[1_{L_i} 1_{A_i∉D_i} W_i]. **Matching minimax query lower bound** Σ_i a_i[1 − Π_{j≥i}(1−c_j)]. With unit prices and constant c, the minimax number of calls is B − (1−c)[1−(1−c)^B]/c, so for long B the guaranteed saving is only about (1−c)/c calls. Exact rational checks are in `experiments/first_passage/last_mark.py` and `marked_horizon.py`.
- **Marked forward horizon** (`marked_forward_horizon.md`): an explicit mark coupling when the complement can also be sampled.
- **Stopped weighted ranking** (`stopped_weighted_ranking.md`): Gumbel-key optimistic order with dedup and a budget of B checks. Instance-wise read-probability optimality. Exhaustive check over 8,640 instances.
- **Forward first-hit witness** (`forward_first_hit_candidate.md`): matching paid-query bounds for two-step blocks only.

### 3.3 Experiments (exact config → numbers → paths)
1. **QW15 IMH carrier jump, WikiText title/year JSON task.** Qwen2.5-1.5B-Instruct with chat template, private Kaggle 1×T4, fp32 shim with float64 CPU sampling.
   - `LR/QW15-full-20261122-a312` (config sha frozen, 1,463.5 s). The GPT-2 arm was infeasible (0/16 legal). Qwen with chat template: calibration on 6 year items passed (35/36 legal, 30/36 hit).
   - 6-item hold-out (12 trajectories): scored jump used **604 extra token-logit rows vs 748 for the exact lower-bounded baseline (−19.3%, gate ≥15%: pass)** and vs 14,866 for chronological replay (−95.9%). Lazy service lower bound 0.968, pass.
   - **30-item paired hold-out** `LR/QW15-holdout30-20261122-b7e1` (Kaggle `mingjieyang1/imh-qwen15-holdout30-20261122-b7e1` v1, 3,873 s; config sha `cf7eb265…`, items `2f63a11a…`, `analyze30.py` `ef532a0c…`): 60/60 pairs have identical outputs and verification ledgers (C1 pass). **Jump 1,816 rows vs strong baseline 2,134 rows = 14.90% saving, paired bootstrap 95% CI [9.63%, 20.20%]. Gate C2 (≥15%) failed by 0.1 point.** Per item: median 14.8%, IQR [0, 22.9]%, 16/30 positive, 14/30 zero, none negative. vs chronological replay: 71,831 → 1,816 (−97.5%). qD per item 0.0102–0.0316.
   - Critiques: a source-text rule solved all six WikiText dev items with no model forwards, so the task has little value (Pro summary). Claude's oral plan: "task value… attainability still open"; the mapping to `native_clock.py` is unconfirmed because that source is not in the repo.
2. **MBPP 4-task lazy ranking** `LR/native-lazy-rank-S5L57I/paired.jsonl`. Full vs lazy: same program, slot and verification order; decode positions 869 → 842 (all 27 saved on task 76); 26.37 s vs 19.65 s, while an earlier compact implementation took 14.32 s. The repo says this supports position savings, not wall-clock.
3. **24 held-out MBPP weighted-order replay** (`LR/first-passage-budget-sweep-uKKOHH/`, `analyze_population_ledger.py`). 4 particles: 12/2/10 at ≥6,882 positions (optimistic). 64 particles: 14/1/9 at ≥46,790. Greedy + 1 retry: 12/2/10 at 5,806. Greedy + 2 retries: 14/2/8 at 6,837. At none of the 70/72 budget breakpoints does either weighted construction exceed the strongest direct strategy.
4. **MBPP56 Power-SMC fixed-order K4 replication** (Pro/experiment agent; `LR/native-firstpass-1qr7b1va/feedback_policy_v2/population_replication56/`; tracked audit in `results/first_passage/mbpp56_audit/`). Qwen2.5-1.5B, 64 Power-SMC particles, up to 4 distinct programs checked in slot order. All 3 exact implementations preserve the order on 56/56. All give **35 correct / 6 wrong / 15 abstain**. Positions 128,459 → 108,641 (−15.43%). Warm serial time **391.333 → 323.276 s**. Eight-lane direct: 35/9/12 at 27,627 positions and 361.29 s. Six cached serial retries: 35/9/12 at 21,743 positions.
   - Deadline table: at 4 s, cross-checkpoint 13/1/42 vs best direct 28/5/23; at 8 s, 32/5/19 vs 32/6/18; at 16 s, 35/6/15 vs 34/9/13.
   - No sustained joint win over both baselines at the preset deadlines. Two exploratory windows, [8.21, 9.57) s and [10.78, 10.92) s, show a +1 lead. Task 206 is the post-hoc delivery example (8.217 / 8.031 / 7.353 s).
   - Reader-independent part: 32 tasks' ancestry is fixed before any K4 scan, accounting for 14,058 decode positions and 556 calls (11.49% / 11.45% of Full). Task 468 saves 305 positions but runs slower (kept as a counterexample).
   - Post-hoc EvalPlus check on 22 comparable tasks: fixed K4 and 3- or 8-retry direct all 16/4/2.
   - Pro theory: a four-probe counterexample gives a **27.62% (57344/207617) query-probability lower bound**: a known losing particle can't always be skipped because of resampling.
5. **Population comparisons** `LR/first-passage-population-gqmuRU`, `…-comparison-OmOnKa` (README, audit JSONs): earlier screens feeding the item above.
6. **Graph colouring / ConsFormer** (`LR/native-consformer-coloring-KktUmH/README.md`, `LR/tabucol-consformer-20261123-full/summary.json`). Native carrier mass 0.51 at p=0.3, so the one-sided saving is ≤0.961 final calls, and a stronger tail certificate saves ≤12.05 forward calls on average over 1,200 official n=200, k=10 graphs. A classical TabuCol control solved 209/1,200 (17.42%) in 31.45 s, versus 11.92% single-chain and 15.00% multi-start reported for ConsFormer. 593 graphs have certified 11-cliques. Conclusion recorded: there is little practical room.
7. **IMH early screens** (Pro summary). No exclusive correct rescue on 64 new MBPP proposal tapes at a 3-proposal cap: 0 equivalent rescues, 0.1439 equivalent losses.
8. **Finite-archive 14× joint certification** (`results/first_passage/README.md`).
   - The original 9× / 95% claim was **retracted**: one "correct" label was wrong, and the true joint pass rate is 93.1125% (upper 93.2474%).
   - At 14× (chosen on a prespecified grid, confirmed once with 500,000 replays, allowing 1 extra false positive among 540 positives), the worst case is 95.3382% [95.1776, 95.4944]. The product of marginals gives 94.1380%, which leads to the opposite decision.
   - Forward and exact-jump runs both certified >95%: 95.3960% and 95.3376%. Residual transition queries fell 56,771,070 → 33,774,514 (−40.51%).
9. **miniF2F** (`LR/native-minif2f-verdicts-1oKCRy`). 244 tasks: letting a first draft complete added 1 theorem (157 → 158). A no-model algebraic control also proved it, and the hint procedure scored 0/42 on a hard subset.
10. **Goedel first-proof study** (`LR/first-proof-study-20261123`, 20 GB, notebook only). Of 992 archived Goedel-Pset requests, 508 succeeded on the first attempt and 577 by eight. There are 82 SMT/SlimCheck refutations, 101 with extra checks; the extra 19 are all eight-attempt failures. The jobs are still listed as running (§0.3) and are not counted as finished.

### 3.4 Reviews and critiques received
- `forward_search.md` research conclusion: exact under the forward interfaces, with matched lower bounds. MBPP shows reduced work and individual deadline crossings but no population-level gain at equal work. Colouring leaves little room.
- Claude oral plan §1: these are real results that did not clear every bar. It notes that the one-sided terminal-step bound gives only 0.961 calls on colouring, and that QW15 missed the gate by 0.1 point.
- Speculative note §4: the 56-task 15.43% result tying the best direct retry at 8 s is consistent with C5. An exact accelerator cannot deliver answers its policy does not find.
- `research-mechanism-audit-20261124/Findings.md` (experiment agent, 11-24, in Chinese) says the main mistake of the earlier days was optimising self-built locators, samplers and contracts before proving what strong existing methods lack, and then treating local runs as research results.

**Status.** Moved to provenance on 11-25. RESEARCH_QUESTION says: keep its verified receipts; don't extend native SMC acceleration or CompletionDebt.

---

## 4. Line C: PowerMH exact early rejection and certified thinning (Claude, 11-23)

### 4.1 Idea
In power-sampling MH (Karan & Du, arXiv 2510.14901; PreSTO eq. 6), the proposal suffix's per-token factor is Z(h) = Σ_v p^α ≤ 1 when α ≥ 1. The running log-ratio therefore only decreases as tokens are generated. Draw U first and stop generating as soon as the running bound drops below log U + Φ. Every accept/reject decision and every chain state is preserved.

### 4.2 Theory
- **`theory/proofs/lazy_power_mh.md`.** Status: proof written, exact rational check passes, the user re-derived the core independently, and a human line-by-line check is pending.
  - Proposition 1 (pathwise identity of lazy and eager steps under shared U and position-indexed uniforms).
  - Rényi form: log Z_α(h) = −(α−1) H_α(p(·|h)), so the MH test compares accumulated Rényi entropies.
  - A within-response cut variant uses the bound B_j = exp(S_j−Φ)·n/(c+j+1).
  - Read-probability lower bound in the token-reveal model with additive prices, under the full-trajectory-law contract.
  - Not claimed: final-answer-only contracts, batched per-call pricing, white-box access.
  - Prior art: early rejection (Solonen et al. 2012), thinning, delayed acceptance.
- **`theory/proofs/certified_thinning.md`** (drafted 11-23; human check pending).
  - Theorem 1: the read rule R* (pay for unit u iff it is reached and the pre-drawn coins lie in the cap event) is pathwise ledger-exact under (M0) miss-oblivious updates, or under (M1) stopping only when no future delivery is possible. Expected cost Σ a(u) Pr(E_u).
  - Theorem 2: if the cap is attainable at u, every exact simulator pays for u with probability at least Pr(E_u), and TV(L_I, L_I′) = Pr_I(E_u).
  - Cap sources are score monotonicity and syntax/action carriers. The instance table is in §4.
  - Boundaries with witnesses: output-only contracts (270/270 strict gaps, up to 63.7%); normalization-coupled SMC (the 27.62% witness); batched or white-box costs.
  - Open: IMH carrier attainability; an output-only simulator cheaper than R*; across-checkpoint SMC matching bound.
- **Checker** `experiments/first_passage/check_lazy_mh.py`, exact rationals: 33 models, 270 units, read probability = trajectory TV on every unit, final-state TV strictly smaller on all 270, 0 pathwise mismatches.
- **Oral plan** `paper/research_notes/oral_plan_claude_20261123.md`, revision 2.
  - Main line unchanged (first passage). PowerMH early rejection is the top experiment. The existing results become instances of certified thinning.
  - Gates: R0 headroom → R0b Gate 2 feasibility (accuracy–cost vs low temperature and Power-SMC) → Gate 1 (paired wall-clock CI > 1.0 over PreSTO) → Gate 2 (on the accuracy–cost frontier on at least one benchmark). No arXiv until both gates are checked.
  - Its own odds: Oral about 5–10% if both gates pass, about 2% for theory plus instances; accept about 35–50%.
  - Theory tasks T1–T7 and a W1–W9 timeline, with a go/no-go on 12/04.
  - Open decisions it raised for the user: R0 compute; whether Power-SMC means its strongest exact implementation; certified-thinning framing.

### 4.3 R0 headroom pilot on Kaggle (box run)
- `BOX/powermh-pilot/`. Kernel `mingjieyang1/powermh-pilot-full-20261123-c4e2` (private, T4×2; v2 used the latest M4 scripts). Frozen hashes in `job2/FROZEN.sha256`. Results copied to the M4 at `LR/POWERMH-pilot-20261123-c4e2/`.
- Model Qwen2.5-Math-1.5B, MATH-500, cut mode "horizon", K=16.

| Run | Rows | α | T | Proposals (acc/rej) | Decision mismatches | Raw headroom (decode positions) | **Prefix-cache-aware headroom** [problem bootstrap 95%] | Median decided fraction of a rejection | Eager wall s | Best-case s saved | Accuracy init → final (replay scorer) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| main_a4_T512_K16 | 0–19 | 4 | 512 | 286 (184/102) | **0** | **14.49%** (71,128 → 60,818) | **27.06%** [22.35, 31.64] | 0.760 | 3,420 | 426 of 2,977 decode s | 2/20 → 3/20 |
| sens_a2 | 0–9 | 2 | 512 | 133 (75/58) | 0 | 22.47% | 34.27% [27.02, 44.43] | 0.607 | 1,588 | 307 | 3 → 2 |
| sens_a8 | 0–9 | 8 | 512 | 141 (106/35) | 0 | 13.27% | 30.60% [15.30, 47.63] | 0.699 | — | 188 | 0 → 0 |
| sens_a4_T1024 | 0–9 | 4 | 1024 | 104 (76/28) | 0 | 10.96% | 30.06% [16.88, 50.56] | 0.828 | — | 199 | 2 → 2 |

- Max |log Z| discrepancy at the cut (prefill vs incremental decode): 0.177 (main), 0.057 (α=2), 0.406 (α=8), 0.115 (T=1024). No rejection was decided at the first decode.
- Fact to flag: the Kaggle pilot's accuracy (2/20 → 3/20 on rows 0–19) does not match the M4 native bf16 run on the same rows (low-temp 9/20, MH16 10/20, §4.5). The pilot used the replay script's own boxed-answer check and fp32 on T4; the M4 used Math-Verify 0.9.0. I found no document reconciling the two.

### 4.4 Wall-clock run on Kaggle: eager vs PreSTO-style prefetch vs prefetch + early rejection (box run; synced today)
- `BOX/powermh-wall/` → `LR/POWERMH-wall-20261123-7d3a/`. Kernel `mingjieyang1/powermh-wall-20261123-7d3a` (private, T4×2, pushed about 08:5x EST on 11-23; it ran 13:37–14:33 EST).
- Config: rows 20:40 on GPU0 and 40:60 on GPU1. α=4, T=512, K=16, prefetch budget npf=10, fp32, seed 20261123. The three arms run back to back on the same GPU per problem, with the order rotated.
- Frozen hashes: `powermh_wall.py` `cf950d61…`, `analyze_wall.py` `17c78028…`. Data MATH-500 sha `35dc4108…`. torch 2.11.0+cu130, transformers 5.20.2.
- **Outcome: both GPU runs crashed (rc=1)**, at 1,917 s and 3,279 s. The cause is `build_cache(root_kv, lens)` at line 80, `M = max(lens)`, which raised `ValueError: max() iterable argument is empty` when called from `run_chain` (line 167) with an empty list of prefetch lengths. Raw output is resumable (same args, same dir) according to `COLLECT.md`. **12 of 40 problems completed.** The gate smoke run (row 20, T=48) passed.
- Merged analysis (`out/merged.analysis.stdout`, 12 problems, 192 MH steps per arm):
  - Identity mismatches: prefetch 0, lazy 0.
  - Total wall (including initial generation): eager 1,939.9 s, prefetch 1,599.3 s, prefetch+lazy 1,458.1 s.
  - **Prefetch+lazy over prefetch: 1.097× [1.048, 1.163]. Over eager: 1.330× [1.156, 1.566]. Prefetch over eager: 1.213× [1.100, 1.354].**
  - MH phase only: 1.112× [1.053, 1.196]; 1.387×; 1.248×.
  - Decode forwards: eager 45,351; prefetch 24,341 (101,026 row-steps); lazy 21,899 (91,195 row-steps).
  - Per-problem MH speedup of lazy over prefetch, sorted: 1.001, 1.002, 1.025, 1.026, 1.053, 1.118, 1.122, 1.123, 1.223, 1.253, 1.26, 1.609.
- Pre-run optimistic bound (`prefetch_bound.py` on the pilot logs; simulated PreSTO BFS with off-path cancellation, flat per-step cost, prefill ignored): about 1.10× [1.06, 1.16] (1.08× end to end), and α=2 about 1.19×. This figure comes from the parent conversation's earlier report; it is not in a result file. The measured 1.097× matches it.
- Gate status by the agreed gates: below the 1.3× pass line and at the 1.1× "limited value" line. The run is incomplete (12/40), and the fix and resume have not been done.
- No accuracy was scored in this run.

### 4.5 Native PowerMH on the M4 (bf16), R0 and R0b
- `LR/powermh-native-73eddb4b/` (`r0`, `r0_cached`, `r0b_smc`, `r0b_vote`, `math_outcomes.json`, `measured_cost.json`). MATH-500 rows 0–19, Qwen2.5-Math-1.5B, bf16 MPS, scorer Math-Verify 0.9.0.

| Arm | Correct/20 | No box | Wall s | Target positions |
|---|---|---|---|---|
| low-temp init (one q_α sample) | 9 | 10 | 285.8 | 11,171 |
| uncached MH16 | 10 | 9 | 2,427.9 | 166,819 |
| Power-SMC64 | 9 | 10 | 974.3 | 158,815 |
| low-temp vote-8 | **12** | 3 | 872.1 | 58,357 |

- About half the answers have no box at T=512, so the cap is binding.

### 4.6 PowerMH on MBPP (M4, 11-23)
`LR/powermh-mbpp-instruct-pilot-20261123-b6f3/` and `…-math-pilot-20261123-2832/`, 16 dev tasks (11–26).
- Instruct: PowerMH 7/16 vs greedy-then-T1 retries 10/16.
- Math checkpoint: PowerMH 1/16 vs 3–5/16 for the baselines.
- Early rejection with identical chains saved 13.3% (Instruct) and 17.4% (Math) of measured positions.
- No PowerMH-only solves.

**Status.** Theory written; human check pending. R0 headroom measured. Wall-clock partial at 1.10×. The value gate was negative on MATH-10, MATH-20 and MBPP-16 (see also §5.3). RESEARCH_QUESTION (11-25) no longer lists it as active. `RESEARCH_INDEX` lists "real speculative MH" under valuable negative results.

---

## 5. Line D: speculative first passage (Claude, 11-23/24)

### 5.1 Theory (`theory/proofs/speculative_first_passage.md`; note `paper/research_notes/speculative_first_passage_20261123.md`)
- Theorem 1: any certificate-respecting speculative schedule on an addressed tape is exact, for both trajectory and first-hit ledgers.
- Theorem 2: only certificates make work skippable.
- O1: for sharpening samplers there is no acceptance certificate before EOS, so reject children of accepted parents are irreducible waste.
- O2: coin-blind executions cannot discard accept children before the parent completes.
- Lemmas 1–2 and Theorem 3, the **coin-conditioned cap**: the telescoping identity log A_{k+1}(z|y) = log A_{k+1}(z|x) − log A_k(y|x), and the cap S_q(z) − log U_k − Φ_k + S_y(c,d]. Exact, latency-neutral, and the earliest irrevocable discard. The depth-r product-of-coins form is stated.
- Corollaries C1–C5: no tick change; saving = rows after the cap; margin condition; tick savings only from realized rejections; paid-work floor.
- Novelty caveat in the note: Lemma 2 has not been checked line by line against the prefetching-MH papers (Brockwell 2006, Angelino et al. 2014, PreSTO).
- RESEARCH_INDEX caveat: read the bound as "an accepted complete state must be generated", not "no acceptance decision can ever be made early". A finite remaining length can give an acceptance lower bound. The proof was left unchanged pending theory review.

### 5.2 Native experiment (`experiments/speculative_mh/`; `LR/speculative-mh-math10-20261123`, `…-fresh40-20261123`)
MATH-500 rows 0–9, Qwen2.5-Math-1.5B, T=512, K=16, α=4, fp32 MPS, 160 MH steps (60 accepted, 68 rejected, 32 no-ops). **50/50 accelerated runs are pathwise identical.**

| Arm | Ticks | Calls | Paid rows | Wall s |
|---|---|---|---|---|
| serial_lazy | 29,887 | 15,376 | 15,376 | 611.0 |
| tree_eager | 25,146 | 17,195 | 20,822 | 731.2 |
| tree_safe (baseline) | 21,933 | 14,035 | 16,183 | 578.9 |
| tree_coin (mechanism) | 21,933 | 14,035 | 16,170 | 583.2 |
| tree_safe / coin, fixed width 3 | 21,933 | 14,035 | 16,183 / 16,170 | 729.1 / 699.0 |

- Coin cap: −13 rows (−0.08%); wall differences are within ±4% noise.
- Certificate-time decisions vs completed-score cancellation: ticks −12.8%, rows −22.3%, wall −20.8%, all from realized rejections. The note labels this a gain from composing known pieces.
- Speculative waste: 679 rows (4.2%), described as irreducible.
- MBPP+ fresh panel (Qwen2.5-1.5B-Instruct, T=192) was degenerate: 109/144 no-ops and 33/35 accepted. Stopped after 9/40 tasks.
- Task value on the same 10 MATH rows: PowerMH 5/10 (611 s serial, 583 s fastest exact); one q_α sample 5/10 (173.7 s); vote-4 6/10 (547 s); vote-8 6/10 (1,001 s). The same solved set {0,2,5,6,8}; no PowerMH-only solve.
- Verdict in the note: stop looking for further decision-time information to skip PowerMH work. The exact-acceleration line cannot pass Gate 1 on this workload. The surviving formulation is an output-law simulator for a multi-step policy, which does not exist yet.

---

## 6. Line E: first-answer steering at requirement forks (11-23)

- Note `paper/research_notes/first_answer_steering_20261123.md`. Code `experiments/first_answer/` (configs frozen with `FROZEN.sha256`; tests).
- Goal: raise the correctness of the first submitted program at the same total budget.
- Hypothesis: at requirement forks confidence is uninformative, a cheap task-grounded signal is informative, and it is available before commitment.
- Prior art listed: η-sampling, Min-P, top-nσ, AdaDec, UnCert-CoT, USCD, CAD, CFG, PG-TD, CodeT.
- Before the experiment: Instruct greedy 6/16 on MBPP dev 11–26. A sample bank of about 45 programs per item holds a correct program for 7 of the 10 misses, and only 3 are single-span fixes.
- **Stage 0** (`LR/first-answer-stage0-forks-20261123-092b/`; 9,720 positions, 210 s). G0 single-fork oracle **5/16, pass**. Decisive forks 10 in 9 items. Correct pick: greedy 4, mean log-prob 6, USCD-like contrast 4, visible-test execution **9** of 10. Margin did not separate decisive from other forks (0.75 vs 0.625 nats). Simulated flec / likelihood / direct: 8/7/6 of 16. Same-budget best_of_n 7/16. **G1 = +1, fail (needs ≥2). Stages 1–3 not run.**
- Execution-localized forks follow-up (`experiments/first_answer_localized/`; `LR/first-answer-localized-dev24-20261123-0931/rows.jsonl`; 24 fresh MBPP+ dev tasks, ≤192 extra positions). Documented in `pro_jupyter_summary` and the mechanism audit as **draft, localized and unlocalized 15/24; direct retry 16/24**. I recomputed from `rows.jsonl`: localized 15, unlocalized 15, likelihood 15, direct_retry 16, draft 15. Extra positions: 520 / 700 / 520 / 1,294. The draft failed the visible test on 8/24. Even a hidden-label selector can't improve the localized pool.
- Related replay: a return-structure guard reached 35/56 at a 9-attempt cap, saving 180 tokens at the cost of 57 extra public checks.

---

## 7. Lines F and G: audits and side probes (11-24)

- **Mechanism audit** `LR/research-mechanism-audit-20261124/` (Findings.md, Earlier_Experiments.md, `audits/*`, `power_external_failure_audit/*`, `selector_bank_audit/*`, `theory/{joint_first_hit_bridge,prefix_certificate_access_boundary}.md`).
  - Self-critique: see §3.4.
  - Prior art that blocks intuitive directions: Self-Consistency via Marginal Sharpening (2605.28142); Decoupled Marginal Sharpening (2610.20483), which already does arithmetic marginal plus SIR; Chopthin-Consensus Power Sampling (2609.12243); CISC, Self-Certainty, Consilience (2608.09898); Tail Competition (2610.19362); BoN-DR (2610.09250); Soft-BoN; S*; DiffCodeGen; ChopChop POPL 2026; TreeCoder PLDI 2026. DMS's cross-scoring is 144 of 875 s, so removing it is worth at most about 16.5%.
  - **Public-candidate replay**: 714 LiveCodeBench problems × 100 Qwen3-8B-think candidates (71,400; `samuki-hf/thinking-rollouts` @ `a726a001…`), exact expectation over uniform k-subsets, 148 dev / 566 test split by hash. Public-test pass rate at k = 1/4/8/16/100: random 81.41% throughout; max raw mean logprob 81.41 / 80.26 / 79.35 / 78.12 / 71.43%; shortest natural completion 81.38 / 83.04 / 83.05 / 82.88 / 82.35%.
  - The audit concluded the next justified object was early determination of full resampling transitions in a native weighted sampler with proven value. That object was later superseded by the 11-25 switch.
- **P-GCD** (`LR/pgcd-finite-policy-20261124/`; CommonGen with official P-GCD GPT2-large + HMM4096). On the full 16-item confirmation, request latency rose about **7.06% on CPU and 42.73% on the M4**. The positive result on the first 13 items was overturned by the full denominator. Method notes are in `methods/*.md`.
- **Verification / cached decoding** (`LR/verification-e2e-20261124/`, `research_decision.md`). About **1.41×** (47.481 vs 33.562 s over 4 problems × 3 repeats), but target decode positions rose 1,189 → 2,088/2,072 (+74.3%). The gain comes from batching. Prior art: Drafter-Invariant SD, Token Recycling, STAND, SRSD, AdaPLD, EAGLE-3. **Decision: kept as an engineering record only, not main-line progress.** Transport proposal: calls 750 → 748, positions 2,088 → 2,072.
- **MATH cap continuation** (`LR/math-cap-continuation-20261124/`, `LR/native-smc-continuation-20261125/`). 40 original labels reproduced. Of 9 eligible non-EOS truncated prefixes each, direct low-temperature continuation added 4 correct (3 under a strict endpoint) and selected SMC added 5. Recorded as not long-budget native SMC and not to be pooled.
- **Semantic decoding feasibility** (`LR/semantic-decoding-feasibility-8ds62rrm/`): the localized-fork result, the miniF2F 157 → 158 result, Lean portfolio ablations.
- **Zero-training single pass** (`results/evidence/single_pass.md`; Line G).
  - Three-vote construction: 49.6% vs 44.8% in theory. The exact checker shows a maximum gain of 1/3, only for "one correct vote plus two identical wrong votes".
  - Qwen3-1.7B Q4_K_M on 24 GSM8K: IID 72.2% vs coupled 76.4%. At a 384-token hard cap, both 54.17%.
  - MATH500 first-token archive: keeping within-group proportions recovered 1.10 pp [0.68, 1.52] of a 1.25 pp loss, still below the original distribution.
  - 48 held-out GSM8K: Min-p 31/48 was best; T=1.0 30; T=0.5 29; the proportion-preserving sampler 29; EM-INF 27; greedy 25.
  - Conclusion recorded: no candidate continues as a quality method.

---

## 8. Line H: prefix restart, branching and correlated sampling (current main line, 11-24/25)

### 8.1 Question (`RESEARCH_QUESTION.md`, decision 2026-11-25, "follow the Claude audit's new main line")
For a frozen reasoning model and an explicit success readout, when does reusing a partial trace, choosing a branch depth, or coupling parallel samples buy more correct answers than independent fresh restarts at the same generated-token budget?

Contract:
- Separate checked-failure selection from blind branching.
- Arms: fresh IID plus tuned low temperature; fixed-depth branch/restart; marginal-preserving correlated sampling. QuasiMoTTo (2607.01179) is the direct baseline.
- Estimate prefix properties on dev data only. Charge prefill, discards and verifier. Report a quality–cost curve.
- The exact quantity is the failure exponent per unit cost.
- Use the M4 first; GPUs only after a local held-out gain.

### 8.2 Theory (`theory/proofs/prefix_sampling.md`; `LR/restart-live-20261125/decision.md`; `LR/claude-gate1-20261125/gate1_qmc_identifiability.md`)
- **Capped branch then fresh fallback (exact identity).** P(success by B) − G(B) = E[1_A(1−G(B−T))] − E[G(B) − G(B−min(T,C))], with A = {Y=1, T ≤ C}. It needs the joint law of correctness and length.
- With independent fixed-cost retries, the per-token long-budget exponent is −log(1−p)/c, not p/c. The integer recurrence V(b) is exact. Example: a half-cost retry beats one full fresh attempt iff its conditional success exceeds 1−√(1−p_fresh), which is 0.4804 for p=0.73.
- **Sibling dependence penalty.** The joint failure of two suffixes from a depth-d prefix is (1−q)² + Var(Q_d). Sibling rescue after a failure is q − Var(Q_d)/(1−q) ≤ q. With ρ_d = Var/(q(1−q)), a sibling beats fresh in failure exponent per token iff ρ_d < ((1−q)^r − (1−q))/q.
- **Tail dominance.** A uniformly smaller failing-cost tail P(J=0, C ≥ t) suffices for every nondecreasing fallback G, with a step-function witness for the converse.
- **Non-identifiability counterexample.** A depth-two binary tree where depth profiles are identical but pass@2 for the U, U+½ lattice is ½ vs 1, while IID is ¾ in both. A depth-only profile can't even tell the sign of the gain.
- **Re-stratification identity.** P(S1=S2=1) − P(S1=1)² = −Σ_x c(x)(m0−m1)²/4. Proved by backward induction on a finite tree. Toy check: −0.0274 simulated vs −0.0270 predicted. It does not prove that an arithmetic lattice loses dependence once prefixes diverge; that is E1-P's prediction under test.

### 8.3 Evidence (tracked in `results/prefix_sampling/README.md`, with archives and logs under `results/prefix_sampling/{archive,transfer,calibration,e1p,prior_router}`)
1. **Thought Anchors restart headroom** (`LR/restart-headroom-20261124`, archive; uzaymacar/math-rollouts; R1-Distill-Qwen-14B and -Llama-8B, T=0.6, top-p 0.95, 20 problems per model, character-cost proxy). On failed base traces with a positive fresh baseline, median midpoint efficiency is **0.75× (Qwen-14B) and 0.54× (Llama-8B)**. Llama f=0.25 median 1.14, with 10/19 problems above 1. Oracle best-resume upper bound median 2.51 / 2.46. In the matched-budget proxy replay, held-out quarter and midpoint restarts were both below fresh.
2. **Prefix Consistency archive** (`claude-cutoff-restart-20261125`; 5 models; AIME25, BRUMO, HMMT; 23–30 questions per cell).
   - Leave-one-problem-out fixed cutoff gain is +0.000 in all 7 cells × 5 budgets. Luby is worse.
   - Reusing a 75% prefix repeats the prior wrong answer 24–62% of the time, vs 2–11% fresh.
   - Exclusion bound: at most +0.1 to +4.8 pp, and only at 32k–64k budgets.
   - Early variance resolved in the first 1–10 sentences is about 0.
3. **Capped fork + fresh fallback** (`restart-live-20261125`, `results/prefix_sampling/transfer/`).
   - Ministral-14B AIME (4,096 tokens, 14 test problems): fresh 21.43%, fixed hybrid 18.61%, short-original route 23.44%. GPT-OSS-120B loses 2.40 pp at 8,192 tokens.
   - Frozen-rule transfer: **BRUMO 22.792% vs 17.659% (+5.133 pp, descriptive bootstrap [0.692, 10.681])**; HMMT 6.855% vs 5.602% (+1.253 pp, interval spans 0).
   - Decomposition in the short stratum: rescue 15.16 pp vs sacrifice 6.95 pp. In the other stratum: 5.22 vs 15.51.
   - Live M4 Qwen2.5 transfer (24 MATH500 prompts, 12 failures): route, fixed fork and fresh each rescued 1/12. 2,969 vs 3,069 tokens, but 271.834 vs 262.419 s.
   - Prior-art boundary: Bulut 2609.03436.
4. **Original Claude Gate 1** (`claude-gate1-20261125`, `results/prefix_sampling/calibration/`). Three CRT calibration candidates missed the short-length screen. "Calibration did not clear: no profiling or held-out experiment started."
5. **E1-P main experiment** (protocol `experiments/prefix_sampling/e1p/CLAUDE_PROTOCOL.md`, handoff `LR/claude-e1p-plan-20261125/HANDOFF.md`, run `LR/e1p-20261125/`). Qwen3-1.7B 4-bit MLX, T=0.6, top-p 0.95, 64 SHA-sorted integer MATH-500 problems at levels 2–5.
   - Formats: F1 answer-only (24 tokens), F2 brief CoT (1,024), F3 thinking (8,192, on 32 problems).
   - Arms: IID n=32 vs bit-reversed rank-1 lattice, k=8 groups; refresh after 40 bits.
   - The predictor is computed from IID trees only and frozen before any lattice row. Pre-registered decision table: Spearman < 0.3 means no predictor; F3 saving ≥15% means pivot to a method paper.
   - Results so far: **F1 is unusable as a positive control** (2,048/2,048 capped, no box; a native 8-question diagnostic gave the same). CPU marginal fixture passed. Synthetic predictor bias gate passed; pass@8 RMSE 5.31 pp on 200 trees.
   - **F2 IID was collecting (1,760/2,048) during this audit.** No lattice result yet; F3 not started.
6. **Countdown engineering control** (`results/prefix_sampling/e1p/countdown_*`). 24 held-out synthetic tasks, 384 trajectories per arm, mean length 9.104: IID pass@8 34.53% vs lattice **37.50%, +2.97 pp, paired 95% [+0.05, +7.55]**. IID-only predictor +0.89 pp; only 4/24 informative at k=8.
7. **Earlier router replay** (`prior_router/primary_48_recovered.json`). Fixed vs learned menus tied on all 48 held-out Qwen3 questions (37/48; mean 1,817.67 tokens).

**Status.** Active. The next gate is E1-P F2 IID → predictor lock → lattice F2 → F3 (gated).

---

## 9. Box folders and all `results/local_runs` entries

**Box.**
- `/workspace/powermh-pilot/`: `COLLECT.md`, `analyze.py`, `job/` (v1, superseded), `job2/` (v2 frozen), `src/` and `src2/`, `out/` (results), `pilot_bundle.tgz`. Already copied to `LR/POWERMH-pilot-20261123-c4e2/`.
- `/workspace/powermh-wall/`: `COLLECT.md`, `powermh_wall.py` (the crashing script), `prefetch_bound.py`, `analyze_wall.py`, `math500_test.jsonl`, `job/`, `test_run/`, `venv/`, `out/`. `out/` was synced today.

**`results/local_runs` (size, line, what it holds):**
- 22–23 Nov, Line A: `X0-*` (4 dirs), `X1`, `X1e`, `X2`, `X3`, `X4`, `X6syn`, `X8`, `X9a`, `X9b` (103 MB), `X10`, `X10diag`, `X11`, `X11b_fix`, `X11diag`, `TEST-*` ×3, `TESTEXT`, `theory_checks-20261122`, `STATUS_zh.md`, `STATUS_air_kaggle_zh.md`.
- Line B: `QW15-smoke/full/holdout30`, `56-observed-frontier-SaMZG1`, `first-passage-budget-sweep-uKKOHH`, `first-passage-population-{gqmuRU,comparison-OmOnKa}`, `native-firstpass-1qr7b1va` (76 MB), `native-lazy-rank-S5L57I`, `native-consformer-coloring-KktUmH`, `tabucol-consformer-20261123-full`, `native-minif2f-verdicts-1oKCRy`, `native-weighted-math`, `first-proof-study-20261123` (20 GB, Goedel; processes still alive).
- Line C: `POWERMH-pilot-20261123-c4e2`, `POWERMH-wall-20261123-7d3a` (new today), `powermh-native-73eddb4b`, `powermh-mbpp-{instruct,math}-pilot-20261123-*`.
- Line D: `speculative-mh-math10-20261123`, `speculative-mh-fresh40-20261123`.
- Line E: `first-answer-trace-headroom-20261123`, `first-answer-realdry-20261123-092b`, `first-answer-stage0-forks-20261123-092b`, `first-answer-localized-dev24-20261123-0931`.
- Line F: `research-mechanism-audit-20261124`, `verification-e2e-20261124`, `pgcd-finite-policy-20261124` (2.9 GB), `math-cap-continuation-20261124`, `native-smc-continuation-20261125`, `semantic-decoding-feasibility-8ds62rrm`, `icml-anchor-audit-20261125` (a raw-receipt read audit, completed 11-24 23:18).
- Line H: `restart-headroom-20261124`, `restart-live-20261125`, `claude-cutoff-restart-20261125`, `claude-gate1-20261125`, `claude-e1p-plan-20261125`, `e1p-20261125` (live), `ancestry-budget-20261125` (2.3 GB; MLX env and models used by E1-P), `ministral-frozen-live-20261125`.

---

## 10. Inconsistencies and stale statements between documents (facts only)

1. `oral_plan_claude_20261123.md` (rev 2) says "Main line unchanged… exact first passage". `RESEARCH_QUESTION.md` (11-25) now makes prefix restart/branching the main line and moves first-hit to provenance.
2. `EXPERIMENTS_README.md` still points to `roadmap_zh.md`, `research_brief_zh.md` and `EXPERIMENT_PLAN_zh.md` (the cold-IMH plan) as "Plan", and lists only cold-IMH proofs. `roadmap_zh.md`'s 11-23 header says the first-hit line is the focus.
3. `README.md` and `RESEARCH_INDEX.md` are in Chinese, while most other documents were translated to English in `ffa0e90`. Some file names still carry `_zh`, and `research_brief_zh.md` is now in English.
4. The PowerMH accuracy discrepancy between the Kaggle pilot (2–3/20) and the M4 bf16 run (9–10/20) on the same rows is undocumented (§4.3).
5. Wall-clock results (§4.4), the optimistic 1.10× bound and the build_cache crash appear in no tracked document. The bound appears in no file at all; it lives only in the parent conversation.
6. `certified_thinning.md`'s instance table still shows PowerMH "Pending (replay R0)". R0 has since run (27.06% cache-aware headroom).
7. The briefing's "uncommitted Codex/Claude edits" no longer applies: everything was committed and pushed by 11-25 08:05 (§0.1). The repo is public, so these commits, including the oral plan and the result tables, are publicly visible.
8. `prefix_sampling` README says "F2 IID was in progress at this checkpoint". That is still true; the job is running.
9. QW15 is described both as a native carrier instance (oral plan) and as having its `native_clock.py` source outside the repo (certified_thinning §5).
