# PREREG: α∈(1,2) exact power sampling, upper-bound line (constructions)
Written 2026-12-05 ~10:28 EST (box clock; first code file 10:29:07), before any run on this line.

Problem: i.i.d. labels from unknown p; output Y ~ q_α ∝ p^α exactly for every p; α=1+b, d=1−b.
UB = CFTP+Mendo = (1+Z_b)/Z_α. LW = Lemma W (x1_gap/code/x1lib.lemma_w_floor).

## Sub-paths (each killed independently, a kill only kills that sub-path)
U0 Decomposition (exact, closed form): split the Mendo gate cost into accepted-attempt and failed-attempt parts:
   E[N;acc] = p^b + d(1−p)p^{−d}, E[N;rej] = (b+dp)p^{−d} − p^b (derived from Mendo's c_k; checked by MC first).
U1 Regenerative class floor: any scheme of i.i.d. restarted attempts where the accepted label is seen once in the
   proposal and again in the gate has E[T] ≥ Z_b/Z_α (Wald on the gate). Report the CFTP/floor ratio on X1.
   If that ratio ≤ 1.05 at α≤1.25 on X1, then within this class there is nothing to gain → KILL the class.
U2 Non-regenerative candidates, each checked for exactness BEFORE costing:
   NR1 naive parallel race (every first sighting starts a Mendo clock, first success wins);
   NR2 rejection-tail transfer (the tail draw that triggered rejection becomes the next candidate);
   NR3 stationary/Palm race (first event after 0, accepted w.p. 1/L, L = backward gap to previous event; exact by Palm inversion);
   others added during the run are logged here with time stamps before being run.
   Exactness: exact law by linear algebra where possible, else χ² with ≥2e5 samples on p=[.5,.3,.15,.05] and
   p=[.4,.2,.1,.1,.1,.05,.05], α∈{1.25,1.5}; p>0.001 = pass. Any arm that fails is not costed further (report the bias).
   Cost: MC E[T] (95% CI) on the small p's, uniform K∈{16,64,256}, and if it passes and beats UB on these, on X1 contexts.
## Positive-result criterion (fixed now)
PASS = an exact construction whose E[T] is ≤ 0.9·UB (CI upper end) on the median X1 context at α=1.5, or on uniform K≥64.
Otherwise report the best construction and the explanation of why each class cannot beat the regenerative floor.

## Added 2026-12-05 10:33 EST (box clock; written in the same step as rc.py, before rc_test ran at 10:33:16)
NR4 (cftp(k)-style chain on Palm events, φ(x)=x if x sighted before the first event): run, not exact (z up to 27) → KILL.
RC (new, "recycled CFTP+Mendo"): keep every gate tail draw in a buffer tagged with its conditioning set E (the sample is known only
to be ∉E, so its law is p(·|∉E)). A later gate for candidate z∉E reads the buffered sample as I=1{s=z}~Bern(p_z/(1−p(E)));
only when I=1, one fresh draw w gives J=1{w∉E}~Bern(1−p(E)), and I·J~Bern(p_z) exactly; w (if ∉E) re-enters the buffer.
Claim to test: output law exactly q (χ² as above) and, run as a batch (buffer kept between outputs), outputs i.i.d. q
(χ² on consecutive pairs). Cost: M=1 (buffer starts empty) and per-output cost in batches M∈{16,256}.
Same PASS rule as above for M=1; batch result reported separately (not part of the M=1 criterion).
