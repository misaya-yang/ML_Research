# REAL-LLM ORAL AUTOPSY: test-time selection on real math rollouts (2026-11-27)

Scope: CPU-only analysis of rollout banks already saved on M4. Nothing on M4 was modified. No GPU jobs were started and no M4 processes were touched. One temporary tarball was written to `~/grok_tmp_transfer/` to copy the data over, then deleted.
Code, data copies and JSON results are in `/workspace/icml_audit/real_llm_oral/`: `scripts/*.py`, `results_*.json`.

## TL;DR
1. **There is no real MATH-500 bank on M4.** No saved set has 500 problems × many rollouts. The best bank with logprobs covers **64 integer-answer MATH-500 problems × 32 iid samples** (plus 32 "lattice" samples). It uses **Qwen3-1.7B-4bit, not Qwen2.5-Math-1.5B**, and stores only the sampled token's probability and the entropy of the truncated sampling distribution. There are **no top-k logprobs**, so DeepConf and Self-Certainty can only be approximated. The Qwen2.5-Math-1.5B-Instruct bank has **72 problems × 5 iid roots** (7–9 with forks) and **no logprobs**.
2. **The headroom from better selection is small.** Pass@K − Maj@K is **+7.8 pts at K=32 on F2**. That is **5 problems out of 64**, and one problem is worth 1.56 pts. The gap is **+3.5 pts (3/72) at K=5 for Qwen2.5-Math**, and **0.0 for Qwen3-thinking**.
3. **Existing baselines already take much of that gap.** Confidence-weighted voting in the CISC style, using an entropy tail-confidence proxy, gets **+5.7 (K=32)** and **+2.5 (pooled K=64)** over Maj. The real selection gap left is **about 3 problems out of 64**. None of my new signals beats the baselines (H1 deliberation, H2 path-diversity dedup, H3 pre-commit entropy, H4 length or hedging).
4. **The minority-correct traces are often not "better" traces.** Of the 9 wrong-consensus problems across both banks (only 9 exist, not 15–20):
   - 2 are cap artifacts: 51 or 61 of 64 traces hit the 1024-token cap, so the "majority" is 1–7 surviving votes.
   - 2 have a minority-correct trace that is **right for the wrong reason**: an incoherent derivation, or a wrong formula that happens to give the right number.
   - Only about 5 are clean "a confident slip copied by the majority" cases.
5. **Most lost accuracy is in Bucket 3 (zero-pass), and in two of the three banks it is truncation.**
   - F2: 12/64 problems are zero-pass, and 66% of their traces are capped at 1024.
   - Qwen3-thinking: 18/72 are zero-pass, and **99% of their traces never finished** within 4096 tokens.
   - Only Qwen2.5-Math has "true" hard misses: 8/72, 6 of them Level-5.
6. **Oral bar: FAIL.** On this data no signal shows a real, undeniable margin of +3 to +8 over Maj, Weighted-Maj, DeepConf or Self-Certainty. With 64 problems that margin can't even be measured: the 95% CI for a single method's delta is about ±5 pts. The minority-correct topic is also crowded in 2026 (TRUER, RGV, TT-RSI, CASE, the "logical-minority" diagnosis, the TTRL extinction window).

---
## 1. Inventory of saved real LLM reasoning rollouts on M4
| Bank (path under `~/paper_project/ICML_2027/results/local_runs/`) | Model | Problems | Rollouts/problem | Signals saved | Usable for |
|---|---|---|---|---|---|
| `e1p-20261125/iid_F2.jsonl` + `arrays/F2/iid/*.npz` | Qwen3-1.7B 4-bit (MLX), non-thinking "F2" format, cap 1024 | **64** integer-answer MATH-500 (frozen SHA-sorted panel), Levels 1–5 | **32 iid** | token ids (text decodable), **sampled-token prob**, **entropy of the truncated sampling dist.**, int answer, correct, capped (21%) | Main bank (only one with token signals) |
| `e1p-20261125/lattice_F2.jsonl` | same | 64 | 32 (lattice/QMC-coupled; each sample has the correct marginal, but samples are dependent) | same | Replication / pooled 64 |
| `e1p-20261125/iid_F1.jsonl` | Qwen3-1.7B thinking | 64 | 32 | same | **Useless**: 100% capped, 0% accuracy |
| `ancestry-budget-20261125/qmath4_2048_{,test_}bank.jsonl` | **Qwen2.5-Math-1.5B-Instruct 4-bit**, T=0.6, top-p 0.95, cap 2048 | **72** MATH-500 (dev+test; the test file is a subset) | **5 iid roots** + 2–4 prefix forks (depth 128/384) | full text, token ids, eos; **no logprobs** | K≤5 headroom, text probes |
| `ancestry-budget-20261125/qwen3_4096_{,test_}bank.jsonl` | Qwen3-1.7B thinking, cap 4096 | 72 | 3 roots + forks | full text; no logprobs; 43% unfinished | Truncation diagnosis only |
| `b1_a1_20261127/a1_rollouts.jsonl` | Qwen2.5-Math-1.5B (B1/A1 power-sampling study) | **4** | 49 (mixed α groups, not iid) | tokens/logprobs | Too small |
| `powermh-native-73eddb4b/r0/raw.jsonl` | Qwen2.5-Math-1.5B | 20 | 1 init + MH chain | tokens, entropies | Not multi-sample |
| `math-cap-continuation-20261124` | Qwen2.5-Math-1.5B | 20 | 2 arms | text | Too small |
| `restart-live-20261125/external_{aime,multi}` | gpt-oss-120b / Ministral-14B (downloaded external AIME-2025 partials) | ~30 | few | text | Partial, external |
| `first-proof-study-20261123/*` | Goedel-Prover-V2-8B, Lean receipts | ProofNet/miniF2F subsets | various | verifier receipts | Proofs; not a voting setting |

There is no `~/math-rollouts` directory and no 500-problem bank anywhere in the home folder. I searched every *.jsonl/*.parquet over 1 MB outside cv_reasearch and the agent logs.

## 2. Headroom (real numbers)
Maj@K and Pass@K are averaged over 400 random K-subsets per problem. Voting uses answered traces only, with random tie-break. Bucket 1 means a wrong answer strictly beats the gold count. Bucket 2 means gold tied for the top count and lost the tie-break.

**F2, Qwen3-1.7B, 64 problems, iid 32.** Pass@1 = **61.6%**; 24.5% of traces give no integer answer, mostly because they hit the cap.
| K | Maj@K | Pass@K | Gap | B1 wrong-consensus | B2 tie/fragmented | B3 zero-pass |
|---|---|---|---|---|---|---|
| 4 | 69.5 | 73.9 | 4.4 | 1.9 | 2.5 | 26.1 |
| 8 | 71.8 | 76.5 | 4.7 | 3.1 | 1.6 | 23.5 |
| 16 | 73.1 | 78.4 | 5.4 | 4.2 | 1.2 | 21.6 |
| 32 | 71.9 | 79.7 | **7.8** | 6.3 | 1.6 | 20.3 |

The lattice replication gives a K=32 gap of 6.25 pts (all B1). Pooled over 64 samples: 47 OK, **5 wrong-consensus**, 12 zero-pass.

**Qwen2.5-Math-1.5B-Instruct, 72 problems.** Pass@5 = 87.5, Maj@5 = 84.0, gap **3.5** (2 WC + 1 tie; 9 zero-pass). With forks included: gap 5.6 (4 WC; 8 zero-pass).
**Qwen3-1.7B thinking, 72 problems.** Pass = Maj = 69.4, so the gap is **0.0**. All 22 failures are zero-pass, and 99% of those traces never closed `</think>` within 4096 tokens.

## 3. Reading the wrong-consensus traces (all 9 that exist)
| Problem | Bank | Gold vs. wrong majority | What actually happened |
|---|---|---|---|
| algebra/2064 (max of 4(x+7)(2−x)) | F2 | 81 vs **32** (29/64), plus 60 (14/64) | **One-token confident slip.** In "2x − x² + 14 − 7x = −x² + _x" the model puts **p ≈ 0.78–0.95 on the wrong coefficient "2"**. Every correct trace sampled the **low-probability token "5"** (p ≈ 0.08–0.30). The same slip then splits into two wrong answers: 32 (evaluating the factored form at x=1) and 60 (evaluating the expanded form at x=1). So each wrong trace carries an internal inconsistency, but nothing checks it. One of the correct traces also has a sign error that cancels out by symmetry. |
| number_theory/679 (cookie money, cents left) | F2 | 59 vs **0** (22/64), plus 12659 (20/64) | Wrong traces hedge ("not fully solvable… assume all converted") and are visibly less confident (mean logprob −0.22 vs −0.14). Confidence voting can fix this one. |
| geometry/547 (similar triangles, BD=4BC) | F2 | 54 vs **96** | Wrong traces misread DE = BC/4, giving ratio 4. **The only correct trace (1/64) is incoherent**: it writes "DE/AB = 1… so the scale factor is 3". Right for the wrong reason. |
| intermediate_algebra/1779 (tangent quadrilateral) | F2 | 15 vs 6 | 51/64 traces capped. The correct trace reads coordinates from the [asy] figure and computes a "rectangle 3×5" for what is a trapezoid; the number is right by coincidence. Cap artifact plus right for the wrong reason. |
| precalculus/285 (roots of unity) | F2 | 6 vs 4 | 61/64 capped. The "majority" is a 1-vs-1-vs-1 tie among the 3 surviving traces. Cap artifact. |
| counting_and_probability/51 | Qwen2.5-Math | 13/18 vs **25/36** (6/7) | Shortcut that skips a case: wrong traces count only odd+odd (25/36). The correct trace explicitly counts the 2+2 case. |
| number_theory/22 ("B6" is a square) | Qwen2.5-Math | 2 vs **3** (4/7) | Wrong traces filter squares "ending in 6" and **list 64 as ending in 6**, a false fact stated in the trace itself (199–387 tokens). Correct traces enumerate 10B+6 = n² case by case (911–1178 tokens). |
| algebra/1072 (8th geometric term) | Qwen2.5-Math | 243/625 vs scattered | Fragmented arithmetic errors; no single template. |
| precalculus/675 (operator norm) | Qwen2.5-Math | 4 vs mixed | Wrong traces compute AᵀA, get λ² − 17λ + 28 = 0 and report sqrt((17+√177)/2) without simplifying. |

**Pattern in the clean cases:** the wrong consensus is a **high-probability local slip or shortcut on a deterministic step** (one arithmetic token, a skipped case, a false "ends in 6"). The minority-correct trace either sampled a **low-probability token** at that step or **enumerated** where the others filtered. This is why likelihood-based selection is structurally biased against the minority at the decisive token.

## 4. Systematic probes (F2, all problems)
**Within-problem AUROC** (correct vs. wrong among answered traces; 34 mixed problems; last column = the 5 WC problems):
| Signal | AUC (iid) | AUC (pooled 64) | AUC (WC 5) |
|---|---|---|---|
| mean logprob | 0.626 | 0.621 | 0.582 |
| −mean entropy (Self-Certainty proxy) | **0.636** | 0.626 | 0.577 |
| DeepConf lowest-group conf, w=128 (−H proxy) | 0.584 | 0.542 | 0.454 |
| DeepConf tail-128 conf | 0.622 | 0.608 | **0.616** |
| min token logprob | 0.535 | 0.549 | 0.513 |
| −length | 0.458 | 0.502 | 0.381 (longer = right in WC) |
| H1 entropy-spike rate (>1 nat) | **0.401** (spikes predict WRONG) | 0.377 | 0.409 |
| H1 late-vs-early resolution | 0.574 | 0.556 | 0.558 |
| H3 pre-\boxed entropy | 0.541 | 0.571 | 0.552 |
| verify-words count | 0.505 | 0.501 | 0.474 |
| hedge/"wait" words | 0.468 | 0.500 | 0.641 |

- **H1 (overconfident wrong; right shows spike then resolution): mostly refuted.** Right traces have *fewer* entropy spikes, not more. Wrong traces stay more uncertain late: wrong entropy exceeds right in deciles 8–9 in 79% and 68% of problems. That is exactly what DeepConf-tail and Self-Certainty already capture. Wrong-consensus traces are not more confident on average. In the one clean slip case, the *only* confident moment is the error token.
- **H2 (wrong answers collapse into one template): weak support only.** Within problems that have both a correct cluster and a wrong cluster (≥2 traces each), the largest wrong cluster is more templated (6-gram Jaccard 0.242 vs 0.209) in **17/27 problems (63%, binomial p ≈ 0.12)**. Path-diversity-discounted voting gives +0.8 to +3.0 over Maj, which is **no better than CISC**.
- **H3 (late-stage / verification asymmetry):** pre-commit entropy AUC is about 0.55. Counts of verification words carry no information (AUC 0.50). Hedge words used as a weight are **harmful** (−2 to −11 pts).
- **H4 (length / enumeration):** right traces are longer in WC cases (number_theory/22: 911–1178 vs 199–387 tokens), but not overall: right is longer in only 44% of mixed problems in both banks. Length-weighted voting moves accuracy by ≤ ±2 pts, which is noise.

**Selection accuracy vs. Maj** (95% bootstrap CI over problems; all signals are proxies because top-k logprobs were not saved):
| Method | iid K=16 | iid K=32 | pooled K=64 |
|---|---|---|---|
| Maj@K | 72.8 | 72.5 | 74.0 |
| Pass@K (oracle) | 78.4 | 79.7 | 81.3 |
| CISC, softmax(z(tail-128 conf)), T=1 | +2.2 [−1.1,+6.2] | **+5.7 [+1.0,+11.9]** | +2.5 [0,+6.6] |
| CISC, Self-Certainty proxy, T=1 | +2.2 | +4.1 | +2.5 |
| CISC, mean logprob | +1.7 | +4.1 | −0.6 |
| DeepConf filter top-50% (low-128 conf) | +1.0 | +4.1 | 0.0 |
| DeepConf filter top-10% | −4.7 | −2.9 | −1.6 |
| Borda Self-Certainty (p=0.5) | +1.4 | +2.5 | −0.6 |
| Best-of-N by any confidence | −1.5 to −4.6 | −2 to −4 | −2 to −7 |
| **H2 path-diversity dedup (new)** | +1.1 | +3.0 | +1.5 |
| H2 × Self-Certainty | +0.7 | +1.0 | −2.2 |
| Hedge-word weighting | −3.0 | −1.7 | −7.9 |

Note: K=32 uses one fixed set per problem, so its number has the most noise. The pooled K=64 result is the more reliable read.

## 5. Brutal Oral-bar check
- **The data can't support the claim.** With 64 problems, one problem is 1.56 pts, and the CI half-width for a single method's delta is about 5 pts. The whole Pass−Maj gap is 5 problems, baselines already recover 2–4 of them, and 2 of the 5 are cap artifacts. On Qwen2.5-Math the gap is 3 of 72; on Qwen3-thinking it is 0. **No signal can show +3–8 over baselines here, and none came close.**
- **The signals that exist are already published.** The tail and lowest-group confidence that carry information are DeepConf (2025), and entropy and self-certainty weighting are Kang et al. (2025) and CISC (2025). Single-token "critical/forking tokens" are known too (Lin et al. 2024, Critical Tokens; Bigelow et al. 2024, Forking Paths). Minority-correct selection is crowded in 2026: TRUER (rectifier), RGV, TT-RSI, CASE, the logical-minority diagnosis, TTRL-Guard.
- **The one genuinely interesting mechanistic observation:** in clean wrong-consensus cases, the majority error sits on **one deterministic local step where the model is confidently wrong (p ≈ 0.8–0.95)**, and the correct minority sampled the low-probability alternative. The wrong traces then contradict themselves; for example, two evaluations of f(1) give 32 and 60. This suggests **divergence-localized arbitration**: align the clusters, find the first step where they disagree, and verify only that step, with a CAS check, a fresh-context greedy recomputation, or substitution. It costs far less than a full-trace PRM. But it rests on about 5 cases, overlaps with critical-token and PRM work, and its ceiling on MATH-500 with these small models is about 1–3 problems per 64. **It is a hypothesis, not a result.**
- **The bigger real lever on these models is Bucket 3, not selection.** In the two Qwen3 banks the loss is dominated by budget truncation, which is a property of the protocol (cap 1024 or 4096), not a reasoning signature. Any paper built on these banks would be measuring the cap.

## 6. Exact next real-model experiment (needed before any Oral claim)
1. **Bank:** full MATH-500 (500 problems), plus AIME 2024/2025 (60) and OlympiadBench-math-en (675), where the Pass−Maj gap is larger.
2. **Models:**
   - Qwen2.5-Math-1.5B-Instruct and Qwen2.5-Math-7B-Instruct (cap 4096).
   - Qwen3-1.7B and Qwen3-4B thinking, with **cap ≥ 16k** so truncation is no longer the failure mode.
   - Optionally DeepSeek-R1-Distill-Qwen-1.5B.
3. **Sampling:** N = 64 iid per problem, T = 0.6, top-p 0.95 (T = 1.0 as a diversity arm).
4. **What to save:** full text, **top-20 logprobs per token** (needed for real DeepConf and Self-Certainty), and sampled-token logprob and entropy.
5. **Pre-registered analysis:**
   - Pass@K, Maj@K and the bucket split.
   - The best baseline among CISC, DeepConf@K and Self-Certainty-Borda, with T and η tuned on a dev split.
   - **Divergence-localized arbitration** against the same compute spent on (i) more samples and (ii) a full-trace PRM (Qwen2.5-Math-PRM-7B).
   - Kill rule: drop it unless it beats the best baseline by ≥ +2 pts on MATH-500 with problem-bootstrap CI > 0 **and** ≥ +3 on AIME+Olympiad.
6. **Cost estimate (M4, MLX 4-bit, 1.5B):** MATH-500 × 64 = 32k rollouts × ~600 tokens is roughly 20M generated tokens, about 10–20 h with batching. AIME/Olympiad at 7B or with thinking is much more; that needs a GPU box or vLLM.
7. **Proof track (Goedel-Prover-V2-8B):** voting is not the bottleneck there, because a Lean verifier exists. Relevant only if the question becomes "which of N proofs to spend verifier time on", and that question is already well served by the verifier.

## Files
- Scripts: `/workspace/icml_audit/real_llm_oral/scripts/` (load, headroom, buckets, features, eval_signals, eval_select, h2_diversity, h4_length_traj, grade_banks, bank_headroom, read_case)
- Results: `results_headroom.json`, `results_buckets_pooled64.json`, `results_auc.json`, `results_selection.json`, `results_bank_headroom.json`, `results_h4_h1.json`
