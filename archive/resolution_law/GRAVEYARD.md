# Graveyard: falsified or occupied sub-paths (do not rerun as methods under new names)

Source: repository receipts through 2026-11-27 and the prior-art list. The resolution law may *explain* these
outcomes (that is part of the paper), but none of them may be relaunched as a "new method to beat i.i.d." on
the same regime. Before launching any arm that is not in the plan, write a three-line distinctness statement
against this list in IDEAS_PARKING.md and get it authorized by a decision-tree branch.

## LLM decoding / sampling (Track A)
| Sub-path | Receipt | Why dead |
|---|---|---|
| Exact PowerMH / first-passage acceleration | `RESEARCH_INDEX.md`, `paper/research_notes/speculative_first_passage_20261123.md` | Copies the policy's answers; measured savings 10–20%; PreSTO (arXiv 2610.13171) already publishes 1.71–2.33×. |
| Certificate tricks for PowerMH speed (coin cap, tree_coin) | memory `speculative-first-passage-20261123` | Exact but removes 0.08% of rows; remaining waste irreducible. |
| First-answer steering with tuned cutoffs/fork ratios | `experiments/first_answer/`, gate G1 failed | Cutoff tuning after seeing results is forbidden; mechanism failed. |
| Length-cutoff restarts (fixed, Luby) on long CoT | `results/local_runs/claude-cutoff-restart-20261125/README.md` | +0.000 leave-one-problem-out on all 7 cells. |
| Skipping refuted answers | same | ≤ +4.8 pts, only at 32–64k budgets. |
| Resume from wrong long-CoT traces as an accuracy method | same, `results/prefix_sampling/README.md` | Repeats the wrong answer 24–62%; below fresh. (Now a *probe* of the law, not a method.) |
| Sobol / QMC coupling on long CoT | memory `verifier-regime-headroom-20261125` | Early outcome variance ≈ 0; Sobol is QuasiMoTTo's weakest variant. |
| Logit repulsion / "use a different approach" prompting | `results/local_runs/repulsive_passk_kg_20261127/analysis.txt` | Pass@16 14/24 and 16/24 vs i.i.d. 16/24; 0–1 unlocks. |
| Learned or fixed restart routers | `results/prefix_sampling/README.md` | Tied on all 48 held-out questions. |
| Verified evidence actions (plan repair, dual certificates, cross-trace construction) | `experiments/verified_evidence_actions/README.md` | 0 wins vs strong controls. |
| Native SMC acceleration, CompletionDebt | `RESEARCH_QUESTION.md` | Explicitly retired 2026-11-25. |
| Two-source exact product sampling (A1) as an *accuracy* method | `results/pro_screen/README.md` | Theory is real; on real model pairs naive pairing often wins; product-mode accuracy gains are 1–2 problems. Kept only as fallback F2 (theory paper). |

## Diffusion particles / reward guidance (Track B)
| Sub-path | Receipt | Why dead |
|---|---|---|
| ESS / spread-triggered move switching | `results/local_runs/dense-spectra-20261126/particle_gate/RESULT.md` | Worse than fixed best SMC and defensive IS. |
| Elaborate cooling / inverse-mobility ramps / kinetic-action schedules | `.../dense-spectra-20261126/CHECKPOINT.md` (13:49, 16:15–16:16) | Simple early window and fixed smoothing win. |
| Weight caps, bounded projections, defensive mixtures for VASR | same (16:06–16:16) | Failed the joint coverage/calibration gate. |
| Naive CRN contrasts, cached-x0 pruning, paid proxy scouts | same (16:18–16:23), `crn_GATE.md` | Rare-mode signal not demonstrated; proxies redundant. |
| Lifted IS bridges, affine bridges | same (16:10 audit) | Exclusions, not research bounds. |
| Independent / complementary twins, low-DCT antithetics | tail of `dense-spectra-20261126/CHECKPOINT.md` (06:31–06:50 UTC) | All dTV CIs cross zero; lost distinct hits. |
| Direct stratified mode masses, mode specialists, denominator-only rescue | same (06:50–07:38 UTC) | Gate false; B underestimation persists. |
| Dense-spectra whitening, foveal re-encoding (#1, #3) | `.../dense-spectra-20261126/PIVOT_REPORT.md` | Anticipated by INSID3/FoRE; no headroom. |

## Other screens (Nov 27)
| Sub-path | Receipt | Why dead |
|---|---|---|
| A4 heterogeneous waves | `results/pro_screen/a4/` | Classical linear-Gaussian readout already reaches the gate. |
| C1 forget-gate retrieval | `results/pro_screen/c1/REPORT.md` | Underpowered; needs trained hybrid weights; not this weekend. |

## Occupied by published work (cite, compare, do not claim)
Power sampling (2510.14901, 2601.21590, 2602.10273, 2610.08563) and its critiques (2610.13653, 2608.14420);
QuasiMoTTo (2607.01179) for coupling on short outputs; Bulut, "It's the Problem, Not the Path" (2609.03436) for
restart-vs-continue curves and pooled-AUROC confounds; Thought Anchors (2506.19143) and Thought Branches
(2510.27484) for resampling-based localization; PRM tree-search limits (2510.20272); diffusion rare-event SMC
(2610.08652), PATHS (2605.30991), VASR (2604.06779), SMC-guided diffusion guarantees (2607.04780), IPG (2609.37227).
