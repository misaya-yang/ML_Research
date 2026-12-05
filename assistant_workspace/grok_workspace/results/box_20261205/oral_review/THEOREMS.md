# Theorem inventory — exact batch power sampling (box, 2026-12-04 ~20:50 EST)
Status: **full** = complete proof written (file named); **draft** = argument written but a step is short/sketched or relies on an
external document not re-checked here; **heuristic** = supporting reasoning + numerics only; **FALSE/withdrawn** = refuted or overstated.
Notation: α=k+b, d=1−b; c_j=⌈αm_j⌉, d_j=c_j−αm_j; x_j=p_jσ_j; Y = output, A={Y=y}; floor_sup = M·Σq·max((d+αq)/p, max αq/p).
"Exact" = output i.i.d. q_α^{⊗M} for every p (unknown p, black-box draws). Costs are raw-draw counts, not wall-clock.

## 1. Headline phase transition
| # | Statement | Class / assumptions | Status | Support |
|---|---|---|---|---|
| T1 | Integer α=k: sup_{p,M} IND/JOINT ≤ C_k | exact algorithms; JOINT ≥ c·M/λ_k (KL), IND ≤ M·O_k(1/λ_k) via Lemma I | **draft** (Lemma I proof in PHASE_THEORY §C.1 is short; pilot-event step cites repo theorem §2; C_k not explicit) | none numerical |
| T2 | Fractional α, U_N: c·d·min(N^{1/α}, M/log(MN)) ≤ IND/JOINT ≤ C·min(N^{1/α}, M) | exact algorithms, uniform law U_N | **draft here** (upper E T ≤ C_α(M/λ+L·W_M) and lower E T ≥ c_α(M/λ+W_M) are from the audited repo doc EXACT_JOINT_ONE_LOG_MAIN_THEOREM.md; not re-verified in this inventory). Constants: c_α≈0.024 (KL); log gap (Lemma T) open | PHASE_THEORY §0 table, §B.3 |
| T3 | Lemma T: exact joint verifier with O(W_M + M/λ) | — | **open (conjecture)**; literal packet pays Ω(N log M) (repo theorem) | fit: log term const ≈0.24 (§B.4, measured) |

## 2. Universal lower bounds (every exact algorithm)
| # | Statement | Assumptions | Status | Support |
|---|---|---|---|---|
| L1 | Lemma W: E[T|Y] ≥ max_i (d_i + αMq_i)/p_i | exact for all p | **full** (PHASE_THEORY §E.2; witness step re-proved as PASSIVE_THEOREM Lemma 6 with σ=τ) | y_LB tables §E.2, F.1 "LB" column |
| L2 | Poisson embedding E[τ|A]=E[T|A]; stopping-time change of measure; Lemma 3 tilted output law | exact | **full** (PASSIVE_THEOREM §1–2) | — |
| L3 | Cor 7b: P(τ ≤ t|A) ≤ Π φ_{d_j}(p_j t) | exact | **full** | — |
| L4 | Theorem 7′ with σ=τ: E[exp(Σv_j p_jτ)|A] ≥ Π(1−v_j)^{−d_j} | exact | **full** (§J.2, new) | — |
| L5 | Pathwise T ≥ max_j (c_j-th draw time of j) | any algorithm | **full** (trivial) | — |
| L6 | α=2.75 on LM histograms: no exact algorithm more than ≈1.1× below floor (median) | p̂ = empirical histogram (2^20 draws) | **full as a statement about p̂** (L1 + MC of E max; MC error only) | §E.2 table (0.90 median) |
| L7 | Mean bounds derivable from Thm 7 / Cor 7a are ≤ max_j d_j/p_j ≤ Lemma W (so LB3 ≡ Lemma W) | any passive structure | **full** (Prop J1) | thm7mean_table.txt: Cor7a ≤ LW in 24,000/24,000 Y; max ratio 0.863 |

## 3. Passive class (σ_j decision stopping times; label-j draws after σ_j are no-ops)
| # | Statement | Assumptions | Status | Support |
|---|---|---|---|---|
| P1 | Masking lemma; residual-integrated identity (Prop 5); witness N_j(σ_j) ≥ c_j (Lemma 6) | J-passive (P1–P2), exact | **full** (PASSIVE_THEOREM §3) | — |
| P2 | Theorem 7: P(σ_j ≤ t_j ∀j | A) ≤ Π φ_{d_j}(p_j t_j) | J-passive, exact | **full** | — |
| P3 | Theorem 7′: E[exp Σ v_j p_jσ_j | A] ≥ Π(1−v_j)^{−d_j} | J-passive, exact | **full** (§J.2) | — |
| P4 | Theorem 8: E[e^{−Σs_jx_j}|A] = Π(1+s_j)^{−d_j}·H(s) exactly | + (Wm): N_j(σ_j)=c_j a.s. | **full** | — |
| P5 | Cor 8a: liminf p_*E[T|A] ≥ E[max_j G_j/r_j], G_j ~ Gamma(d_j) indep (≈ ln k for equal masses) | + (Wm), rare-label limit M·max q_j→0, fixed k, m, ratios | **full, asymptotic only** (no explicit error term: gap G2) | — |
| P6 | Tightness: product of independent Gamma(d_j) factories is exact, passive, attains P5 | — | **full** (stated in PASSIVE_THEOREM §4; short) | — |
| P7 | ln k mean bound for passive algorithms WITHOUT (Wm) | J-passive, exact | **OPEN.** (a) relaxed e=2 construction beats E max Gamma by 1.1–2.5% (§I.1, construction **full**, values by quadrature); realisability by an exact factory **open**. (b) Prop J2 (**full**): Thms 7+7′+Laplace-order+mean constraints are jointly satisfiable by a law with E max_k → d — any proof must use the exact e-weighted identity | cex2.json, ineq_cex2.json |
| P8 | LB2(Y) = max(LW, E max G_j/p_j) as a bound for real gates | needs (Wm) AND rare-limit (P5) | **heuristic** for the simple gate on finite instances (gate violates (Wm); no explicit error) | §G.3, lb2_table.txt (simple/LB2 1.04–1.58) |
| P9 | G.2(5) "class theorem" sketch (passive ⇒ Gamma, no (Wm) stated) | — | **WITHDRAWN as stated** — superseded by P4/P5 which need (Wm); §I.1 shows (Wm) matters | — |
| P10 | H.3 non-passive reduction (post-witness draws conditionally Poisson ⇒ ln k) | stated hypothesis + (Wm)-type, asymptotic | **draft** | — |
| P11 | Non-passive algorithm beating E max G | — | **open** (LP relaxations inconclusive, §G.2(6)) | lp_*.jsonl |

## 4. Gate-specific results
| # | Statement | Assumptions | Status | Support |
|---|---|---|---|---|
| G1 | Simple gate per-ticket exactness (outputs ∝ p^α) | repo FIFO design | **full** (§A.1 + Bernstein split) | χ² FIFO passes (§G.4, §H.2) |
| G2 | Simple gate Wald bound y ≥ θ(b)/Z_b, L*=1/2 | simple-gate family | **full** (§A.2) | 0 violations in 1,938 cells (a_rows.json) |
| G3 | Class bound y ≥ 1/(dZ_b) for single-fresh-candidate gates; α>2 p-candidate never beats floor | stated family | **draft** (§A.3 argument short) | — |
| G4 | Clock predictor within ×2 | independent waits | **heuristic** (×2 inf-t bound for independent maxima is standard; queue independence assumed) | a_pred.json: acc 0.926–0.952 |
| G5 | HL-A exactness (adaptive) | hash-logistic design | **draft** (proof at sketch level, §B.2) | 12/12 χ² pass (min p 0.016), neg control rejected 10/12; scope small supports, M≤3 |
| G6 | HL-R exactness | as HL-A + recycled marks | **draft** (§E.3) | — |
| G7 | Completion-order merging is inexact | — | **heuristic proof idea + measured** | χ² rejects 4/4 and 6/6 (§G.4, §H.2) |
| G8 | Type-II success time → Gamma(1−b)/p as pL→0, error O(pL) | type-II ticket | **full** (§F.2) | H.1 decomposition (last success 0.91–0.99 LB2) |
| G9 | Ticket identity E[N−pσ;S] = p s′(p) = −E[N−pσ;F]; E[σ;F] ≥ b·c·p^{b−1}, E[σ;S] ≥ d·c·p^{b−1} | single ticket, passive on its label, E σ<∞, s(p)=c p^b on (0,p_max] | **full** (§I.2) | drag_id.json (MC agrees to 3 digits) |
| G10 | Mark-free-only failures impossible for exact factory; σ ≥ min(H,E_1) with 1−E e^{−pH} ≥ c p^b | same | **full** (§I.2) | — |
| G11 | Stream end ≥ last success + Δ (failed-ticket drag) for all exact joint gates | — | **open** | H.1 drag 0.13–0.53 LB2 at α=1.5 (measured) |

## 5. Measured tables (no theorem content beyond L1)
* F.1 (24 contexts, α 1.25/1.5): simple/LW = simple/LB3 = 1.34–4.27 (α=1.25), 1.80–2.79 (α=1.5), 2-level bootstrap CIs (§F.1, §J.4).
* G.3: simple/LB2 1.04–1.14 (α=1.25), 1.29–1.58 (α=1.5) — relative to a heuristic bound (P8).
* H.2: L-tuning gives no gain (geomean 0.956–1.025).
* B.3: HL-A y down to 0.067 at U65536, α=1.75, M=65536 (synthetic uniform laws; raw-draw counts).
* Heavy-tail caveat (§F.0): few-rep means and per-run medians understate E[cost]; E.3 α=1.75 HL-R medians understate by 1.3–2×.

## 6. What may be claimed in the paper without overstatement
* Phase transition T1/T2 (rates, not constants; T2 relies on the audited repo proof).
* Lemma W (L1) universally; Theorems 7, 7′ universally (σ=τ) and for passive algorithms.
* ln k: only "for witness-minimal passive algorithms, asymptotically (rare-label limit)" (P4–P6), tight within that class.
  Not for general passive or non-passive algorithms (P7, P11 open), and Theorem 7 does not give it (L7, Prop J2).

## 7. Depth / tail-resolution results (added 2026-12-04 ~21:00 EST; phase/K/DEPTH_THEORY.md)
Assumption throughout: ν(x)=#{i:p_i>x} ~ A x^{−θ}, θ∈(0,1); p̂_n = n-draw empirical law; α=1+b ∈ (1,2).
| # | Statement | Status | Support |
|---|---|---|---|
| D1 | Z_b(p̂_n) ~ C n^{θ−b} if θ>b; → Z_b(p) if θ<b. Hence floor/sample ∝ n^{θ−b} (θ>b) | **full** (Karlin-type, §1) | Zipf θ=0.8: exponents 0.55/0.30 measured = θ−b |
| D2 | θ>b, true law: independent floor AND every exact joint algorithm have infinite expected cost (E_q[1/p]=∞; E LW ≥ E of one term = ∞) | **full** | — |
| D3 | θ>b, fixed M: liminf_n E[LW]/floor_sup(p̂_n) ≥ 1 — no exact joint algorithm beats the floor asymptotically in depth | **draft** (isolation argument; needs a dominated-convergence write-up) | Zipf θ=0.8: LW/F 0.035→0.80 (α=1.25, M=1024, 2^16→2^30); 0.21→0.97 (α=1.5) |
| D4 | Mendo/floor → 1/d when Z_b → ∞ | **full** (algebra) | 1.333 / 2.000 measured |
| D5 | Simple gate: simple/floor → 1/d (4/3, 2) as n→∞, fixed M, any L; excess = failed-ticket drag b/d | **draft** (isolated-regime computation + G9 equality case) | Zipf θ=0.8 α=1.5: →2.49±0.70 at 2^24 (consistent); α=1.25 still 0.57 at 2^24 |
| D6 | Beat at depth n needs M ≳ M*(n) ≍ n^{α−θ} (prefactor law-specific) | **heuristic** | Zipf: ×8 M ⇔ 6 octaves (α=1.25), 4 octaves (α=1.5); CALM synthetic M*(n) medians §6 |
| D7 | θ<b: floor converges; simple/floor → θ(b)/Z_b(p) as M→∞ (beat iff Z_b(p) > θ(b)) | **draft** | Zipf θ=0.2, r0=300: α=1.5 ratio flat 0.78–0.92 over 2^16–2^26 |
| D8 | CALM-L N6 contexts have θ≈0.72–0.86 > b at α=1.25 and 1.5 | **measured** (K-growth 2^20→2^23) | theta_k.json, synth_calib.json |
| D9 | Synthetic-law model (calibrated on K only) reproduces N6 2^24: 0.195 vs 0.198, 0.722 vs 0.730 | **measured (postdiction)** | synth_runs.jsonl |
| D10 | N7 2^25/2^26 predictions | **pre-registered** (PRED_N7_v1 20:34:43, v2 20:55:37 EST) | to be scored |

## §8 第 L 轮（2026-12-04 21:2x–21:5x EST）
- **L1（已证明，非新）**：精确只采样、类对倾斜封闭 ⇒ 对任意 M，E τ_M ≥ Σ_j q_j(d+αq_j)/p_j ≥ dZ_{α−1}/Z_α。Fatou 证明不需要 E τ<∞。Z_{α−1}=∞（秩尾 θ≥α−1，只可能在 α<2 时）⇒ E τ_M=∞。优先权在 Dots：THEORY.md（12-03）、COUNTABLE_FIXED_SPECTRUM_THROUGHPUT.md（12-04 11:36）。文件 phase/L/IMPOSSIBILITY.md。
- **L1-finite（证明 + 实测）**：截断 Zipf 下独立最优 Θ(Z_b/Z_α) ≍ V^{1−b/θ}。Qwen 深尾 θ≈0.34；Lemma W 下界留出的理论空间见 IMPOSSIBILITY.md §6。
- **L3（实测，预注册）**：有上限近似采样，TV ≤ P(T>C)。Qwen α=1.5、M=256、ε=0.05 时联合/Mendo = 0.450 [0.443, 0.460]，PASS。但对一个达到 floor 的假想独立采样器只有 0.90–0.93（事后对抗检查）。见 phase/L/SECTION_L.md。
- **猜想**：Zipf 截断下有上限成本 ~ ε^{−(θ−b)/(α−θ)}；联合与独立的 ε 指数相同，差别只在常数。依据是 Dots ORAL_ZIPF_BATCH_DEADLINE 的匹配尾界，未证明。
