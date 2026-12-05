# PREREG (sym LP, written 2026-12-05 ~11:00 EST before running)
Question: on uniform-K, optimal exact E[T] scaling in K for α ∈ {1.5,1.75,1.9}.
Already proved (Lemma W, THEOREMS L1): E[T] ≥ dK+α on uniform K for every α<2 ⇒ the optimum is Θ(K) for each fixed α<2,
CFTP+Mendo (K+K^b) is order-optimal; open part = constant c(α)=lim OPT/K ∈ [d,1]. Also pathwise E[J_2] (birthday-to-2) ≤ OPT.
LP: symmetric (profile states), discrete time, horizon H, witness constraint, exactness relaxed to ≤ on the one-label-tilt family
p=(x,y,...,y) (all x/y in [1e-6,1e6]) for the tilted and an untilted label. Valid lower bound for every exact algorithm.
Report LP/K, LP/LW, LP/E[J2], γ=(LP−LB0)/(UB−LB0), LB0=max(LW,EJ2); fit slope of log LP vs log K only over K where H-convergence ≤1%.
Decision: if LP/K at the largest K is ≥0.8·(UB/K) → evidence CFTP near-optimal constant; if LP ≈ LB0 → uninformative (LP not stronger than known bounds).
Dual certificates: export HiGHS duals, recheck weak duality with independent residual computation.
