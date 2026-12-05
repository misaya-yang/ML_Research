# PREREG: batch RC (recycled gate draws across outputs). Written 2026-12-05 10:55 EST (box clock), before any batch run in this folder.
(The earlier small-p batch numbers in ../out/rc_exact.log and ../out/rc2_batch*.log, made 10:33–10:50, are already known
and are not this experiment.)

## Algorithm (fixed now)
RC-batch(F, order): generalized attempt = candidate x (1 fresh draw) → kk=k−1 forced emulated heads (Pair checks; kk=0 for α<2)
→ Mendo gate for p_x^β on emulated indicators. Emulated indicator for x: either a fresh draw (I=1{w=x}; tail w enters buffer with tag {x})
or a buffered entry s with tag E∌x: I=1{s=x}; if I=1, one fresh draw w, J=1{w∉E}; head iff I·J; if J=1 w re-enters with tag E;
if I=0, s re-enters with tag E∪{x}. Buffer persists across all M outputs of a batch. Entries are put back only after the gate ends.
Primary policy: F=4 (first 4 tosses of each gate always fresh), buffer read order: smallest |E| first, ties newest first.
Ablation: F=0, same order.
## Exactness (must pass before costing)
Proof: conditional on all observed information, each buffered entry has law p(·|∉E) and is independent of the others; I·J is then
Bernoulli(p_x) and independent of the past, so each attempt is an exact CFTP/Pair+Mendo attempt and outputs are i.i.d. q_α.
Check: a real-label Python implementation; joint χ² on M-tuples (3-letter alphabet, M=3: 27 cells; 4-letter, M=2: 16 cells), and
χ² on all position pairs for M=8; α∈{1.25,1.5,2.5}; ≥5e5 batches per cell where feasible; pass = all p>0.001 (Bonferroni noted).
The fast simulator (C++, lazy labels: an entry is resolved as =x w.p. p_x/(1−p(E)), exact in law) must match the real-label
implementation's mean cost within 3 combined SE on 6 small/medium spectra, or it is not used.
## Cost (X1, all 4 models × 256 contexts)
α∈{1.25,1.5,1.75} (k=1) and α∈{2.25,2.75} (k=2, Pair+Mendo base); M∈{1,16,128,1024}; per cell ≥16384 outputs per context
(M=1024: 16 batches). Report per-output cost / UB (UB exact; for k=2 UB_pair = (2+Z_{1+β})/Z_α... computed exactly as
E[1+min(Geom checks)]... formula in code), median over contexts with bootstrap 95% CI, plus the per-context CFTP-equivalent
MC cost from the same randomness to show heavy-tail undershoot, and the ratio estimator R·UB. Also the idealized analytic
(no tag pollution) lower bracket.
## Decision rules
PASS-batch: median per-output cost ≤ 0.5·UB at M=1024 for α=1.5 (ratio estimator, CI upper end).
Asymptote: derive c_∞ = lim per-output cost; check against M=1024 measurements.
k=2: compare per-output cost with X1's W* (P4 image Wald) and C (CFTP+Mendo) single-output costs from x1_contexts.jsonl.

## Addendum 2026-12-05 11:00 EST (box clock), before any X1 grid run
Dev look (2 contexts, qwen25_7b idx 0 and 5; not part of the grid decision) showed: (i) plain MC of the CFTP-equivalent
cost undershoots UB badly (0.36–0.65 at α=1.5) because of heavy tails; (ii) F=0 gave lower cost than F=4.
Fixed now: primary estimator = UB_exact − mean(savings)/M, savings = (CFTP-equivalent draws − RC fresh draws) in the same
batch (common random numbers, control variate with exactly known mean). Savings ≥ 0 per batch and are much lighter-tailed
than cost. The raw RC MC mean is reported as a diagnostic only. F=4 stays the preregistered primary policy; F=0 is reported
next to it as the ablation, and any claim made on F=0 will be labelled as chosen after the dev look.
Idealized model curve (no tag pollution, one hit per output): 1/Z_α + 1 + E[max S]_M/M, E[max S]_M=Σ_s (1−(g_s/(1−r_s))^M).
Run sizes: 32768 outputs per (context, α, M, F). k=2 base for α≥2 is Pair+Mendo (UB_pair equals x1 arm P exactly).
