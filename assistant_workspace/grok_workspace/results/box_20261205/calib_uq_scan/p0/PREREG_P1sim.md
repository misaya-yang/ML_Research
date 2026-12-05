# P1-sim — written 2026-12-05 10:38 EST BEFORE computing
Question: when the deployed decoder targets q_alpha ∝ p^alpha (answer level) and UQ is computed from k=10 outputs of that decoder, do realistic approximate samplers distort the UQ relative to k exact i.i.d. q_alpha draws?
Data: same Monkey Business answer laws (5 models x 128 MATH problems, 10k samples, CORRECT merged). True p known (white-box simulation).
Arms (k=10 outputs each, 200 reps/problem):
  EXACT: k i.i.d. draws from q_alpha.
  SIR-shared(N): draw N particles from p once; draw k outputs with replacement ∝ p(particle)^(alpha-1). N in {16,64}. (Proxy for SMC/IS power samplers whose outputs share one population.)
UQ: answer = winner of the k outputs (ties uniform); confidence = vote share; SE = plugin entropy of the k labels.
Metrics: acc(winner), ECE15(vote share), AUROC(SE predicts winner wrong).
alpha in {1.5, 2, 4}.
Gate (per alpha, per N): DISTORTION-REAL if in >=3/5 models  ECE(SIR) - ECE(EXACT) >= 0.05  OR  AUROC(EXACT) - AUROC(SIR) >= 0.05.
NO-DISTORTION if in all 5 models both |dECE| < 0.02 and |dAUROC| < 0.02. Else INCONCLUSIVE.
Caveat fixed in advance: simulation at answer level with true p; it says nothing about token-level MH/SMC on real LLMs (that is pilot P2).
