# RESULTS: α∈(1,2) upper-bound line (constructions). Written 2026-12-05 ~10:48 EST (box clock)
Preregistration: PREREG.md (~10:28, with additions at 10:33; times corrected 10:52 per file mtimes). Code: code/. Raw outputs: out/.

## Verdict
**FAIL for M=1 (preregistered PASS not met).** No exact construction reaches E[T] ≤ 0.9·UB at α=1.5 on the median X1 context.
- Best exact construction for M=1 is **RC (recycled CFTP+Mendo)**. On X1 (1024 contexts, exact quadrature), median RC/UB is
  1.0000 / 0.9992 / 0.9656 [0.9644, 0.9674] / 0.8653 [0.8597, 0.8717] at α = 1.1 / 1.25 / 1.5 / 1.75.
- Batch side result (outside the M=1 criterion): RC stays exact and i.i.d. across outputs when the buffer is kept.
  Measured per-output cost / UB at M=128 is 0.78–0.83 on small p and 0.58 / 0.74 on Zipf V=2000 at α=1.25 / 1.5.
  ICLR #31517 (line 534) lists "sharing samples across outputs as in batch settings" as an open question.
- Clear explanation (below): every exact scheme built from independent restarts is ≥ (1+Z_b)/Z_α, so CFTP+Mendo is exactly
  optimal in that class. Its whole gap to LW (the 1/d factor) is the cost of **rejected** gate scans. A scheme can beat UB
  only by not paying for those scans; on X1, not paying them would cut cost by 10% / 25% / 41% / 33% at α = 1.1 / 1.25 / 1.5 / 1.75
  (rej-gate share of UB). Every non-regenerative candidate we tested is either biased or no cheaper.

## U0. Exact decomposition (Mendo, closed form, checked by MC in out/, mendo_check)
For a gate on x with p = p_x:
- E[N; accept] = p^b + d(1−p)p^{−d}
- E[N; reject] = (b + dp)p^{−d} − p^b ≈ b·p^{−d} for small p
- UB = (1 + Σ p_x E[N;acc] + Σ p_x E[N;rej]) / Z_α

On X1 (x1_floor.log, 1024 contexts), (proposal + accepted-gate part) / LW has median:

| α | 1.1 | 1.25 | 1.5 | 1.75 |
|---|---|---|---|---|
| (proposal + accepted-gate) / LW | 1.00001 | 1.0005 | 1.045 | 1.245 |

So **LW ≈ CFTP+Mendo with the rejected scans removed**. The gap UB − LW is almost exactly the rejected-scan cost; its share of UB is
0.100 / 0.249 / 0.407 / 0.331. The proposal share is 0.000 / 0.002 / 0.118 / 0.380.

## U1. Regenerative class theorem (proof sketch; tight)
Class: i.i.d. restarted attempts. In each attempt a proposal shows the candidate x once, then a gate on fresh draws accepts it,
with P(acc ∧ x) = c·p_x^α.
- Wald on the gate: E[#x in gate] = p_x·E[gate length], and accepting needs a second sighting (on Y=i, N_i ≥ 2; ICLR Thm 2 gives N ≥ J_⌈α⌉).
  Hence E[gate | x] ≥ c·p_x^b / p_x.
- Therefore E[T] ≥ 1/(c·Z_α) + Z_b/Z_α, with c ≤ 1/max_x p_x^b. For a p-independent c ≤ 1 this is exactly UB, so **CFTP+Mendo is optimal in this class**.
- Mendo is exactly Wald-tight here: E[N] = p^{−d}.

What the class leaves out:
- (a) A p-dependent c > 1, i.e. the "unknown constant cancels" trick. See U3.
- (b) Proposals that already show x twice ("route b"). For fixed-length proposals these contribute O(p_x²), negligible for tail tokens.
  To get p_x^α they need heavy-tailed lengths; a sliding-pair version needs Σ_k a_k = ∞ (a_k = coefficients of p^{−d}), so it is not normalisable.
- (c) Non-regenerative schemes. See U2.

## U2. Non-regenerative candidates (out/nr_exact.log, nr4_*.log, rc_*.log)
χ² columns: two test p (p=[.5,.3,.15,.05] and p=[.4,.2,.1,.1,.1,.05,.05]) × α ∈ {1.25, 1.5}, 2×10^5 samples per cell, pass = p > 0.001.

| Construction | Exact? | E[T]/UB on the 4 small-p cells | Verdict |
|---|---|---|---|
| NR1: parallel Mendo race (every first sighting starts a clock; first success wins) | **No** (χ² p ≤ 1e−216; biased toward the heavy label, light labels under-output by 30–60%) | 0.49–0.66 | KILL |
| NR2: rejection-tail transfer (the tail that triggered rejection becomes the next candidate) | **No** (p ≤ 1e−41; biased toward light labels) | 0.88–0.96 | KILL |
| NR3: stationary/Palm race (first event after 0, thinned by 1/L) | Yes (4/4) | 1.87–2.69 | KILL (exact but worse: acceptance stays Z_α and each attempt inspects more positions) |
| NR4: cftp(k)-style chain on Palm events, φ(x) = x if x was sighted | **No** (3.2×10^6 runs, z = −27.6 on the smallest label) | — | KILL |
| Stop-gate coin, r=2 (P4 trick, k=1) | Yes (4/4, χ² p ≥ 0.34) | 1.47–1.65; measured matches predicted (r/μ_r)^b/Z_α + r·Z_b/Z_α to 0.1% | KILL for α<2 (see U3) |
| **RC** recycled CFTP+Mendo | **Yes** (M=1: 4/4; M=16: 4/4, and consecutive-pair χ² 4/4) | M=1: 0.88–0.97; M=16: 0.65–0.85 | Best; M=1 gain too small |

Analytic obstructions (proof sketches):
- **Analyticity.** Any event decided within a bounded time is a polynomial (or entire function) of p. Hence:
  - a label-local race cannot give each label an exponential/Weibull clock with rate ∝ p^α. These clocks are the only way to obtain exact Luce/argmin probabilities.
  - A cftp(k)-style chain with pointwise detailed balance needs a firing density f_p(t) = p^α·e^{−pt}·h(t). That is non-analytic at fixed t, so it is impossible for fractional α. For integer k, f = p^k t^{k−1} e^{−pt}/(k−1)! works; this is exactly why ICLR's cftp(k) is exact.
- **Information accounting.** A reused draw is a biased indicator. The only free correction is RC's: one fresh J-coin, needed only when the reused sample equals the candidate. Everything else costs one fresh draw per reused draw.
- **Why RC barely helps at M=1.** RC's cost is about E[A] + E[max_k S_k], where CFTP pays E[A] + Σ_k S_k (A = number of attempts, S_k = gate scan length of attempt k).
  - The tail scan length is heavy-tailed and truncated near 1/p. Long scans are rare, so a single output rarely has two of them, and max ≈ sum.
  - The first rejected long scan in a run must still be drawn fresh. This is exactly the U0 rejected-scan term.
- **One-direction relaxation.** Under perturbations of p_i alone, the conditional law {N_i = 2, T/m ~ Gamma(d, 1)} (uniform-m limit) meets every likelihood-ratio constraint, because E[r^2 e^{−(r−1)S}] = r^α. So **LW is the best bound obtainable from single-label constraints**. A bound above LW must use joint and stopping-time realizability constraints, plus exactness at tiny p.

## U3. "Unknown common constant cancels" for b<1 (input b)
- The trick only changes c in U1. For any gate (linear coin or not), Wald still gives a gate term ≥ Z_b/Z_α. So the most it can remove is part of the proposal term:
  UB → (max p^b + Z_b)/Z_α. On X1 the median ratio of that ideal to UB is 1.0000 / 0.9997 / 0.976 / 0.872 (min 0.906 at α=1.5).
  This is an upper bound on any possible gain; no construction reaches it.
- **The P4 coin itself does not help.**
  - It has bias w = p·μ_r/r and costs μ_r draws per flip.
  - The Mendo gate then costs r·Z_b/Z_α. Hence E[T] = (r/μ_r)^b/Z_α + r·Z_b/Z_α.
  - Since Z_b ≥ 1 for b<1, r·Z_b ≥ 1 + Z_b for every r ≥ 2. So it is **always worse than UB on α∈(1,2)** (1.5–1.65× on small p, measured).
  - Its gain belongs to the k ≥ 2 proposal term, consistent with the P4 finding being for α ≥ 2.
- Any linear coin of the form "Wald count/r" has cost/constant = r. Tightness needs r=1 and a window with no repeated label, which is not a stopping time. So no linear coin beats Mendo's p^{−d}.

## Input a: ICLR'27 #31517 main.pdf (main.txt)
- Thm 2 (lines 162–165): every universal exact sampler outputs a label already seen ≥ k times, so N ≥ J_k. For α∈(1,2) this means N_i ≥ 2. It is weaker than LW and consistent with our proof that N_i ≥ 2 on Y=i.
- Non-integer powers are handled only for α ≥ 2: "q_k + Mendo coin", the CALM two-stage scheme (lines 531–533). For α∈(1,2) this is exactly CFTP+Mendo with k=1; there is no new α<2 construction.
- Open questions listed at line 534: "collision scale for fractional powers" and "sharing samples across outputs as in batch settings". RC is an exact answer in the direction of the second.
- Line 1280 notes their construction "need not be optimal among all universal exact samplers". I found no lower bound for fractional α and nothing resembling recycling.

## Consistency with the lower-bound line (lower/out)
- K=2, p*=0.5: their LP is ≈ LW for α ≤ 1.5 (γ ≈ 0.0001–0.04), γ = 0.21 at 1.55, 0.70 at 1.75, 0.91 at 1.9. K=3 uniform at α=1.5: LP ≈ LW.
- My reading: γ ≈ 0 is what U2's one-direction relaxation predicts for any relaxation that is effectively only enforced near p* (≤ elsewhere, finite horizon). Their LP leaves tiny-p behaviour almost free.
- So LP ≈ LW is **not** evidence that a better algorithm exists. Suggestion for them: impose two-sided tolerance on the whole grid, and add exactness along a family p_x → 0, which is where U0 places the gap.

## Batch (side result, outside the M=1 criterion)
rc2_batch.log, and rc_exact.log for M=16 via rc.py. Columns are per-output cost / UB. Exactness: bucket χ² and consecutive-pair χ² all p > 0.05 where defined; on the 4-label p the bucket χ² is NaN because the 5th bucket is empty, and rc_test.py covers that p.

| Spectrum | α | M=1 | M=16 | M=128 |
|---|---|---|---|---|
| [.5,.3,.15,.05] | 1.25 | 0.971 | 0.829 | 0.781 |
| [.5,.3,.15,.05] | 1.5 | 0.943 | 0.851 | 0.829 |
| Zipf V=2000 (top 0.6) | 1.25 | 0.98±0.04 | 0.92±0.05 | 0.585±0.025 |
| Zipf V=2000 (top 0.6) | 1.5 | 1.11±0.11 (MC noise, heavy tail) | 0.88±0.08 | 0.738±0.056 |

- Zipf V=20000: running under nohup (out/rc2_batch_V20000.log), **UNFINISHED** at writing.
- Gains grow with M. Tag accumulation (p(E) → 1) limits them; a smallest-tag-first order is untested.
- X1-scale batch numbers are not measured. The Python per-draw simulator cannot handle 1e10-length scans; a multiset/hypergeometric buffer is needed.

### Note (10:48 EST)
- **RC never costs more than CFTP+Mendo in expectation (provable).** Each gate's emulated scan has the same law as CFTP's.
  Its fresh draws are (scan length − reused entries) + (number of J-coins), and a J-coin is needed only when a reused entry
  equals the candidate. So fresh ≤ scan length on every path, and E[RC] ≤ UB per output.
- **The Zipf V=20000 runs are noise.** Measured M=1: 1.12±0.19 and M=16: 1.30±0.18 (×UB). Both point estimates sit above the
  bound of 1, so the excess is MC noise from heavy tails (a few runs with very long scans), not a real cost increase.
- Pair χ² there: p = 0.015, which passes the 0.001 threshold.
- **Exact quadrature is the reliable M=1 number.** The rc_analytic quadrature (out/rc_analytic_x1.log) has no MC noise.
- **Quadrature caveat:** the check E[S] = Z_b is off by up to 3–4.6% at α ≤ 1.25 because the s-grid is cut at 1e15.
  The RC/UB ratios at those α are ≈ 1 either way.
