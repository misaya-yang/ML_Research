# Novelty check (exact-title searches only), 2026-11-27
Idea: rescue 0/K (zero-advantage) GRPO groups by conditioning a retry on a binary verifier's rejection of the model's own dominant wrong answer(s); no GT, no teacher; use resulting correct trajectories off-policy.

| Paper (exact title) | Overlap |
|---|---|
| Critique-GRPO: Advancing LLM Reasoning with Natural Language and Numerical Feedback (arXiv 2506.03106; ICML 2026) | **Near-direct.** Sec 3.2 applies an "Indicative Critique" (binary correctness only, no GT) to persistently failed (Pass@4=0) training questions, prompts refinement, then trains on critique-guided refinements inside online GRPO (off-policy-ish refinements mixed with initial responses). Paper notes report indicative critique is information-sparse (~7% refinement success). Our Arm C ≈ their indicative critique. |
| A Simple "Try Again" Can Elicit Multi-Turn LLM Reasoning (UFO, arXiv 2507.14295) | **Direct for training.** Multi-turn RL with only unary negative feedback after wrong answers, previous wrong attempts in context, repetition penalty for repeated answers. |
| Reflect, Retry, Reward: Self-Improving LLMs via Reinforcement Learning (arXiv 2505.24726) | Binary validator → self-reflection → retry → GRPO rewards reflection on dataset of failures. |
| Feedback Friction: LLMs Struggle to Fully Incorporate External Feedback (NeurIPS 2025) | Tests binary feedback + **explicit rejection of previously attempted incorrect answers** as a sampling strategy; finds gains but models plateau ("feedback resistance"). Pre-empts the inference-side claim. |
| Nudging the Boundaries of LLM Reasoning (NuRL, ICLR 2026) | Same target (all-G-fail groups → zero gradient); injects self-generated hints (built with GT) only when all rollouts fail. Our variant is a GT-free special case of this pipeline. |
| SCoRe / RISE (self-correction RL) | Multi-turn self-correction training; intrinsic or oracle-free second turn. |

Verdict: the only residual delta is "reject the *consensus* (mode over K samples) wrong answer rather than the single last attempt", a small variant. Not novel as a method; at best a mechanism/analysis angle (conceptual attractor ↔ consensus rejection). Brutal honesty: an Oral built on this mechanism would be judged incremental over Critique-GRPO + UFO + NuRL unless the effect is dramatically larger and comes with a new insight.
