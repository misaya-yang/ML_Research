# Semantic Gravitational Pull: exact theory, ARMD guarantees, and the sharp failure condition
Date: 2026-11-27, box-only. Notation follows `ORAL_CANDIDATE_SCOUT_V2_20261127.md` §3.2.
Every numbered claim below is checked numerically by `verify_armd_theory.py`; the check ID is shown in [brackets]. Results are in `verify_results.json`.

## 0. Setup and notation
- Prompt x; trajectory (CoT + answer) y ~ π_θ(·|x); answer map A(y). Wrong attractor a\*, with marginal m(θ) = Σ_{y: A(y)=a\*} π_θ(y|x). Escape mass ε = 1 − m.
- Score g(y) = ∇_θ log π_θ(y|x). Split it into a **path channel** g_P (reasoning tokens) and an **answer channel** g_A (answer tokens given the path): g = g_P + g_A.
- Conditional means: ḡ := E_{y|A=a\*}[g(y)] and ḡ_¬ := ∇ log(1 − m).
- Path coherence ρ := ‖ḡ‖² / E_{y|a\*}‖g‖². K-sample coherence **κ_K := Kρ / (1 + (K−1)ρ) ∈ [0,1]**, the path-incoherence / feature-cancellation factor.
- Readout: append the forcing string F at prefix y_{<t}. Then q_t(a) = categorical over the candidate set 𝒜_x. ARMD loss: L̄ = E_{t∈T, prefix}[ −log(1 − q_t(a\*)) ].
- **Readout→generation alignment** γ := cos(∇ log(1−m), −∇L̄). **Propagation coefficient** α := d log(1−m) / d(−L̄).
- Twin x′, sharing the concept but not the answer string: **transfer coefficient** τ := ⟨∇log(1−m_{x′}), Δθ⟩ / ⟨∇log(1−m_x), Δθ⟩.

## 1. Theorem 1 — exact path-marginal identities
(i) ∇m = m·ḡ, i.e. ∇log m = E_{y|a\*} g(y). [T1a, rel. err 0.0]

(ii) Since E_π[g] = 0, mḡ + (1−m)ḡ_¬ = 0, so **ḡ = −((1−m)/m) ḡ_¬**. [T1b, rel. err 0.0]

(iii) **NSR** on a dead group (K samples iid from π(·|a\*); GRPO with any baseline on 0/K either reduces to this or gives zero) uses Δθ = −η Σ_i g(y_i). Then E Δθ = −ηKḡ, and to first order
  **E Δ(1−m) = ηK (1−m)²/m · ‖ḡ_¬‖²**. [T1d: predicted 7.0925155e−8, realised 7.0925198e−8]

(iv) Exactly, **E‖Σ_i g_i‖² = K E‖g‖² + K(K−1)‖ḡ‖² = K²‖ḡ‖² / κ_K**. [T1c: exact 992.767011 = via-κ 992.767011; Monte-Carlo with 20k groups 993.079]

**Corollary 1 (the two multiplicative slowdowns).** Per unit step norm, the escape efficiency is
  **Eff_NSR := E⟨∇(1−m), Δθ⟩ / √(E‖Δθ‖²) = (1−m) · ‖ḡ_¬‖ · √κ_K.**
- Factor (a) is the marginal escape factor (1−m).
- Factor (b) is the path-coherence factor √κ_K: a fraction 1 − κ_K of the squared update norm goes into path-orthogonal directions and moves no mass.
- Under normalized K=16 steps the formula matches Monte-Carlo to within 1.6% across 9 cells [T4a].

*Proof sketch.* ∇(1−m) = −mḡ, so E⟨−mḡ, −ηΣg_i⟩ = ηKm‖ḡ‖². Divide by ηK‖ḡ‖/√κ_K from (iv), then use (ii). ∎

## 2. Lemma 2 — the answer channel saturates; readout unlikelihood does not
Take a softmax head with logits ℓ and p = p(a\*).
- ‖∇_ℓ log p‖² = (1−p)² + Σ_{b≠a\*} p_b², which lies in **[(1−p)², 2(1−p)²]**.
- ‖∇_ℓ log(1−p)‖², with components −p and p_b·p/(1−p), lies in **[p², 2p²]**.

[T1e: 100 random heads with p ∈ {0.5,…,0.999}; the ratio to the bound is in [1.262, 1.597] for both.]

## 3. Theorem 2 — path coherence is (1−m)²-small (why normalization does NOT rescue path-level RL)
Assumption (A1), a path-noise floor: E_{y|a\*}‖g_P‖² ≥ σ_P² > 0, uniformly as m → 1. Reasoning tokens keep a non-vanishing score; it grows with CoT length.

By Thm 1(ii), ‖ḡ‖ = ((1−m)/m)‖ḡ_¬‖. Hence
  **ρ ≤ ((1−m)/m)² ‖ḡ_¬‖² / σ_P²,  κ_K ≤ Kρ,  Eff_NSR ≤ √K (1−m)² ‖ḡ_¬‖² / (m σ_P).**

So even with per-step normalization (Adam-like, clipping, KL trust region), path-level negative RL escapes at a rate **quadratic** in (1−m).
- [T4c] ρ/(1−m)² is constant across m₀ ∈ {0.8, 0.95, 0.99} to within 2.5%: 0.563/0.576/0.577 at (c=0.9, L=4); 0.02512/0.02515/0.02516 at (c=0.5, L=64); 0.005263/0.005265/0.005265 at (c=0.2, L=256).
- The answer-channel ("feature") coherence alone is m-independent: 0.907 / 0.632 / 0.529 for c = 0.9 / 0.5 / 0.2. **The cancellation is caused by the path-noise floor meeting a (1−m)-shrinking answer signal, not by the answer features themselves.**

## 4. Theorem 3 — escape-time lower bound for path-level negative reinforcement
Let ε₀ = 1−m₀ and G = sup_traj ‖ḡ_¬‖. Escape means reaching m = ½.
- **Regime U** (gradient flow, unnormalized; the Mei-et-al. regime): **T_NSR ≥ (1/ε₀ − 2) / (2ηKG²)**.
  - [T3d] The bound holds at all 5 depths, e.g. m₀=0.99: bound 1.980 ≤ realised 4.09.
  - [T3a] Realised log-log slope of T vs 1/(1−m₀) is **1.016**. T·(1−m₀) = 0.036, 0.042, 0.0425, 0.0409, 0.0404 for m₀ = 0.8, 0.9, 0.95, 0.99, 0.995.
- **Regime N** (normalized step δ): from Thm 2, steps ≥ (1/ε₀ − 2) σ_P / (2√K δ G²), still Θ(1/ε₀).
  - This bound is first-order and holds in expectation. The efficiency is a ratio of expectations.
  - [T5b] Realised NSR steps are 112 / 455 / 1925 for m₀ = 0.8 / 0.95 / 0.99 (c=0.5, L=64; mean of 3 seeds).

## 5. Theorem 4 — ARMD escape-time upper bound (as a function of γ and m₀)
For gradient flow on L̄: d log(1−m)/dt = η γ ‖ḡ_¬‖ ‖∇L̄‖.

By Lemma 2, ‖∇L̄‖ does not vanish as q → 1. If along the trajectory γ ≥ γ_min > 0, ‖ḡ_¬‖ ≥ G_min and ‖∇L̄‖ ≥ R_min, then
  **T_ARMD ≤ log(1/(2ε₀)) / (η γ_min G_min R_min)**, i.e. Θ(log 1/(1−m₀)).
- [T3e] The bound holds at all 5 depths (m₀=0.99: T=0.22 ≤ bound 0.56, γ_min=0.9992).
- [T3b] The log-log slope is 0.267, and T is linear in log(1/(2ε₀)) with maximum relative residual 4.9%. T = 0.09/0.12/0.16/0.22/0.25.
- [T3c] The speed-up NSR/ARMD grows with depth: **2.0, 3.5, 5.3, 18.6, 32.3** at m₀ = 0.8, 0.9, 0.95, 0.99, 0.995.

**Normalized regime.** Eff_ARMD = (1−m) γ ‖ḡ_¬‖ √κ^q_K [T4b, max rel. err 1.1e−5]. Hence
  **Eff_ARMD / Eff_NSR = γ √(κ^q_K / κ_K) ≥ γ √κ^q_K · m σ_P / (√K (1−m) G)**, which grows as 1/(1−m).
- Monte-Carlo ratios: 7.7 / 30.5 / 152.4 at (c=0.5, L=64) and 16.5 / 66.0 / 330.1 at (c=0.2, L=256), for m₀ = 0.8 / 0.95 / 0.99.
- [T4d] The readout/path coherence ratio is ≥ 40 in every cell and grows with depth (629 → 10,054 → 251,321 at c=0.5). This is far above KG1's G1 threshold of 5.
  - Caveat: the toy's absolute ratios depend on σ_P. **Only the (1−m)⁻² scaling is a robust prediction.**
- [T5a/T5b] Stochastic K=16 normalized trajectories: ARMD escapes in all 18 runs. NSR/ARMD step ratios are 4.9, 9.5, 25.7 (c=0.5) and 7.2, 13.3, 35.8 (c=0.2).

**α identity:** α = γ ‖ḡ_¬‖ / ‖∇L̄‖. [T2a: predicted 0.613778 = realised 0.613778, with γ = 0.6327] This links KG1's measured α to γ.

## 6. Theorem 5 — the sharp failure condition (the theory predicts KILL too)
(a) **γ ≤ 0 ⇒ no escape.** If γ ≤ 0 along the trajectory, then d log(1−m)/dt ≤ 0. ARMD drives the readout down (L̄ → 0) while generation stays put or *deepens*. This is **readout hacking / decoupling**.
- [T6b] Measured γ = −0.171: q 0.95 → 0.0011, but m 0.95 → **0.987**.
- [T6b] Measured γ = −0.442: q → 0.00095, m → **0.999**.

(b) **Small γ ⇒ the readout is used up before generation moves.** |d log(1−m)/dt| ≤ η‖ḡ_¬‖‖∇L̄‖, and ‖∇L̄‖ = O(q̄) by Lemma 2. So escape **halts once the readout is fixed**.
- [T6b2] γ = 0.034: q 0.95 → 0.0011 while m only goes 0.95 → 0.912.
- Integrated bound under a PL constant μ: |Δlog(1−m)| ≤ 2G√(L̄₀/μ) [T6d]. It is valid but loose (≈100 vs a realised ≈3), so the operative quantities are the rate bound and the measured α.

(c) [T6c] The measured γ tracks the coupling knob: γ = 1.000 / 0.382 / 0.034 / −0.171 / −0.442 for knob = 1 / 0.5 / 0.2 / 0 / −0.3, and escape is monotone in γ.
- Note: the knob value 0 produced γ = −0.17. **The theorem is about measured γ, not the knob.** The first version of check T6b was keyed on the knob and failed; it was re-keyed on measured γ and the reason is logged here.

**Operational KILL predicate** (KG1 K2 / KG2 online monitor): α < 0.1 with readout drop Δ(−L̄) large ⇔ γ‖ḡ_¬‖/‖∇L̄‖ small ⇒ readout hacking; ARMD gives no escape.

## 7. Proposition 6 — twin transfer is concept share, not method name
To first order, Δlog(1−m_{x′}) = ⟨∇log(1−m_{x′}), Δθ⟩ [T7a, exact accounting].
- A pure string ban (LEX, gradient only into answer-string-identity parameters) has **τ = 0** whenever the twin's answer string differs. [T7b: LEX escapes the original (T=0.20) but the twin drop is **0.000**]
- **Honest finding:** at matched original escape, NSR, ARMD and Gold-readout have the *same* τ in the toy: 0.1981 for all three.
  - Twin drops: ARMD 0.0379, NSR 0.0377, GOLD 0.0295.
  - So twin transfer separates *concept vs string*, **not ARMD vs NSR**. ARMD's advantage over NSR is speed: it reaches the same escape 5.3× faster at m₀ = 0.95.
- [T7c] Transfer magnitude is set by τ: τ = 0.198 / 0.713 / 0.925 gives an ARMD twin drop of 0.038 / 0.255 / 0.397, while LEX = 0 in every case.
  - KG1's G3 (ARMD twin drop exceeds LEX by ≥ 0.10) therefore needs τ of roughly ≥ 0.3–0.5 in the real model.
  - The pre-registered 0.10 is achievable but not free. The first version of T7b required ≥ 0.10 at τ = 0.198 and **failed (0.038)**; it is logged in the JSON as `first_run_note`.
- Transparency arm: in the toy, final-token unlikelihood on sampled paths (FTUL) is *identical* to ARMD when the readout equals generation (T = 0.16, twin drop 0.0379 for both). **The theory does not separate early-prefix readout from final-token unlikelihood.** That must be an empirical ablation (KG2 arm A5).
- Gold-readout (VeriFree-style) escapes faster than ARMD when gold exists (T = 0.12 vs 0.16 at m₀ = 0.95). ARMD's case is the *no-gold* regime.

## 8. Exact separation from Mei et al. 2020 (Escaping the Gravitational Pull of Softmax, NeurIPS Oral)
| | Mei et al. 2020 (and the 2021 normalized/NPG follow-up) | This work |
|---|---|---|
| Action | tabular arm with its own logit | answer = **marginal over exponentially many paths**; no answer logit exists |
| Plateau | ∝ 1/π(good) under exact softmax PG | ∝ 1/(1−m₀) via the exact identity Thm 1(ii), for *sampled* path gradients |
| Second slowdown | none (σ_P = 0; a single action has κ = 1) | **κ_K ≤ K((1−m)/m)²G²/σ_P²** from the path-noise floor (Thm 2) |
| Does normalization/NPG fix it? | yes: escort / GNPG / NPG remove the plateau | **no**: under normalized steps Eff_NSR = O((1−m)²) (Thm 2); NPG at the answer level is not implementable without an answer parameterization |
| Fix | escort transform of the logits | a forced **readout** creates an explicit answer categorical; anti-saturating UL/MD on it (Lemma 2, Thm 4) |
| New quantity / failure mode | — | readout→generation alignment γ and propagation α; **sharp failure γ ≤ 0 or readout exhaustion** (Thm 5); transfer τ (Prop 6) |

**Not new (say so in the paper):**
- The score-function identity Thm 1(i).
- The softmax saturation computation (Lemma 2).
- The 1/π plateau shape, which is Mei et al.'s.

**New:**
- The path-noise-floor theorem: normalization does not rescue it.
- The κ_K second-moment identity as the coherence instrument.
- The readout channel, with explicit upper bounds in γ, the sharp failure condition, and the α = γ‖ḡ_¬‖/‖∇L̄‖ link to a measurable quantity.

**All results are first-order (gradient-flow / expected-step) statements.** They are tight in the toy and need the measured σ_P, γ and τ of a real LLM (KG1 Phase 1 and the KG2 monitors) to bite.

## 9. Toy model used for verification (`verify_armd_theory.py`)
- Paths z = (o, a): M = 64 openings and n = 5 answers. Path channel ⟨θ_P, ψ_o⟩ with ‖ψ_o‖² ≈ L (CoT energy).
- Answer logits ⟨Θ_C[role], h_o⟩ + s_L θ_L[token], with h_o = c·u + √(1−c²) v_o. The concept u is shared with the twin; the twin's tokens are disjoint.
- Readout = generation logits evaluated at φ₀ + B(φ−φ₀), where B = g₀I + √(1−g₀²)Q and Q is a random orthogonal matrix.
- All path expectations are by exact enumeration in float64. Only regime-N groups are Monte-Carlo.
- **25 checks, 25 PASS, 29.0 s on box CPU (run 09:02 AM EST).** Script sha256 3fd49619…ed24bc; JSON sha256 3d380863…2aaf2d61f.
