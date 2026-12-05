# PREREG — α∈(1,2) exact power sampling: lower-bound line (written 2026-12-05 ~10:20 EST, before any LP run)

Problem: i.i.d. label samples from unknown p (labels comparable only), output Y ~ q_α ∝ p^α exactly for EVERY p.
α=1+b, b∈(0,1), d=1−b. UB = CFTP+Mendo exact cost (1+Z_b)/Z_α. LW = Lemma W (THEOREMS.md L1, M=1):
E[T|Y=i] ≥ (d+α q_i)/p_i, so LW = Σ_i q_i max((d+αq_i)/p_i, max_j α q_j/p_j).

## Numeric ground truth (primary)
LP relaxation of "exact for all p" on a K-label simplex, horizon H, exactness imposed as ≤ at a grid G of p
(+ the proved witness constraint: output j only if N_j ≥ 2). Any truly exact algorithm (even for all countable p)
is feasible, so OPT_LP(H,G) ≤ OPT_true. Report OPT_LP for K=2 (several p*), K=3..6 uniform (symmetrised LP).
Gap position γ = (OPT_LP − LW)/(UB − LW).
Decision rules (fixed now):
- γ ≥ 0.8 at the largest K reached and non-decreasing in K  → evidence CFTP+Mendo near-optimal (supports liminf ≥ 1).
- γ ≤ 0.3 and non-increasing in K → evidence Lemma W near-tight, room for a better algorithm (tell upper line).
- otherwise INCONCLUSIVE (report numbers).
Convergence check: OPT_LP must be stable (≤1% change) when H ×1.5 and |G| ×2; otherwise UNFINISHED for that cell.
LP lower bounds are only lower bounds; an OPT_LP close to UB is the meaningful direction.
## Theory (secondary)
State every assumption; every inequality numerically checked.
