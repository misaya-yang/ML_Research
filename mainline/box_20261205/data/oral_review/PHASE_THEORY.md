# Phase transition in batch exact power sampling — theory + new gate (A/B/C)

Box: `/workspace/icml_audit/oral_review/` · code/data: `phase/` (A), `phase/B/` (B) · written 2026-12-04 EST.
No repo writes; all numbers below are produced by the scripts named next to them (box CPU, ≤16 procs).

## 0. Headline (Oral-level claims, each backed below)

**Theorem (integer/fractional phase transition).** Let IND(p,α,M) be the optimal expected raw-query cost of producing M i.i.d. exact samples of q_α ∝ p^α by M independent single-sample algorithms, and JOINT(p,α,M) the optimum over exact joint (ordered, i.i.d.-output) algorithms, both with unknown p.

* **Integer α=k:** sup_{p,M} IND/JOINT ≤ C_k. Batching buys only a constant.
* **Fractional α=k+β:** on U_N, IND/JOINT = Θ̃_α(min(M, N^{1/α})) — unbounded jointly in (M,N); for fixed M it grows to Θ(M/log) as the entropy grows.

The advantage is governed by **two spectral quantities of p**, which fully explain the empirics:
* bulk: λ=‖p‖_α (Rényi-α), the joint rate is M/λ while IND = M·d·Z_{α−1}/Z_α;
* tail: W_M = E_{q^{⊗M}} max_j 1/p(X_j), a lower bound for every joint algorithm.

**Measured (new exact gate HL-A, §B), cost / independent floor (floor_sup), 1.0 = break-even:**

| α (frac) | law | M=64 | 256 | 1024 | 4096 | 16384 |
|---|---|---|---|---|---|---|
| 1.75 (.75) | U65536 | 1.85 | 0.632 | **0.263** | **0.129** | **0.087** (11.5×); M=65536: **0.067** (15×) |
| 2.75 (.75) | U65536 | – | 1.323 | **0.858** | **0.732** | **0.616** (1 run; 1 censored) |
| 2.75 (.75) | U262144 | – | – | **0.618** | – | – |

At frac(α)=0.75, the best tuned simple two-clock gate gives 1.097 (U4096), 0.845 (U16384), 0.625 (U65536) at M=1024. HL-A gives 0.467, 0.325, 0.263 on the same laws. At α=2.75 no simple/independent design can beat the floor (class bound §A.3). HL-A beats it (U65536, U262144).

Exactness of HL-A (adaptive): 12/12 joint χ² pass (min p=0.016, 100k groups each). Negative control (keep duplicate rows) is rejected 10/12 (p down to 1e-50); the 2 misses are on R3, where the anomaly mass is ~1e-3.

## A. The simple two-clock gate: exact cost and the crossing boundary

Notation: α=k+b, d=1−b, Z_s=Σp_i^s, H_s = ln Z_s/(1−s) (Rényi entropy), floor_simple = M·d·Z_{α−1}/Z_α.

### A.1 Per-ticket identity (repo design)
Candidate i (exact q_k draw, for k=1 one raw draw). Type I is chosen w.p. p_I=x/(1+x), x=Lb/d. It costs one extra check draw, and its success needs check=i before H. Type II waits for an i-mark before a Pareto H. Per-candidate success is s_i=(1−p_I)L^bΓ(d)p_i^b, so outputs ∝ p^α (exact). Per-ticket success is a_c=(1−p_I)L^bΓ(d)Z_α/Z_k·(k-normalisation).

### A.2 Candidate stage: exact Wald cost and its minimum (rigorous)
Tickets are i.i.d. until the M-th success, so by Wald E[cand draws] = M(1+p_I)/a_c, plus at most one batch of overshoot. With (1+p_I)/(1−p_I)=1+2x:

  E[cand] ≥ M (1+2Lb/d) / (L^b Γ(d) Z_α).

Minimising over L gives L*=1/2 exactly: f′=0 ⇔ 2b(1−b)/d=b/L. So

  **E[cand] ≥ M·2^b /(Γ(1+d) Z_α),  i.e.  y_simple ≥ θ(b)/Z_b = θ(b)·e^{−d·H_b(p)},  θ(b)=2^b/(dΓ(1+d)).**

θ = 1.24 (α 1.1), 1.73 (1.25), 2.31 (1.375), 3.19 (1.5), 4.63 (1.625), **7.42 (1.75)**, 19.6 (1.9).

**Crossing boundary (necessary condition):** the simple gate can beat the floor only if H_b(p) > ln θ(b)/d. Equivalently N_eff := Z_b^{1/d} > θ(b)^{1/d}, e.g. N_eff > 3,030 at b=.75 and > 10 at b=.5. Test: 0 violations in 1,938 S7/S8/S9 cells (`phase/a_analysis.py` → `a_rows.json`). Measured candidate cost / bound: median 1.31–1.35.

### A.3 Class bound: why "never at frac ≥ .75" is structural for this gate family
Any universal gate where each ticket pays ≥1 fresh candidate draw and accepts with c·p^b (c≤1) needs ≥1/Z_α draws per output. It therefore beats the floor only if Z_b>1/d. For α>2 with p-candidates it never can (Z_{α−1}≤1). With exact q_k candidates, per-output cost is ≥ OPT_1(q_k)·Z_k/Z_α. By the KL lemma (0.024/λ_k) this cannot beat the floor on flat laws for k=2, b>1/2. The simple gate is within 2^b of the best in-class design. Pure shared-clock (Poisson-time) gates cannot be exact, because S(x) is bounded-analytic and c·x^b is not. **So beating the floor at frac ≥ .75 requires shared candidates, i.e. the hash-logistic theorem architecture (§B).**

### A.4 Clock stage and the full predictor (upper bound, tight to ×2)
Labels run independent FIFO queues on the Poissonised stream. With π_i the type-mix and S_i the service time:
clock ≈ n_full·max(T_thr(B),T_tail(B)) + max(T_thr(B_last),T_tail(B_last)), where
T_thr=max_i B π_i E S_i, T_tail=∫(1−exp(−BΣπ_i P(S_i>t)))dt, and B_last = remaining/s (early stop).
For independent waits, E max ≍ inf_t[t+ΣE(W_i−t)_+] within a factor of 2, so this is an upper bound tight to ×2.
Total predictor = Wald candidate (exact) + clock, with no fitted parameters (`phase/a_clock.py` → `a_pred.json`):

| set | clock meas/pred median [p5,p95] | corr log y | beat/no-beat acc | trivial | fitted S9 rules |
|---|---|---|---|---|---|
| S7 | 1.02 [0.69,1.34] | 0.966 | **0.952** | 0.633 | – |
| S8 | 1.01 [0.80,1.15] | 0.991 | **0.950** | 0.565 | – |
| S9 | 1.01 [0.66,1.51] | 0.970 | **0.926** | 0.573 | HYBRID .886, continuous .932 (in-sample) |

S9 accuracy by α: 1.1 .925 · 1.25 .80 · 1.375 .875 · 1.5 .917 · 1.625 .967 · 1.75 1.0 · 1.9 1.0.

**Mechanism of the empirical thresholds.**
* As frac→1, θ(b) blows up (7.42 at .75, 19.6 at .9). The candidate term alone is θ/Z_b, and S9's Z_.75 has median 4.04 and max 8.84.
* At frac ≈ .5 the clock-tail term dominates. It scales as N_eff·ln M/M per output, so it is beaten only for M/ln M ≳ 1/d.

The boundary is therefore not "frac=0.5" but **d·H_b(p) > ln θ(b) (+ tail)**. Prediction: at frac .75 the simple gate wins once N_eff ≫ 3,000. Verified:
* U4096: 1.097 (loses, N^{.25}=8.0≈θ).
* U16384: **0.845** (wins; bound 0.656).
* U65536: **0.625** (bound 0.464), at M=1024 (`phase/B/simple_ext.jsonl`).

S9's "never at .75" is a finite-support effect, predicted exactly by θ(b).

Uniform asymptotics: per output ≈ 2^bN^b/Γ(1+d) + N ln M/M versus d·N for the floor. So the simple gate's advantage over the floor is ≤ N^d/θ(b): unbounded only through entropy, and bounded for a fixed p.

## B. HL-A: a practical exact gate that attains the theory rate at frac ≥ .75

### B.1 Design
HL-A is the repo's hash-logistic theorem algorithm (`universal_one_log_reference.py`, copy `phase/B/uref.py`) with three knobs (`phase/B/uref_t.py`):
1. **Scale boost** b ← min(1, 2·b_pilot). The theorem pilot b=1/(tA^{1/α}) under-shoots by ~2×; the clip removes the old `scale_precision` aborts (fails went from up to 87% → 0).
2. **Row multiplier** J = ⌈3·(M − #outputs)⌉ rows per cycle (theorem: J=M).
3. **ADAPT**: the next cycle's scale is b·(ŝ/s*)^{1/α}, with ŝ=−log(1−fired/J) and target singleton rate s*=(α−1)/α (the optimum of marks-per-output (k+1)/(b·s)).

### B.2 Exactness proof (joint)
Fix a cycle and condition on its design (b,J,K) and on the hash h. Rows are i.i.d. (thinning plus FIFO fresh increments, theorem §3). Each row falls into exactly one category: {none, duplicate, singleton-rejected, singleton-accepted-with-label x}. P(accepted with label x | h, design) = U_h·(p_x/b)^α, which is ∝ p_x^α for every h (theorem §3, alias-robust).

Given all category counts, the multinomial structure makes the accepted labels i.i.d. q_α, in row-index order. All of these quantities are functions of the category counts only:
* the number of outputs;
* `fired` = #none-complement;
* hence the next design (scale, J).

The next cycle runs on fresh tapes. By induction the concatenated output stream is i.i.d. q_α and independent of every design decision. Truncation to the first M by position is a stopping rule on counts. ∎ The same argument covers deterministic design maps (c, J-multiplier). No result depends on finish times.

**Test** (`phase/B/t_exact2.py` → `exact2.log`, `exact_v2_adapt.json`; ADAPT on, c=2, rm=3). Settings: p∈{A3=[.5,.3,.2], B5=[.4,.25,.15,.12,.08], R3=[.9,.09,.01]}, α∈{1.75,2.75}, M∈{2,3}, 100k groups each, joint χ² on M-tuples (merged cells).
| p | α | M | joint χ² p (exact, 100k groups) | neg-control p (25k groups) |
|---|---|---|---|---|
| A3 | 1.75 | 2 | 0.738 | 2.9e-06 |
| A3 | 1.75 | 3 | 0.62 | 9.2e-07 |
| A3 | 2.75 | 2 | 0.87 | 9.3e-26 |
| A3 | 2.75 | 3 | 0.482 | 2.5e-50 |
| B5 | 1.75 | 2 | 0.997 | 3.7e-4 |
| B5 | 1.75 | 3 | 0.164 | 6.5e-3 |
| B5 | 2.75 | 2 | 0.0158 | 2.8e-10 |
| B5 | 2.75 | 3 | 0.692 | 1.3e-46 |
| R3 | 1.75 | 2 | 0.176 | 3.6e-4 |
| R3 | 1.75 | 3 | 0.359 | 1.3e-4 |
| R3 | 2.75 | 2 | 0.275 | 0.056 (anomaly mass ~2e-3) |
| R3 | 2.75 | 3 | 0.844 | 0.35 (same) |

All 12 exact configs pass (min p 0.016; Bonferroni threshold 0.004); the negative control is rejected at p<0.01 in 10/12. Scope: small supports, M≤3. Large-M exactness rests on the proof, not on a χ² test.
* The earlier non-adaptive run (`exact_v1.log`) also passes 12/12.

### B.3 Cost vs floor (floor_sup, the per-sample witness lower bound)
`phase/B/big.py` (1 group per run, raw draws counted incl. pilots and every rejection), summary `phase/B/summ.py`:

| law | α | M | runs | HL-A y mean ± se | range |
|---|---|---|---|---|---|
| U16384 | 1.75 | 1024 | 6 | 0.325 ± 0.020 | 0.240–0.366 |
| U65536 | 1.75 | 64 | 3 | 1.851 ± 0.405 | 1.193–2.590 |
| U65536 | 1.75 | 256 | 3 | 0.632 ± 0.094 | 0.510–0.818 |
| U65536 | 1.75 | 1024 | 6 | 0.263 ± 0.019 | 0.199–0.340 |
| U65536 | 1.75 | 4096 | 3 | 0.129 ± 0.009 | 0.115–0.144 |
| U65536 | 1.75 | 16384 | 3 | 0.087 ± 0.004 | 0.080–0.091 |
| U65536 | 1.75 | 65536 | 2 | 0.067 ± 0.010 | 0.057–0.077 |
| U262144 | 1.75 | 1024 | 2 | 0.250 ± 0.013 | 0.236–0.263 |
| U16384 | 2.75 | 1024 | 4 (cmp) | 1.449 ± 0.060 | loses (below predicted crossover N≈1.5e4–6e4) |
| U65536 | 2.75 | 256 | 3 | 1.323 ± 0.049 | 1.228–1.387 |
| U65536 | 2.75 | 1024 | 6 | 0.858 ± 0.031 | 0.778–0.968 |
| U65536 | 2.75 | 4096 | 2 | 0.732 ± 0.067 | 0.665–0.799 |
| U65536 | 2.75 | 16384 | 1 (+1 censored) | 0.616 | – |
| U262144 | 2.75 | 1024 | 3 | 0.618 ± 0.073 | 0.508–0.757 |

On U65536 at α=1.75, the advantage over the independent floor grows monotonically in M: ×0.54, 1.6, 3.8, 7.8, 11.5, 15 for M=64…65536. That is the "unbounded in M" side of the theorem, at fixed p.

Censor note: one U65536/α=2.75/M=16384 run ended with the reference code's `arrival_clock_precision` float abort (an implementation precision cap, counted as a failure, not averaged in).

Comparison on the same cells (`phase/B/cmp.py` → `cmp_results.jsonl`, 4 HL reps; simple = best of 16 (L,Bm) on 48 reps then 256 eval reps, which favours the baseline):

| cell (α=1.75, M=1024) | simple two-clock | HL-A |
|---|---|---|
| U1024 | 1.495 | **0.597±0.028** |
| U4096 | 1.097 | **0.467±0.016** |
| U16384 | 0.858 | **0.333±0.022** |
| dir9_b2.0_N4096 | 1.155 | **0.728±0.074** |
| zc_s0.5_c4096_N16384 | 1.262 | 1.288±0.19 |
| geo_r0.999 | 1.332 | 1.321±0.07 |
| step_k32_t0.4 | 1.902 | 5.10±0.66 |
| N1 lambada ×6 contexts | 1.34–2.29 | 2.85–6.2 |

| α=2.75, M=1024 | simple (q_2 naive candidates) | HL-A |
|---|---|---|
| N1 lambada-02171 | 215.1 | 10.1 |
| N1 lambada-01275 | 97.6 | 11.0 |
| U65536 | (class bound: cannot beat) | **0.858** |
| U262144 | – | **0.618** |

### B.4 What controls HL-A: fitted cost law and the tail phase
A two-term fit over all 30 cmp cells (`phase/B/fitW.py`, NNLS) gives

  **cost_HL ≈ 12.5·M/λ + 0.24·L·W_M**,  L=1+ln((M+2)/λ).

The measured/fit ratio has median ≈1.4 and range 0.57–3.9. This is exactly the theorem's upper bound shape O(M/λ + L·W_M).
* Flat or high-entropy laws: W_M ≪ floor, so HL-A wins and the advantage grows like M/L (U65536 table).
* N1 LM next-token histograms (2^20-draw p̂, ~10^5 labels with a heavy rare tail): **W_M ≈ floor**. Example: lambada-02171 at α=1.75, M=1024 has W_M=3.8e5 vs floor 4.1e5. The tail term alone ×L≈10 loses.

This is a second phase, the **tail-dominated phase**. Because every exact joint algorithm pays Ω(W_M) (theorem §5 lower bound), the optimal advantage there is bounded by the ceiling G* := floor/(M/λ+W_M), up to constants. On 64 N1 contexts (`phase/B/ceiling.py` → `ceiling_n1.json`, median [max]):

| α | M=32 | 128 | 1024 | 8192 |
|---|---|---|---|---|
| 1.25 | 1.8 [3.3] | 5.4 [12] | **43 [98]** | 323 [682] |
| 1.5 | 0.72 | 1.1 | 5.3 [22] | 37 [129] |
| 1.75 | 0.33 | 0.41 | 0.83 [3.5] | 3.3 [18] |
| 2.25–2.75 | 1.4–1.6 | 1.7–1.9 | 2.1–2.3 | 2.2–3.0 |

So on real LM distributions the joint win is large at small frac (α=1.25: ceiling ≈43× at M=1024) and shrinks as frac→1. That is the same direction as the simple gate, now with a theory-grounded ceiling. HL-A measured at α=1.25, M=1024 on three N1 contexts: y = 1.85±0.39 (lambada-00475), 1.29±0.25 (01164), **0.59±0.09** (01901), 3 runs each. The simple two-clock gate on the same three cells (best of 12 (L,Bm), 32 reps, in-sample selection) gives **0.37, 0.16, 0.064**. So **at small frac on real LM histograms the simple gate is the right algorithm (up to 15.6× faster than the floor)**, and HL-A is the right algorithm on high-entropy laws at frac ≥ .75. Neither dominates; the phase diagram picks the gate.

## C. Proof status of the main bound — what is complete, what is the exact missing lemma

Source: `src/Claude_worksapce/theory_extension_20261204/EXACT_JOINT_ONE_LOG_MAIN_THEOREM.md` (+ `FINAL_ONE_LOG_abe9529_INDEPENDENT_AUDIT.md`).

**Complete (audited):**
* Upper: E T ≤ C_α(M/λ + L W_M).
* Lower: E T ≥ c_α(M/λ + W_M).
* The per-sample witness floor: an output label i needs ⌈α m_i⌉ observations of i, giving IND ≥ M·E_q[(d+αq)/p] = floor_sup.

**Phase theorem from these:**
* *Fractional.* On U_N, IND ≥ dMN and JOINT ≤ C(M N^{1−1/α} + N log(MN)), so IND/JOINT ≥ c·d·min(N^{1/α}, M/log(MN)). The lower bound gives IND/JOINT ≤ C·min(N^{1/α}, M). ∎
* *Integer k.* JOINT ≥ c·M/λ_k (KL boost, valid for every α), and IND ≤ M·O_k(1/λ_k) by the integer engine (Lemma I below). So IND/JOINT ≤ C_k uniformly in (p,M). ∎

**Remaining lemmas:**
1. **Lemma I (integer engine pass rate) — gap closed here.** The engine: pilot m = first k-collision index, a fresh size-m batch, a uniform equal-label k-tuple C removed, residual V, pass w.p. W(C)/max_{|H|=k}W(V+H) with W=Σ(·)_k. Proof that the pass rate is ≥ c_k:
   * Let A = {some label count ≥ k}. Then W(C)=k! on A.
   * (v+k)_k ≤ C_k(1+(v)_k) gives max_H W(V+H) ≤ C_k(1+W(V)).
   * Since x↦1/(1+x) is convex, conditional Jensen gives P(pass | m) ≥ P(A)·k!/(C_k(1+E[W(V)|A])) ≥ k!·P(A)²/(C_k(P(A)+(m)_kZ_k)).
   * On the constant-probability pilot event λ_k m ∈ [c,C] (theorem §2), P(A) ≥ e^{−1}/k! and (m)_kZ_k ≤ C^k, so P(pass) ≥ c_k.
   * Fresh tries make the integer per-sample cost O_k(1/λ_k). The doc's "Jensen" step is correct in direction; it only lacked these two lines.
2. **Lemma T (log-free phase II).** It would close the remaining log gap: is there an exact joint verifier whose completion time is O(W_M + M/λ)? The literal packet provably pays Ω(N log M) on U_N (theorem §31–47), so this is architectural. It is **not needed** for the phase theorem: the separation min(N^{1/α}, M/log) is already unbounded. Empirically the log term has constant 0.24.
3. **Constants.** c_α from the KL lemma is 0.024 (Job-1 review). The fitted upper constants are 12.5 / 0.24 (§B.4). The paper should state rates, not constants.

## Files
`phase/a_analysis.py, a_clock.py, a_rows.json, a_pred.json` (A) · `phase/B/uref_t.py` (HL-A), `t_exact2.py`, `exact2.log`, `exact_v2_adapt.json`, `big.py`, `big*.jsonl`, `cmp.py`, `cmp_results.jsonl`, `simple_ext.py`, `simple_ext.jsonl`, `fitW.py`, `ceiling.py`, `ceiling_n1.json`, `summ.py` (B) · compiled simulator `phase/bin/jsim2` (from `g4_calm/code/jsim2.cpp`).


## D. Proven vs measured vs conjecture (strict separation)

**PROVEN (analytic; proof in this file or the audited repo theorem):**
* A.2: Wald lower bound for the simple gate, y ≥ θ(b)/Z_b, with L*=1/2.
* A.3: class bound y ≥ 1/(d Z_b) for single-fresh-candidate gates; no p-candidate design beats the floor for α>2.
* B.2: exactness of HL-A with the adaptive scale and rows (multinomial-category argument plus fresh tapes).
* C: integer side IND/JOINT ≤ C_k (needs Lemma I, proof given in C.1). Fractional side IND/JOINT ≥ c·min(N^{1/α}, M/log(MN)) on U_N and ≤ C·min(N^{1/α}, M), from the audited theorem plus the floor.

**MEASURED (CPU sim, files listed):**
* The parameter-free simple-gate predictor gets 0.926–0.952 beat/no-beat accuracy.
* HL-A tables (§B.3).
* Exactness tests (§B.2).
* Fit cost ≈ 12.5 M/λ + 0.24 L W_M (median ratio ≈1.4, range 0.57–3.9).
* N1 ceilings G* (these use lower-bound shape with constant 1; the true c_α is unknown, so G* is a scale, not a theorem number).

**CONJECTURE / NOT SHOWN:**
* Lemma T (log-free phase II, O(M/λ+W_M)).
* That HL-A constants transfer to GPU wall-clock (all costs are raw-draw counts).
* That the simple-gate grid optimum is not in-sample-optimistic (selection and eval use the same reps for N1 α=1.25; baseline-favourable).
* HL-A on N1 at α≥1.75 does **not** beat the floor (2.8–6.2×); the ceiling suggests at most O(1) is possible there for M≤1024.

**Not found:** GEMINI_INDEPENDENT_REVIEW.md. It is absent from all four Air worktrees and from git history (`git log --all -- '*GEMINI*'` is empty) as of 17:30 EST.

## E. Real LM histograms (N1/N2): tail diagnosis, a proven lower bound, and HL-R (added 18:10 EST)

Data:
* N1 = 64 contexts, `g4_calm/nhist/run64`; N2 = 36 contexts, `g4_calm/nhist2/p36`.
* p̂ is the empirical histogram from 2^20 raw draws. All statements are about p̂, not the true p.
* Code: `phase/T/diagW*.py` (outputs `diagW*.json`) and `phase/B/uref_r.py`, `runc.py`, `rep_an.py`, `simple_ho.py`.

### E.1 What drives the tail (measured)
**Share of the floor's Σq/p by p̂ count** (α=1.75, the same at every M):

| count of the label in 2^20 draws | 1 | 2 | 3–10 | 11–100 | >100 |
|---|---|---|---|---|---|
| N1 | 30% | 4% | 18% | 31% | 18% |
| N2 | 30% | 4% | 17% | 30% | 19% |

At α=1.75 the cost comes from the **rare tail**. The top token is not the driver.
* The label that realises W_M has count 1 in 44% (N1) / 38% (N2) of groups at M=1024.
* W_M/floor median, N1: 2.20 (M=128), 1.49 (512), 1.16 (1024), 0.49 (4096), 0.13 (16384).

At α=2.75 the picture flips: 97% of the floor comes from labels with count >100. q_max has median 0.65 (N1) and 0.74 (N2), so the head token dominates.

### E.2 Proven: a hard lower bound for every exact joint sampler
**Lemma W.** For any algorithm that is exact for all p, conditional on the output multiplicities m:
E[T | Y] ≥ max_i (⌈α m_i⌉ − α m_i + α M q_i)/p_i.

Proof:
1. Tilt p_i with the relative complement fixed. The score identity gives t·E[T|Y] = E[N_i|Y] − α m_i + α M q_i.
2. N_i ≥ ⌈α m_i⌉ a.s. This is the nonnegative-polynomial witness argument, the same one as in Dots' `ORAL_ZIPF_BATCH_DEADLINE.md`, which I checked.

So y = cost/floor_sup ≥ y_LB := E[max]/floor_sup, computed by MC (300 groups; 100 for M ≥ 4096).

Median y_LB [smallest over contexts]:

| α \ M | 32 | 128 | 512 | 1024 | 4096 | 16384 |
|---|---|---|---|---|---|---|
| 1.5 (N1) | 0.70 [0.42] | 0.44 [0.17] | – | – | – | – |
| 1.75 (N1) | – | 0.57 [0.29] | 0.38 [0.12] | 0.29 [0.065] | 0.12 | 0.050 |
| 2.75 (N1 and N2) | – | 0.90 [0.77] | 0.90 | 0.90 | – | – |

**Consequences:**
* **At α=2.75 on real LM histograms, no exact joint algorithm can be more than ≈1.1× below the independent floor (median; ≤1.3× in the best context).** This is a theorem-grade "no headroom" result for the head-dominated phase. A head/tail split cannot help here, so I did not build one.
* At α=1.75 the headroom is real but needs large M: up to 3.4× at M=1024 and 20× at M=16384 (median).

### E.3 HL-R: recycle phase-1 marks inside phase-2 verification (exact)
**Change** (`uref_r.py`, otherwise identical to HL-A): each bucket j stores the labels of its own phase-1 marks. Verification of j's rows consumes these stored labels first, then fresh shared-tape marks.

**Exactness proof.** Thinning a rate-1 Poisson tape gives independent bucket streams. Inside bucket j, mark labels are i.i.d. ∝ p_x/P_j and independent of every arrival time. The logistic factories, the firing pattern, the singleton/duplicate status, the stopping of phase 1, and ADAPT's `fired` count all depend only on bucket-level arrivals. So the stored labels followed by the fresh labels form an i.i.d. within-bucket sequence, independent of the design. The verifier's law is unchanged, and the category/multinomial argument of §B.2 applies. ∎

Without aliasing, every bucket holds one label, so HL-R has the same output law as HL-A; it just skips paid draws.

**Exactness tests** (`t_exact_r.py` → `exact_r.log`; `t_exact_rbig.py`; `t_r3.py`). ADAPT is on, c=2, rm=3.
* Main run: 24 configs (p ∈ {A3, B5, R3} × α ∈ {1.75, 2.75} × M ∈ {2, 3} × width ∈ {forced aliasing (width power 1), default}). Groups per config: 100k under aliasing, 50k at default width. All pass at Bonferroni 0.05/24; the minimum p is 0.0071 (R3, α=1.75, M=3, default width).
* The four lowest-p configs were rerun on fresh seeds with 408k groups each: p = 0.27, 0.82, 0.23, 0.037.
* R3, M=3 head-to-head, 204k groups each: HL-A p=0.10, HL-R p=0.355. Every marginal has |z| < 2.3.
* Negative control (reuse the candidate mark as its own match, under aliasing) is rejected in 12/12 at p < 0.025 (8/12 at p < 0.01), minimum 1.8e-46.

**Cost on held-out contexts (α=1.75).**
* Tuning (c ∈ {1,2,4} × rm ∈ {1.5,3,6}) used 16 N1 contexts with their own seeds; the choice was c=2, rm=3 at every M.
* Reporting used the other 48 N1 contexts plus all 36 N2 contexts with fresh seeds, 2–3 runs per context.
* Bootstrap is over contexts (4000 resamples).

| M | runs | HL-R median y [95% CI] | geomean [CI] | contexts <1 | HL-A median (24 ctx) | simple gate median (same 24 ctx, separate tune/eval reps) | proven y_LB median |
|---|---|---|---|---|---|---|---|
| 128 | 252 | 2.46 [2.03, 2.75] | 2.62 [2.29, 3.06] | 1% | 5.16 | 2.32 [2.13, 2.61] | 0.57 |
| 512 | 252 | 2.13 [1.83, 2.44] | 2.19 [1.95, 2.47] | 5% | 4.25 | 1.95 [1.73, 2.10] | 0.40 |
| 1024 | 252 | 1.77 [1.60, 1.86] | 1.86 [1.68, 2.09] | 8% | 5.32 | 1.69 [1.54, 1.92] | 0.32 |
| 4096 | 168 | 1.31 [1.13, 1.52] | 1.33 [1.18, 1.49] | 33% | – | – | 0.13 |
| 16384 | 168 | **0.94 [0.78, 1.09]** | 0.91 [0.81, 1.04] | 54% | – | – | 0.06 |

* HL-R vs HL-A: recycling cuts the median cost ~2–3× at M ≤ 1024 (phase-2 paid draws are usually zero). The HL-A medians come from a 24-context subset, so this comparison is approximate.
* HL-R vs the simple gate on the same 24 contexts: geometric-mean ratio 1.03 [0.84, 1.30], 1.15 [0.98, 1.36], 1.18 [0.98, 1.48] at M=128/512/1024. **Not distinguishable.**
* At M ≤ 1024 **both still lose to the floor on real LM histograms** (≈1.7–2.5×), while the proven bound leaves 3–5× headroom below the floor.
* y falls monotonically with M. At M=16384 the median crosses 1 (0.94), but the CI includes 1.

**α=2.75, held-out (24 contexts, c=4, rm=3).** HL-R median y = 7.5 / 9.6 / 8.7 at M = 128 / 512 / 1024, against a proven bound of 0.90. HL-R is ~10× off what is possible here. The cost is the head bucket's k=2 phase-1 factory; I did not fix this.

### E.4 Status: proven vs measured vs open
* **Proven:**
  * Lemma W, and the y_LB tables computed from it (on p̂).
  * HL-R exactness.
  * At α=2.75 on N1/N2, y ≥ 0.77 for every context: no exact joint method can buy more than 1.3×.
* **Measured:**
  * HL-R and simple-gate costs above.
  * HL-R ≈ simple gate at α=1.75.
  * Crossing below the floor only around M ≈ 10^4 (not significant at 16384).
* **Open:**
  * A practical gate within a constant of y_LB on LM tails at M ≤ 1024. Lemma T (log-free phase II) is still unproved.
  * Whether the true p (with its unseen mass of ~0.13) moves y_LB up or down.
  * Overlap with Dots' "persistent categorical hash fusion" (`T/ORAL_CRITICAL_ZIPF_SHARED.md`), which also uses real marks inside bins. I have not compared HL-R against their fused implementation.

## F. Joint LB as backbone: gaps on α∈{1.25,1.5}, heavy-tail correction, access model, unseen mass (added 19:05 EST)

Code/data under `phase/B/`: `simple_ev.py`→`sev.jsonl`, `runc2.py`→`r2.jsonl`/`r2b.jsonl`, `r_rep_lo.jsonl`, `an_lo.py`→`an_lo.json`/`an_lo_table.txt`, `lbtail.py`→`lbtail.json`, `ext_ev.py`→`ext.jsonl`, `sev175.jsonl`, `r175.jsonl`; simulator `phase/bin/jsim3` (= jsim2 + per-rep LB(Y) and min output count).

### F.0 Correction first: costs are heavy-tailed; earlier few-rep / per-run-median y understate E[cost]
* Lemma W makes this unavoidable: an output of a label with mass p costs ≥ (⌈α⌉−α)/p in conditional expectation. On p̂ the N1 singletons (p=1/n) dominate.
* lambada-04954 (N2), α=1.25, M=8, simple gate: 40,000-rep mean y=1.16±0.02, median 0.117, p99 21. Four 32-rep means: 0.27, 2.14, 1.05, 3.16. E[LB]=0.91: no Lemma-W violation. The earlier "0.14 < y_LB" came from 32 reps.
* Algorithm-independent check (`lbtail.json`, 16 report contexts). E[LB]/median[LB]:
  * α=1.25: 4.7 (M=8), ≈1 (M≥32).
  * α=1.5: 10.2 (8), 3.6 (32), 2.3 (128), ≈1 (1024).
  * α=1.75: 3.1 (128), 2.3 (1024), 0.99 (4096), 1.00 (16384).
  * The share of E[LB] coming from reps that output an N1 singleton is 44–98%.
* α=1.75, M=1024, HL-R with 30 reps on 6 contexts: mean y = 1.61–3.49 against per-run median 1.20–1.96 (mean/median 1.3–2.0).
* **So the E.3 HL-R table (per-run medians, 2–3 runs per context) understates E[cost]/floor at M≤1024 by an estimated 1.3–2×.** At M=16384 the E/median ratio is ≈1, so that row is less affected.
* The simple-gate 32-rep α=1.75 means were close to the 400-rep means (4 contexts, M=1024: 1.60/2.00/1.45/1.14 vs 1.68/2.25/1.40/1.19).
* From here on, all costs are means over many fresh reps:
  * simple gate: 3000/1500/600/200/120 reps at M=8/32/128/512/1024;
  * HL-R: 4 runs plus 40 (M≤128) or 6 (M≥512) extra reps.

### F.1 Per-context ratios, 24 report contexts (12 N1 + 12 N2), α∈{1.25,1.5}
Setup:
* Tuning and reporting are separate.
  * Simple gate: (L,Bm) picked on 12 tuning reps per context (`simple_ho2`), evaluated on fresh seeds (`eval2` tag).
  * HL-R: config picked on 8 disjoint N1 tuning contexts: α=1.25 → c=1, rm=3; α=1.5 → c=2, rm=3.
* Columns:
  * LB = E[LB(Y)]/floor_sup, the proven bound.
  * gap = ΣT/ΣLB(Y) on the simple gate's own reps.
  * HLR ratio = E[LB]·ΣT_H/ΣLB(Y_H), a ratio estimator.
* Median over contexts, with 95% two-level bootstrap CI (contexts, then reps).
* "s<1" = fraction of contexts where the simple gate beats the floor.

| α | M | ctx | LB | simple | HL-R raw mean | HL-R ratio | gap simple/LB | s<1 |
|---|---|---|---|---|---|---|---|---|
| 1.25 | 8 | 24 | 0.843 [0.755,0.868] | 1.085 [1.008,1.151] | 3.598 [2.968,4.037] | 3.351 [2.675,4.506] | 1.336 [1.301,1.376] | 0.25 |
| 1.25 | 32 | 24 | 0.567 [0.450,0.645] | 0.787 [0.664,0.878] | 2.337 [1.952,2.704] | 2.135 [1.796,2.634] | 1.430 [1.361,1.516] | 0.83 |
| 1.25 | 128 | 24 | 0.254 [0.146,0.319] | 0.483 [0.346,0.549] | 1.346 [0.967,1.504] | 1.339 [0.981,1.537] | 1.894 [1.751,2.398] | 1.00 |
| 1.25 | 512 | 24 | 0.068 [0.037,0.092] | 0.220 [0.150,0.275] | 0.584 [0.410,0.752] | 0.581 [0.398,0.748] | 3.277 [3.061,4.019] | 1.00 |
| 1.25 | 1024 | 24 | 0.034 [0.018,0.045] | 0.145 [0.091,0.171] | 0.384 [0.270,0.501] | 0.380 [0.271,0.490] | 4.271 [3.667,4.948] | 1.00 |
| 1.5 | 8 | 24 | 0.888 [0.832,0.926] | 1.599 [1.515,1.716] | 3.924 [2.507,4.535] | 3.915 [2.908,6.525] | 1.795 [1.723,1.921] | 0.00 |
| 1.5 | 32 | 24 | 0.741 [0.683,0.797] | 1.319 [1.230,1.495] | 2.778 [2.295,3.300] | 3.332 [2.484,4.523] | 1.842 [1.732,1.935] | 0.08 |
| 1.5 | 128 | 24 | 0.537 [0.437,0.606] | 1.017 [0.886,1.232] | 2.208 [1.866,2.493] | 2.024 [1.796,2.575] | 2.044 [1.921,2.197] | 0.50 |
| 1.5 | 512 | 24 | 0.286 [0.175,0.391] | 0.599 [0.481,0.848] | 1.341 [1.051,1.607] | 1.305 [1.062,1.886] | 2.343 [2.043,2.874] | 0.83 |
| 1.5 | 1024 | 24 | 0.174 [0.091,0.279] | 0.463 [0.331,0.569] | 0.965 [0.771,1.234] | 1.034 [0.787,1.373] | 2.792 [2.253,3.537] | 0.92 |

Reading:
* **Proven headroom (LB):**
  * α=1.25: 0.84 / 0.57 / 0.26 / 0.068 / 0.034 at M = 8 / 32 / 128 / 512 / 1024.
  * α=1.5: 0.89 / 0.74 / 0.54 / 0.29 / 0.17.
* **Simple gate:**
  * α=1.25: beats the floor from M=32 (83% of contexts) and in 100% of contexts from M=128. Median y 0.50 / 0.22 / 0.145 at M=128/512/1024 (6.9× below the floor at M=1024).
  * α=1.5: needs M≥512 (0.60, 83% of contexts) or M=1024 (0.46, 92%).
  * At M=8 it loses at both α (1.09, 1.60).
* **HL-R** (final, all 240 supplementary cells done 19:22 EST) is 2–3× worse than the simple gate at every cell here, while staying exact. It beats the floor only at α=1.25, M≥512.
* **Gap simple/LB:** ≈1.3–1.8 at M=8, growing to 4.3 (α=1.25) and 2.8 (α=1.5) at M=1024.

### F.2 Where the gap is, and why I did not close it (item 2)
Decomposition (jsim3, 9 cells, `n` = histogram size ≈ 10^6):
* At α=1.25, M=1024:
  * Candidate draws are 0.1–0.3% of floor.
  * The shared stream is 2.4–5.2·n draws, while LB = 0.75·n exactly. This is d·n: the rarest output is an N1 singleton, at p̂ = 1/n.
  * One packet always suffices.
* At α=1.5, M=1024: candidates are 3–17% of floor, and stream ≈ 2–4× LB.
* Mechanism, partly proven:
  * For a type-II ticket of mass p that succeeds, the conditional mark time → Gamma(1−b, p) with mean d/p as pL→0. **Proven** (density ∝ e^{−pt}·P(H>t), P(H>t)=(L/t)^b for t≥L, so the error is O(pL)). So the per-success witness cost matches Lemma W's d/p.
  * The excess comes from the FIFO prefix, which contains hundreds of singleton-class tickets.
    * Those with Pareto H ≳ n each hold the stream for ~Exp(mean n).
    * The stream time is a max over them, ≈ n·ln k. **Measured**, consistent with 2.4–5.2.
  * Lemma W (score identity, one label at a time) cannot see this max; summing the identities over a set S gives only the average again.
* Witness-driven / ticket-reuse ideas tried on paper:
  * **Reuse of stream draws as candidates**: I believe it can be made exact (only draws whose use is fixed before they are seen), but I have **not proven or tested it**. It saves at most the candidate term: ≤0.3% at α=1.25 and ≤17% at α=1.5. That is not worth a new χ² campaign.
  * **Resolving tickets in completion order** or putting rare labels last breaks exactness (outputs correlated with label rarity). The repo's COMPLETION_ORDER variant exists for this reason.
  * **Truncating H** is impossible: an exact c·p^b factory needs unbounded waits (§A.3).
* **Conclusion:** I have no exact gate that closes the 3–4× large-M gap, and no proof that it is closable. **Open problem (conjecture):** the true optimum on p̂ at large M is ≈ d·n·ln(k_eff), i.e. Lemma W is loose by a log factor. Neither half is proven.

### F.3 Access model of Lemma W vs Dots' public-pairing model (item 3)
Lemma W assumes:
* (i) an iid label oracle; the algorithm sees only labels and equality (no probabilities);
* (ii) cost = number of oracle draws, with E[T]<∞;
* (iii) exactness for every p in a family closed under one-coordinate tilts, including p_i→0. The witness step N_i ≥ ⌈αm_i⌉ uses the polynomial-in-p_i argument down to 0.

"Exact for all p" (universal) implies (iii).

Dots' public balanced-pair model:
* masses in [2/(3N), 4/(3N)] with known pair totals;
* this is a promise class bounded away from 0, so step 2 fails;
* integer-α batching gains Θ(d^{1−1/k} M^{1/k}) there.

The two results do not conflict. They are different access models.

CALM:
* Word probabilities are intractable, and the sampler is a black-box label oracle.
* All deployed arms (Simple, Weighted, Mendo) are universally exact, so Lemma W binds them.
* An algorithm that uses logits, latent densities, or a promised mass floor is outside the lemma.
* Lemma W bounds the mean only. The capped-delivery analogue is Dots' deadline lemma.

### F.4 Unseen mass (item 4)
Good–Turing (N1 median): U = n1/n ≈ 0.144, with a McAllester–Ortiz-type upper bound ≈ 0.157.
* **LB side** (`unseen.json`, all N1, sum-form floor without the max term):
  * α=1.25, M=1024: y_LB = 0.017 (p̂) → 0.011 / 0.032 / 0.068 for s = 1 / 0.1 / 0.01. Here the unseen U is spread on labels of mass s/n.
  * α=1.5, M=1024: 0.093 → 0.061 / 0.26 / 0.61.
  * α=2.75: unchanged at ≈0.96.
* **Gate side** (measured, `ext.jsonl`): simple gate on p̂ plus U spread at s/n, 3 N1 contexts, 20 reps. At M=1024:
  * α=1.25: y = 0.10–0.13 (p̂) → 0.065–0.092 (s=1) → 0.16–0.22 (s=0.1).
  * α=1.5: 0.29–0.46 → 0.25–0.31 → 0.67–0.75.

  At M=128 it is noisy (20 reps; heavy tail).
* Conclusions:
  * **The large-M win of the simple gate survives a GT-sized unseen tail at s ≥ 0.1, but shrinks by ≈1.5–2.3×.**
  * At s=0.01 it is not measured (cost ∝ n/s). It is conjectured to shrink further, since y_LB at α=1.5 already rises to 0.61.
  * The sign depends on how fine the unseen tail is. p̂ alone cannot settle that: it needs a deeper histogram (≥2^24 draws) of a few contexts on the GPU.

### F.5 Status
* **Proven:**
  * Lemma W under the access model of F.3.
  * Type-II success time → Gamma(1−b, p) as pL→0, so the per-success witness cost is asymptotically tight.
  * Dots' integer gain lives in a different, promise-class model.
* **Measured (p̂, means over many fresh reps):**
  * F.1 table.
  * Heavy-tail bias of earlier tables (F.0).
  * Gap located in the shared stream, ≈ n·ln k.
  * Unseen-mass sensitivity at s ∈ {1, 0.1}.
* **Corrected:** E.3's HL-R α=1.75 per-run medians understate the mean by ≈1.3–2× at M≤1024. "HL-R ≈ simple gate" does not hold in means: on 2 shared contexts at M=1024 it is 2.57 vs 1.68 and 2.95 vs 2.25.
* **Open / conjecture:**
  * An exact gate within O(1) of Lemma W at large M.
  * A log-factor strengthening of Lemma W.
  * The s=0.01 regime of the true tail.

## G. Strengthened (ln k) lower bound, parallel factories, final F.1 (added 19:25 EST)
Files: `phase/LB/lp_k.py`, `lp_relax.py` (+ `lp_results.jsonl`, `lp_relax.jsonl`), `phase/T/lb2.py` → `lb2.json`, `lb2_table.txt`, `phase/G/completion_order_chi2.json`, `phase/G/simple_571_*.json`. F.1 table above is now final (all 240 HL-R supplementary cells).

### G.1 Setting (rare-label limit)
* Condition on an output Y containing k distinct rare labels j (m_j=1, Mq_j→0).
* Poissonise the oracle. Write x_j = p_j·T and n_j = number of label-j draws.
* Exactness under independent tilts p_j→u_j p_j gives, for all u∈(0,∞)^k:

  (★) E[ Π_j u_j^{n_j} e^{−p_j T (u_j−1)} | Y ] = Π_j u_j^{α}.

  This is the likelihood-ratio form of Lemma W, with all tilt orders and directions kept. It is exact in the p→0, Mq→0 limit.

### G.2 Proven consequences of (★)
1. **Pathwise:** T ≥ max_j τ_j, with τ_j the ⌈α⌉-th (=2nd) draw time of label j. This holds for every algorithm, because all labels share one clock. "Independent per-label streams" are thinnings of the same stream, so no design avoids a max.
2. **Moment identities (first and second order of (★)):**
   * E[n_j − x_j] = α (Lemma W).
   * Var(n_j − x_j) = E[x_j].
   * For i≠j with p_i=p_j: Cov(n_i − x, n_j − x) = 0.
3. **k=1:** the minimum E[x] = d is attained only by n=2 a.s. and x ~ Gamma(d,1). This follows from uniqueness of the Laplace transform, (1+s)^{−d}. The simple gate's type-II tickets realise exactly this law as pL→0 (§F.2).
4. **k≥2 with equal p:** d is not attained.
   * If n_j=2 for all j, then the left side of (★) depends on u only through Σu_j, but the right side does not.
   * Any scheme that accepts on the counts at a common label-independent horizon is therefore inexact. This includes a shared heavy-tailed horizon, for which P_u(A) ∝ Πu_j²·(Σu_j)^{β−2k}.
5. **Class theorem (proof sketch; needs a careful write-up).** Call an algorithm *passive* if:
   * each output label j has a decision stopping time σ_j;
   * label-j draws after σ_j influence neither T nor the output.

   Then, given (T, σ, Y), the extra counts R_j are independent Poisson(p_j(T−σ_j)), so (★) becomes E[Π e^{−s_j p_j σ_j}] = Π(1+s_j)^{−d_j}. Hence the p_j σ_j are independent Gamma(d_j), with d_j = ⌈αm_j⌉−αm_j, and

   **E[T | Y] ≥ E[ max_j G_j / p_j ],  G_j independent ~ Gamma(d_j).**

   * For k equal-mass rare outputs this is E[max of k Gamma(d)]/p: ≈ ln k + (d−1) ln ln k + O(1). Numerically, for d=0.75: 0.75, 1.16, 1.46, 1.68, 2.26, 3.50, 4.78, 6.80 at k = 1, 2, 3, 4, 8, 32, 128, 1024.
   * The bound is attained by the product construction (independent per-label Gamma(d) factories, then wait for the max), which is exact. So it is tight within the class.
   * The FIFO simple gate and per-label parallel factories are (approximately) passive.
6. **Not proven:** the ln k bound for non-passive algorithms, i.e. ones whose later draws of an already-decided label feed back. Two LP relaxations of (★) were inconclusive:
   * Stopping-rule LP (`lp_k.py`): k=1 gives 0.862 → 0.799 as the step shrinks 0.1 → 0.05 (→ d). k=2 gives 1.91 (c=1e-2) and 1.80 (c=1e-4); c=1e-6 is numerically unstable.
   * c→0 moment LP (`lp_relax.py`): gives 0.79–0.85 for k=2, but only by exploiting the finite u-grid (off-grid relative error 8.8%).

   Neither yields a certified bound or a counter-construction. **Open:** does some non-passive exact algorithm beat E[max G_j/p_j]?

### G.3 Measured: the class bound LB2 explains almost all of the gap
LB2(Y) = max(Lemma W(Y), E_G max_j G_j/p_j). Computed on the 24 report contexts with the same rep counts as `sev`. Medians:

| α | M | y_LW (Lemma W) | y_LB2 (class) | LB2/LW | simple/LB2 [95% CI] |
|---|---|---|---|---|---|
| 1.25 | 8 | 0.81 | 0.95 | 1.16 | 1.14 [1.13,1.17] |
| 1.25 | 32 | 0.57 | 0.73 | 1.28 | 1.07 [1.06,1.11] |
| 1.25 | 128 | 0.26 | 0.45 | 1.77 | 1.07 [1.06,1.09] |
| 1.25 | 512 | 0.068 | 0.21 | 3.14 | 1.05 [1.03,1.07] |
| 1.25 | 1024 | 0.034 | 0.139 | 4.05 | **1.04 [1.03,1.05]** |
| 1.5 | 8 | 0.87 | 1.01 | 1.16 | 1.58 [1.51,1.70] |
| 1.5 | 32 | 0.75 | 0.89 | 1.20 | 1.49 [1.37,1.62] |
| 1.5 | 128 | 0.51 | 0.66 | 1.31 | 1.52 [1.43,1.65] |
| 1.5 | 512 | 0.28 | 0.45 | 1.61 | 1.33 [1.26,1.38] |
| 1.5 | 1024 | 0.17 | 0.34 | 2.04 | 1.29 [1.21,1.33] |

* The 3–4× gap simple/LW at large M (F.1) is almost entirely the ln k term.
* At α=1.25 the simple gate is within 4–14% of the class bound.
* Individual contexts with simple/LB2 < 1 are noise. The worst one, N2 lambada-00571 at M=1024 (0.94 with 120 reps), was rerun with 500 reps: simple 0.301±0.007 vs LB2 0.295±0.002, ratio 1.02.

### G.4 Parallel factories merged by permutation (item 2)
* **A random permutation of a fixed set of exact outputs** preserves exactness, but it does not remove the wait. Waiting for the set means waiting for its max, and the scheme is passive, so G.2(5) applies.
* **Merging by completion order (the "don't wait for the max" version) is inexact.**
  * Proof idea: completion time correlates with p_i.
  * χ² test, jsim2 with COMPLETION_ORDER, M=2, 200k tuples each: rejected with p≈0 in 4/4 settings (χ² = 3052, 4810, 8088, 4218).
  * Rare labels are under-sampled, e.g. 0.0183 vs q=0.0325.
  * The FIFO control passes in 4/4 (p = 0.27, 0.075, 0.46, 0.66).
* **Conclusion:** within the passive class there is ≤4–14% left at α=1.25 and ≤1.3–1.6× at α=1.5. I did not build a new gate. Any real win must come from non-passive feedback, and I have no such design.

## H. Passive theorem write-up, α=1.5 gap diagnosis, non-passive note (added 19:58 EST)
**Rigorous write-up:** `PASSIVE_THEOREM.md` (box; copied next to this file).
* Proved:
  * exact Poisson embedding;
  * stopping-time change of measure;
  * masking lemma;
  * residual-integrated identity;
  * witness at the decision time;
  * **Theorem 7**, a non-asymptotic joint Chernoff bound with no error term, valid for every passive algorithm. With σ=τ it covers every exact algorithm.
  * **Theorem 8**, the exact Laplace transform under witness-minimality, with explicit factor H(s).
  * **Cor. 8a**, the ln k mean bound in the rare-label limit (Fatou).
* Gaps:
  * G1 (main): the mean-of-max bound without witness-minimality.
  * G2: an explicit-error version of Cor. 8a.

### H.1 Where the simple gate loses vs LB2 (`phase/H/decomp.py`, jsim4, 24 contexts, medians)
| α | M | total/LB2 | (cand+checks)/LB2 | last output success / LB2 | (stream end − last success)/LB2 | prefix tickets |
|---|---|---|---|---|---|---|
| 1.25 | 8 | 1.14 | 0.00 | 0.95 | 0.19 | 36 |
| 1.25 | 1024 | 1.03 | 0.01 | 1.01 | 0.01 | 4383 |
| 1.5 | 8 | 1.50 | 0.05 | 0.91 | 0.53 | 78 |
| 1.5 | 32 | 1.45 | 0.07 | 0.95 | 0.42 | 281 |
| 1.5 | 128 | 1.42 | 0.09 | 0.96 | 0.32 | 1298 |
| 1.5 | 512 | 1.33 | 0.10 | 0.99 | 0.20 | 5181 |
| 1.5 | 1024 | 1.27 | 0.13 | 0.99 | 0.13 | 9919 |

* **The success part is already at LB2.** The last output success resolves at 0.91–0.99 × LB2. This is consistent with the type-II success time being exactly Gamma(d)/p: the per-ticket shape is already the LB2-optimal one, so a "Gamma(d)-shaped witness factory" is what the gate already is.
* **The whole α=1.5 excess has two sources:**
  * failing prefix tickets that keep the stream open after the last success: 0.13–0.53 × LB2;
  * candidate + check draws: 0.05–0.13.
* LB2 charges neither, because it bounds only the output labels' decision times.

### H.2 Attempts to close it (exact, passive)
* **The only free knob of the exact family is (L, Bm).** L sets the type-I/II split L·b/d and the Pareto scale.
  * I ran an extended grid, L ∈ {0.25,…,32} × Bm ∈ {4,8,32}. Selection used separate `tuneX` seeds; evaluation used fresh `evalX` seeds on the 24 contexts (`phase/H/tuneL.json`).
  * Geometric-mean ratio new/old: 1.007 [0.95,1.07] (M=32), 0.956 [0.91,1.01] (M=128), 1.025 [0.95,1.10] (M=1024).
  * **No gain.** The cost landscape in L is flat to within the noise.
* **Exactness at extreme L.**
  * FIFO: passes at L=0.25/8/32 × Bm=4/32 with 150k tuples each.
  * One cell (L=8, Bm=32) gave p=0.003, then 0.55, 0.015, 0.029 on 600k reruns. A 1.5M rerun gave p=0.95; L=4/16/1 at 1.5M gave 0.995, 0.26, 0.86. **No detectable bias.** I report the low-p sequence rather than hide it.
  * Negative control (completion order): rejected 6/6 with χ² ≥ 1834.
* **Why I did not build a new gate.** Removing the failure hold needs one of two things:
  * deciding failures before their Pareto deadline, which changes the success probability in a p-dependent way;
  * not waiting for failures, i.e. emitting outputs in completion order. That is inexact (χ² above). The intrinsic reason is that under exactness the decision times are Gamma(d)/p_j, which depend on the label.

  I have no exact passive design that avoids both. **Open:** is the failure hold itself forced? There is no lower bound that charges failing tickets.

### H.3 Non-passive feedback (item 3) — reduction only
* **Proved (same computation as Thm 8).** Suppose that, for some latent decision variables V_j ≤ τ, the label-j draws in (V_j, τ] are conditionally independent Poisson(p_j(τ−V_j)) given (τ, V, Y). Then the p_jV_j are (asymptotically) independent Gamma(d_j), and τ ≥ max V_j. So the ln k bound holds.
* **Consequence:** an algorithm can break ln k only if its stopping/output depends on label-j draws after its witness completes in a non-Poisson way. That is, it must select on post-witness counts.
* I did not find or test such a scheme. The LP relaxations (§G.2(6)) remain inconclusive.

## I. G1 (extra witnesses) and failed-ticket drag — round of 2026-12-04 evening

### I.1 G1: "extra same-label witnesses only delay σ_j" is FALSE in the relaxed model (proven construction, numerically verified)
Setting: the single-label relaxed identity without (Wm), rare-label/H≡1 limit:
Σ_m u^m L[ν_m](u) = u^{-d}, per-label decision-time law density e^{-x} Σ_m ν_m(x), ν_m ≥ 0
(ν_m = mass of deciding with m witnesses). (Wm) means ν_0 = g := x^{d-1}/Γ(d), which yields G ~ Gamma(d).
Construction (e=2): ν_2 = h, ν_0 = g − h'', with h = ε sin²(π(x−a)/w) on [a,a+w] (h, h' vanish at ends).
 - Identity: L[h''] = u² L[h] (integration by parts) ⇒ L[ν_0] + u² L[ν_2] = u^{-d}. EXACT (proven).
 - ν_0 ≥ 0: ε chosen so max|h''| = 2π²ε/w² ≤ 0.999·min_{[a,a+w]} g. ν_2 = h ≥ 0. EXACT.
 - CDF: F = F_G − e^{-t}(h + h'); monotonicity checked on a 6e5-point grid (cdf_ok=True).
 - h-part Laplace residual by quadrature: ≤ 2.3e-16.
 - A product of k such per-label laws satisfies the joint (product) identity.
Result (phase/I/cex2.json; ratio = E[max of k iid] / E[max of k iid Gamma(d)]):
 | d | k=8 | k=32 | k=1024 |
 | 0.5 | 0.9893 | 0.9772 | 0.9809 |
 | 0.75 | 0.9856 | 0.9754 | 0.9837 |
 (earlier coarse cex.py: d=.5: 0.9932/0.9849/0.9903/0.9938 for k=8/32/128/1024; d=.75,k=2: 0.99993)
Conclusion: in the relaxed model, Cor 8a's E[max G_j/p_j] is NOT a valid bound without (Wm); the found deficit is
≤ 2.5% (only a one-parameter bump family was searched — the true infimum is UNKNOWN, could be larger).
Still valid without (Wm): Theorem 7 (Chernoff, all passive algorithms), the per-label mean bound E[pσ] ≥ d, Lemma W.
NOT verified: that this relaxed law is realisable by an exact passive factory over all p (requires the u-identity for every p,
i.e. a non-scale-free deadline mixture; signed compensation δν_0 needs smoothing). Status: plausible, open.
[CORRECTED in §J.1: the parenthetical below is wrong — Theorem 7 gives no ln k, only ≤ max d_j/p_j]
Consequence for the paper: the ln k theorem must be stated for the (Wm) class (or "up to a constant factor" via Theorem 7, which gives
E[max] ≥ c·ln k / p with explicit c from the Chernoff tail; the exact constant 1 of Gamma-max is not claimed without (Wm)).

### I.2 Failed-ticket drag: per-ticket identities (proven)
Ticket factory for a label of mass p, run in Poisson time; σ = decision stopping time (E σ < ∞), N = # label marks by σ,
success S with P_p(S) = s(p) required for all p ∈ (0,p_max]. Change of measure at a stopping time gives
E_p[u^{N} e^{-(u-1)pσ}; S] = s(up), same with F and 1−s(up). Differentiate at u=1 (dominated convergence, E σ<∞):
  E[N − pσ; S] = p s'(p) = −E[N − pσ; F].
With s = c p^b: p E[σ;F] = E[N;F] + b c p^b ≥ b c p^b, p E[σ;S] = E[N;S] − b c p^b ≥ (1−b) c p^b = d c p^b (N≥1 on S).
So expected time spent on tickets that eventually FAIL ≥ (b/d) × the minimal expected time on successful ones:
b/d = 1/3 at α=1.25, = 1 at α=1.5 — consistent with the measured drag (H decomposition: drag 0.13–0.53 LB2 at α=1.5,
much smaller at α=1.25). Equality iff failures see no marks (type-II tickets).
MC check (phase/I/drag_id.json, type-II ticket, 4e6 draws): b=.25,p=.01: E[N−pσ;S]=0.0934, −E[..;F]=0.0935, p s'=0.0936;
b=.5,p=.1: 0.1834/0.1837/0.1835. Identity confirmed.
Further proven facts:
 (a) σ ≥ min(H, E_1) for every ticket, where E_1 = first mark time, H = the rule's mark-free deadline (law independent of p);
     every success needs a mark before H, so 1 − E[e^{-pH}] ≥ s(p) = c p^b.
 (b) Mark-free-only failures are impossible for an exact factory over all p: they would force E[e^{-pH}] = 1 − c p^b on (0,p_max],
     hence (analyticity) for all p>0, which becomes negative for large p. So check draws / mark-seeing failures are necessary
     (this is exactly why the simple gate has type-I tickets).
 (c) Within FIFO gates with iid tickets the stream end ≥ max over prefix tickets of σ, and failed prefix tickets contribute
     via (a) a heavy-tailed min(H,E_1) term; the order selection is biased (P(label|S,H=h) ∝ p(1−e^{-ph})).
OPEN: a rigorous E[stream end] ≥ E[last success] + Δ with explicit Δ>0 for ALL exact joint gates; the identities control
expectations of individual failed tickets, not the max over a random prefix, and non-FIFO gates could cancel failed tickets early
(cancelling is itself a decision with N marks, so it is covered by the identity — but whether that removes the drag from the max is unproven).

### I.3 Corrected LB on the 24 contexts
Not computed: neither (1) nor (2) yields a rigorous strengthening. (1) WEAKENS Cor 8a outside (Wm). The correct statement:
LB2 (Lemma W ∨ E max G_j/p_j) is a valid bound for the (Wm) passive class; for general passive algorithms only
Lemma W ∨ Chernoff-tail bound (Theorem 7) is valid. The (2) identity adds Σ over failed tickets in expected total work, not in the max,
so it gives no rigorous per-context improvement of the stream-end bound.

## J. Mean bounds from Theorem 7, Theorem 7′, the proof-technique barrier, LB3 (added 2026-12-04 ~20:45 EST)
Files: phase/J/thm7mean*.py → thm7mean_ctx_merged.json, thm7mean_table.txt; ineq_cex2.py → ineq_cex2.json.

### J.1 Theorem 7 cannot give ln k (proved)
**Prop J1.** For every A and every passive structure, the Cor-7a bound satisfies
  ∫_0^∞ (1 − min(1, Π_j φ_{d_j}(p_j t))) dt ≤ max_{j∈J} d_j/p_j ≤ LemmaW(Y).
*Proof.* φ_d(x)=1 for x ≥ d, so the integrand vanishes for t ≥ max_j d_j/p_j and is ≤ 1 before. Lemma W's i-th term is
(d_i + αMq_i)/p_i ≥ d_i/p_i. ∎
Hence LB3 := max(LemmaW, Cor7a) ≡ LemmaW, pathwise in Y. Equal masses: E[p·max σ] ≥ I(d,k) := ∫_0^d (1−φ_d(x)^k)dx, so
the best explicit constant is c(d,k) = I(d,k)/ln k ≤ d/ln k → 0. It is NOT a c·ln k bound.
| d | k=8 | 32 | 128 | 1024 | (Wm reference E max Gamma(d) at k=1024) |
| 0.25 | I=0.101 (c=.048) | 0.159 (.046) | 0.200 (.041) | 0.231 (.033) | 4.92 |
| 0.5 | 0.263 (.126) | 0.363 (.105) | 0.427 (.088) | 0.473 (.068) | 5.98 |
| 0.75 | 0.444 (.213) | 0.578 (.167) | 0.659 (.136) | 0.717 (.103) | 6.80 |
Barrier: the deterministic vector x_j ≡ d_j satisfies the conclusion of Theorem 7 and every u≥1 Laplace inequality
E e^{−Σ s_j x_j} ≤ Π(1+s_j)^{−d_j} (since e^{−s} ≤ (1+s)^{−1}); its max is max_j d_j. So nothing derived from those exceeds Prop J1.
Numerical check on the 24 contexts (100 Y-draws per cell, J = all output labels with d_j>0): Cor7a(Y) ≤ LemmaW(Y) in 100% of
24,000 draws; max ratio 0.863; median Cor7a/LemmaW 0.18–0.71 (thm7mean_table.txt).
**Correction of §I.1 last paragraph:** "up to a constant factor via Theorem 7" was WRONG. Theorem 7 gives no ln k at all.

### J.2 Theorem 7′ (upper-tail exponential moments; all passive algorithms) [proved]
For v ∈ [0,1)^J: E_1[exp(Σ_j v_j p_j σ_j) | A] ≥ Π_j (1−v_j)^{−d_j} · (Z/Z(1−v))^M ≥ Π_j (1−v_j)^{−d_j}.
*Proof.* Prop 5 with B=Ω and u_j = 1−v_j ∈ (0,1] (Lemma 2 needs P_λ(τ<∞)=1: (E)). Lemma 6 gives N_j(σ_j) ≥ c_j, so
u^{N} ≤ u^{c} and the left side is ≤ Π u_j^{c_j} E_1[e^{Σ v_j x_j}; A]. Lemma 3 gives P_λ(A) = P_1(A)Π u^{αm}(Z/Z(u))^M and
Z(u) ≤ Z for u ≤ 1. Divide. ∎ (Valid without (Wm); with σ=τ valid for every exact algorithm.)

### J.3 Barrier: Theorems 7 + 7′ together still give no mean bound beyond max d_j/p_j [proved]
**Prop J2.** For δ ∈ (0,1), D ≥ d + √(4.4 d/δ) + log2(2/δ), let x_j be i.i.d. ρ_δ = (1−δ)·point mass at d + δ·Gamma(D,1).
Then (i) P(x_j ≤ t_j ∀j) ≤ Π φ_d(t_j); (ii) E e^{−Σ s_j x_j} ≤ Π(1+s_j)^{−d}; (iii) E e^{Σ v_j x_j} ≥ Π(1−v_j)^{−d};
(iv) E x_j ≥ d; but E[max_{j≤k} x_j] ≤ d + kδD → d as δ → 0 (kδD = O(k√δ)).
*Proof.* Product law, so check one coordinate.
(i) t<d: δ P(Gamma(D) ≤ t) ≤ δ φ_D(t), and φ_D(t)/φ_d(t) = (et)^{D−d} d^d/D^D ≤ e^{D−d}(d/D)^D ≤ 1 (ln x ≤ x−1).
(ii) With A=(1+s)^{−d} ≥ B=e^{−sd}, C=(1+s)^{−D}: A − (1−δ)B − δC ≥ 0.
(iii) Write w = 1−v, ε = v. Need (1−δ)e^{dε} + δw^{−D} ≥ w^{−d}, i.e. δ[w^{−D} − e^{dε}] ≥ w^{−d} − e^{dε}.
For ε ≤ 1/2: right side ≤ e^{dε}(e^{f}−1) with f = −d ln(1−ε) − dε ≤ dε², so ≤ e^{3d/4}dε² ≤ 2.2 dε²; left ≥ δ(e^{Dε} − e^{dε}) ≥ δ(D−d)²ε²/2 ≥ 2.2dε² by the choice of D.
For ε > 1/2: δw^{−D} ≥ δ2^{D−d} w^{−d} ≥ 2w^{−d}, and the claim follows. (iv) mean = (1−δ)d + δD. Max: E max ≤ d + Σ_j E[x_j; tail]. ∎
Numerics (ineq_cex2.json, smallest feasible D on fine grids): d=0.5, δ=1e-8, D=4026: E max_k = 0.5003 / 0.5013 / 0.541 at
k=8/32/1024, versus E max Gamma(0.5) = 1.73 / 2.85 / 5.98.
Meaning: ρ_δ is NOT shown to come from an exact algorithm (it ignores the exact equality with the e_j weights).
It shows a proof-technique barrier: any ln k bound without (Wm) must use the exact identity
E[Π u_j^{e_j} e^{−Σ(u_j−1)x_j} | A] = Π u_j^{−d_j}(Z/Z(u))^M (e_j = N_j(σ_j) − c_j) beyond its inequality consequences.

### J.4 LB3 and simple/LB3 on the 24 contexts
Since LB3 ≡ LemmaW pathwise (J.1), simple/LB3 = the F.1 "gap simple/LB" column (same reps, two-level bootstrap 95% CI):
| α | M=8 | 32 | 128 | 512 | 1024 |
| 1.25 | 1.336 [1.301,1.376] | 1.430 [1.361,1.516] | 1.894 [1.751,2.398] | 3.277 [3.061,4.019] | 4.271 [3.667,4.948] |
| 1.5 | 1.795 [1.723,1.921] | 1.842 [1.732,1.935] | 2.044 [1.921,2.197] | 2.343 [2.043,2.874] | 2.792 [2.253,3.537] |
LB2 (G.3) is valid only under (Wm), and only asymptotically (G2); it is not a finite-instance theorem for real gates.

## K. Depth fragility explained: power-law tails with θ > α−1 (added 2026-12-04 ~21:05 EST; full text phase/K/DEPTH_THEORY.md)
* Floor per sample ∝ n^{θ−b} on the n-draw p̂ when θ > b = α−1 (full); CALM-L N6 contexts have θ ≈ 0.72–0.86 (measured), so both α=1.25 and α=1.5 are in this regime.
* At fixed M, as n → ∞: Lemma W/floor → 1 (draft) — no exact joint algorithm keeps a floor beat; simple/floor → 1/d (draft), Mendo/floor → 1/d (full).
* The beat at depth n requires M ≳ M*(n) ≍ n^{α−θ} (heuristic, validated on Zipf). On the true (untruncated) law both costs are infinite (full).
* Synthetic laws calibrated only on K(2^20), K(2^23) reproduce N6 2^24 (0.195 vs 0.198; 0.722 vs 0.730). Pre-registered N7 predictions:
  phase/K/PRED_N7_v1_20261204_203443.md, PRED_N7_v2_20261204_205537.md (+ v3 for 2^26 when the 2^26 synthetic runs finish).
# 第 L 节：不可能性、Dots 审计、有上限近似范式（2026-12-04 晚，EST）

## L1 定理（已证明；不是新结果）
见 IMPOSSIBILITY.md。精确、只采样、类对单坐标倾斜封闭 ⇒ E τ_M ≥ Σ_j q_j(d+αq_j)/p_j ≥ d·Z_{α−1}/Z_α，对任意 M 成立（只用第一个输出）。用 Fatou 证明，不需要假设 E τ<∞。Z_{α−1}=∞ 时期望为 ∞，但 τ 仍可能 a.s. 有限。秩尾 θ ≥ α−1 ⇔ Z_{α−1}=∞，这只可能在 1<α<1+θ<2 时发生；α>2 时永不发生。
**优先权**：Dots THEORY.md（12-03）、COUNTABLE_FIXED_SPECTRUM_THROUGHPUT.md（12-04 11:36）、ORAL_RESEARCH_SPINE.md:165 已有同一结论。

## L1-finite（证明 + 实测）
- 有限 V 时成本有限，独立最优 Θ(Z_b/Z_α)。截断 Zipf 下 ≍ V^{1−b/θ}。
- Qwen（V=151,936）：深尾 θ≈0.34（softmax 截断）。α=1.5 的 floor 有限且收敛（每输出 floor_simple 81.7，Mendo 168.7）。
- S11 不赢的诊断：α=1.5、M≤256 时 LW/F=0.68–0.87，有理论空间，是 simple 算法离下界 2.1–2.3×；α=1.25 时 LW/F≥0.93，几乎无空间。

## L2 审计（DOTS_AUDIT_L2.md）
- 真机 +17 pp（NATIVE_M32_HOLDOUT_DECISION:25 等）**不依赖 p̂**，是有上限交付率。
- 依赖 p̂ 的是 CPU replay 的绝对成本：SPINE:208 的 "Mendo ~132,677"、EXACT_UPGRADE:62 的 0.819。
- 没有找到 Dots 的 CALM floor-beat 声明；floor-beat 是我们 G4 线的。

## L3 有上限近似精确（预注册 PREREG_L3_20261204_212519.md，21:25 冻结，启动前）
- 定义：跑到总抽样 C 仍未交付就输出兜底 ⇒ 整组 TV ≤ P(T>C)=ε，成本 E min(T,C)。独立基线 = M 个 cftp-Mendo 共享总上限。
- PRIMARY（Qwen holdout ids[32:64]，α=1.5，M=256，ε=0.05）：G = 0.450 [0.443, 0.460] < 0.90 ⇒ **PASS**（按冻结判据）。
- 其他（描述性）：

| 格 | ε=0.1 | ε=0.05 | ε=0.01 | 斜率 J/I* |
|---|---|---|---|---|
| α=1.5, M=256 | 0.410 | 0.450 | 0.531 | 0.225 / 0.113 |
| α=1.5, M=128 | 0.565 | 0.594 | 0.661 | 0.181 / 0.113 |

*斜率 = d log cost / d log(1/ε)。
- **对抗检查**（adv_floor.py，事后、非预注册）：把独立基线换成一个假想采样器，它的尾形状和 Mendo 一样、均值等于 floor（κ=floor/Mendo≈0.48–0.50）。
  - M=256，ε=0.05：G* = 0.93 [0.91, 0.95]（floor_simple），0.905 [0.89, 0.92]（floor_sup）。
  - M=128：G* = 1.19–1.23（联合输）。
  - ε=0.01、M=256：G*≈1.07–1.10（输）。
  ⇒ PRIMARY PASS 的大部分来自 Mendo 本身比 floor 贵 2×。对一个"理想独立采样器"，联合在有上限范式里的优势只剩 ≤10%，而且只出现在 M=256、ε≥0.05。注意这个假想采样器不是下界：没有已知算法能达到它。
- 随 ε→0，G 单调上升，趋向不设上限时的比值（S11：0.71）。联合的成本随 1/ε 上涨得更快（斜率 0.18–0.23 vs 0.11），所以**联合优势随精度要求提高而缩小**（实测）。
- CALM 合成 p̂（2^24 深度，M=1024，R=1024）：部分结果见 capped_calm_anal.json。

### L3 补充（22:03 EST）
- Qwen α=1.25，M=256（32 个语境，R_J=2048，偏离已记录）：G = 0.631 / 0.712 [0.691, 0.733] / 0.836（ε=0.1 / 0.05 / 0.01）。对假想 floor 采样器：0.84 / 0.95 [0.92, 0.98] / 1.12。
- CALM 合成 p̂ 2^24，α=1.5，M=1024（8 个里完成 6 个；α=1.25 还在跑，进程在 box 后台，capped_calm.jsonl 会继续追加）：G = 0.413 / 0.431 [0.384, 0.498] / 0.446。对假想 floor 采样器：0.83 / 0.86 [0.77, 1.00] / 0.89 [0.79, 1.04]。
- **分辨率警告**：2^24 时 α=1.5 的 M·Q(1/n)≈0.24，也就是每组约 24% 概率含有一个 p̂ 未分辨的尾标签。这比 ε=0.05 大，所以 CALM p̂ 上 ε≤0.2 的有上限结果**不保证对真律稳健**。Qwen 是精确 logits，没有这个问题。
- 小结：对 Mendo，联合在所有格子里都赢 1.2–2.4 倍（PRIMARY PASS）。对理想化独立采样器只赢 0–17%，ε=0.01 时常常输。"联合在有上限范式里存活"只在常数层面成立，算不上 Oral 级别的现象。
