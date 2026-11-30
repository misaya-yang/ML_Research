# Repulsive Pass@K Kill-Gate — REAL Level-5 MATH-500 (2026-11-27, EST)

**VERDICT: KILL.** Neither repulsive arm beats both IID arms on Pass@K (best: strategy_repulse ties iid_t06 at 16/24; logit_repulse is *worse*, 14/24). Unlocks of both-IID-0/K problems: logit 0/8, strategy 1/8 (need >=2). The PASS bar (+2/24 Pass@K AND >=2 unlocks) is missed on both counts.

## Setup
- Model: Qwen2.5-Math-1.5B-Instruct, MLX 4-bit (`mlx-community/Qwen2.5-Math-1.5B-Instruct-4bit`, rev ab004e13, the ancestry-budget copy), mlx-lm 0.32.2 BatchGenerator (continuous batching, bs=128), M4 Max. System prompt "Please reason step by step, and put your final answer within \boxed{}."
- 24 Level-5 MATH-500 problems (no [asy]): **8 = every Level-5 ancestry-budget problem with 0 correct depth-0 roots in qmath4_2048 banks** (exactly 8 existed, no choice made), + 16 by SHA256 rank of `repulsive-passk-kg-20261127|unique_id`. No cherry-picking.
- K=16 per arm per problem, max_tokens=2048. Truncation 0.3–2.9%, so truncation is NOT the failure mode.
- Arms: iid_t06 (T=0.6, top_p .95); iid_t10 (T=1.0, top_p .95); logit_repulse (4 waves x 4, exact-prefix trie over first 64 generated tokens from earlier waves, logits -= 1.0*log(1+count), then T=0.6 sampling); strategy_repulse (4 waves x 4, T=0.6; waves 2–4 prompt = problem + deduped first-2-sentence openings of all prior rollouts + "solve using a genuinely different mathematical method/formulation"; no verifier used).
- Grading: exact normalized boxed match, fallback math_verify 0.9.0 (offline_grader copy).
- **Runtime: 1,838 s (30.6 min), 1,090,301 generated tokens** — over the 8–10 min target. Throughput 1,450 tok/s early, fell to ~600 tok/s; the last ~3 min were stalled by host memory pressure (11 GB swap used; gen.py RSS paged to ~15 MB; unrelated tsc/eslint/VM load on M4). No other MPS job was running; nothing was killed or competed with.

## Results (24 problems, K=16)
| arm | Pass@1 | Maj@16 | Pass@16 | #0/16 | zero-adv rate (0/K or K/K) | trunc | mean tok | distinct answers/prob | max # of 16 sharing first-8 / 32 / 100 tok | distinct first sentences |
|---|---|---|---|---|---|---|---|---|---|---|
| iid_t06 | 0.331 | 0.292 (7) | 0.667 (16/24) | 8 | 0.500 | 0.010 | 712 | 5.17 | 11.75 / 6.96 / 2.04 | 8.33 |
| iid_t10 | 0.281 | 0.250 (6) | 0.625 (15/24) | 9 | 0.500 | 0.003 | 677 | 5.79 | 9.92 / 5.46 / 1.29 | 11.17 |
| logit_repulse | 0.344 | 0.417 (10) | 0.583 (14/24) | 10 | 0.583 | 0.021 | 737 | 5.25 | 7.92 / 4.08 / 1.29 | 12.46 |
| strategy_repulse | 0.312 | 0.292 (7) | 0.667 (16/24) | 8 | 0.542 | 0.029 | 713 | 5.46 | 12.58 / 8.25 / 2.42 | 6.79 |

- Both-IID 0/16 problems: 8 (geometry/561, IA/1467, IA/1544, IA/1454, IA/956, geometry/965, geometry/880, IA/1849).
- Unlocks: logit_repulse 0; strategy_repulse 1 (geometry/561, 1/16, wave 3; reasoning checked by hand and it is genuinely correct: 2x2 square minus four corner triangles = 7/2).
- Pooling all 64 samples from all 4 arms solves just 1/8 of the both-IID-0 set.
- logit_repulse Maj@16 +3/24 over iid_t06 is the only positive number, and it is not significant (n=24, and it lost 2 Pass@K problems: IA/1166, prealgebra/1128).
- GRPO zero-advantage rate does not improve: 0.50 IID vs 0.58 / 0.54 for the repulsive arms (worse).

## The key mechanism finding (falsifies the premise)
The hypothesis was that "Pass@K=0 problems are trapped in the same early-step reasoning basin". **On the real data that's false at the token/framing level:**
- On the 0/16 problems under iid_t06, the most common first-100-token prefix is shared by only 1–3 of 16 rollouts (geometry/965: 1; 880: 2; 1544: 1). Shared first 8 tokens are just boilerplate like "To find the …".
- Yet answers collapse: geometry/965 gives **16/16 the same wrong answer 21** (gold 28) with fully distinct prefixes; geometry/561 gives 13/16 "2"; IA/1849 gives 11/16 "1"; IA/1467 gives 11/16 "2n". On the both-0 set the modal wrong answer takes 50–55% of samples in **every** arm, and all arms produce about 6–7 distinct answers.
- logit_repulse measurably diversified the surface (first-32-token max share 6.96→4.08, distinct first sentences 8.3→12.5) and gained **nothing** in Pass@K. strategy_repulse produced *less* surface diversity (6.8 distinct openings; the model ignores the "different method" instruction and restates the problem).
=> The collapse is a **semantic/conceptual error attractor** (e.g. a systematic misreading of the problem, or the same wrong lemma) that is reached from many different surface paths. It is not a prefix/early-token basin. Sampling-time diversity on tokens or prompted "strategies" for a 1.5B model cannot leave it within K=16.

## Implications (what NOT to do next)
- Kill logit/prefix repulsion and prompt-based strategy repulsion as an ICML direction for Bucket-3 problems on this model.
- High temperature doesn't help either (T=1.0 is worse than T=0.6 on every metric except surface diversity), which confirms Pass@K=0 here is a capability/misconception wall, not an exploration-temperature problem.
- Any future Bucket-3 method has to change *what the model believes* about the problem (external information, verification feedback, or training), not *which tokens it samples*.

## Artifacts (M4: ~/paper_project/ICML_2027/results/local_runs/repulsive_passk_kg_20261127/)
select_problems.py, problems.jsonl, gen.py, gen.log, rollouts.jsonl (1,536 rollouts, full text + first 100 token ids), analyze.py, analysis.txt, summary.json. No git operations; cv_reasearch / frozen dirs untouched.
