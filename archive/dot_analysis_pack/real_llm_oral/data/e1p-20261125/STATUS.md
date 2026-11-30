# E1-P run status

Implements Claude's `claude-e1p-plan-20261125/HANDOFF.md`; that file remains the experimental source of truth. A single detached two-slot MLX job uses the original cached Qwen3-1.7B 4-bit and a frozen SHA-sorted panel of 64 integer-answer MATH500 questions. Each committed JSON row links to its atomically installed NPZ arrays. This is a separate fresh study, not the earlier Qwen2.5 Gate 1 or Pro's adaptive router. No commits.

`finish_e1p.py` will perform exactness preflight on five separate nonstudy questions, lock the actual predictor before collecting any study lattice rows, and refuse the long thinking stage if the positive control or predictive gate fails. This diagnostic chi-square is not a proof of exactness for dependent samples. No large archive downloads are in this local pipeline.

The CPU validation gate is an average-bias check, not a per-question accuracy guarantee. Per-leaf moments with enough draws use an unbiased without-replacement estimate; orders beyond the leaf sample size are extrapolated and not claimed to be unbiased. Test rows and formats have not been used to tune it.
