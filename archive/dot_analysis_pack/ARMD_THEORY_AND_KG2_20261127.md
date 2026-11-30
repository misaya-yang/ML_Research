# ARMD theory core + Kill-Gate 2 design (2026-11-27, box-only; no M4, no git)
Files are in `/workspace/icml_audit/armd_theory/`:
- `THEOREM.md`: full statements and proof sketches.
- `verify_armd_theory.py` (sha256 3fd49619…ed24bc).
- `verify_results.json` (sha256 3d380863…aaf2d61f).
- `verify_run.log`.
- `KG2_PROTOCOL.md`.
- `KG2_PREREG.json` (sha256 f299ca9d…898f470c).

Verification run at 09:02 AM EST on box CPU: **25/25 checks PASS in 29.0 s.** Two checks failed in their first version; both were rewritten and both failures are disclosed below. No number was edited by hand.

## 1. Theorem (multi-path marginal gravitational pull) — what is exact
- **Thm 1(i–iv), exact.** ∇log m = E_{y|a\*} g; ḡ = −((1−m)/m)∇log(1−m).
  - NSR on a dead group: E Δ(1−m) = ηK(1−m)²/m · ‖∇log(1−m)‖².
  - E‖Σg_i‖² = K²‖ḡ‖²/κ_K with κ_K = Kρ/(1+(K−1)ρ).
  - ⇒ **Eff_NSR = (1−m)·‖∇log(1−m)‖·√κ_K: two multiplicative slowdowns.**
  - Checks: rel. err 0.0; first-order escape predicted 7.0925155e−8 vs realised 7.0925198e−8; second moment exact 992.767 vs Monte-Carlo 993.079.
- **Thm 2, the new piece vs Mei et al.** With a non-vanishing path-noise floor σ_P, ρ ≤ ((1−m)/m)²‖∇log(1−m)‖²/σ_P². So under *normalized* steps (Adam, clipping, KL trust region) Eff_NSR = O((1−m)²).
  - **Normalization does not rescue path-level RL**, unlike tabular softmax, where normalized PG/NPG removes the plateau.
  - Check: ρ/(1−m)² is constant to within 2.5% over m₀ = 0.8/0.95/0.99 in 3 geometries.
- **Thm 3, NSR lower bound.** T_NSR ≥ (1/(1−m₀) − 2)/(2ηKG²), i.e. Θ(1/(1−m₀)). Fitted log-log slope **1.016**.
- **Thm 4, ARMD upper bound.** T_ARMD ≤ log(1/(2(1−m₀)))/(ηγ_min G_min R_min), i.e. Θ(log 1/(1−m₀)) when γ > 0.
  - Log-log slope 0.267; linear in log(1/(2ε₀)) with max residual 4.9%.
  - **NSR/ARMD speed-up: 2.0, 3.5, 5.3, 18.6, 32.3 at m₀ = 0.8, 0.9, 0.95, 0.99, 0.995.**
  - Exact link to KG1's measured α: **α = γ‖∇log(1−m)‖/‖∇L̄‖** (0.613778 predicted = 0.613778 realised).
- **Thm 5, the sharp failure condition (the theory predicts KILL too).**
  - γ ≤ 0 ⇒ no escape: measured γ = −0.171 gives readout q 0.95 → 0.0011 while m 0.95 → **0.987**; γ = −0.442 gives m → **0.999**.
  - Small γ ⇒ the readout is used up first: γ = 0.034 gives q 0.95 → 0.0011 while m only goes 0.95 → 0.912.
  - Operational KILL predicate = KG1 K2 / KG2 H5: α < 0.1 while L̄ keeps falling.
- **Prop 6, twin transfer** = concept share τ (exact first-order accounting).
  - A pure string ban has τ = 0: twin drop **0.000** even though LEX escapes the original.
  - ARMD twin drop is 0.038 / 0.255 / 0.397 at τ = 0.198 / 0.713 / 0.925.

**Separation from Mei et al. 2020** (full table in THEOREM.md §8):
- (1) There is no answer logit; the answer is a path marginal.
- (2) The second slowdown κ_K exists only with sampled paths plus a path-noise floor.
- (3) Normalization/NPG does not fix it (Thm 2).
- (4) The readout creates an answer categorical where anti-saturation works, but adds the coupling γ, with explicit bounds and a sharp failure condition.
- (5) The transfer coefficient τ.
- Not claimed as new: the score-function identity, softmax saturation, and the 1/π plateau shape.

**Honest limits the paper must state:**
- All results are first-order (gradient flow / expected step).
- In the toy, **NSR, ARMD and Gold-readout transfer identically per unit escape** (τ = 0.198 for all three). Twin transfer separates concept from string, not ARMD from NSR; ARMD's edge is speed.
- **Final-token unlikelihood (FTUL) is identical to ARMD in the toy** when readout = generation. The early-prefix readout is not justified by theory, so it must win empirically (KG2 arm A5, kill K-C).
- **Gold-readout (VeriFree-style) is faster than ARMD when gold exists** (T = 0.12 vs 0.16 at m₀ = 0.95). ARMD's case is the no-gold regime.
- The toy's huge coherence ratios (40 to 10⁶) depend on σ_P. Only the (1−m)⁻² scaling is a robust prediction.

**Disclosed first-run failures, kept in the JSON:**
- (i) T6b was originally keyed on the coupling knob g₀ = 0, which actually produced a measured γ = −0.17. It was re-keyed on measured γ, which is what the theorem is about.
- (ii) T7b originally required ARMD twin drop ≥ 0.10 and got 0.038 at τ = 0.198. It was replaced by the qualitative claim plus a τ sweep (T7c).
- Implication for KG1 G3: the ≥ 0.10 twin-over-LEX margin needs a real-model τ of roughly ≥ 0.3–0.5. It is achievable, not free.

## 2. Numerical verification — key numbers (from verify_results.json)
| Quantity | Value |
|---|---|
| NSR T·(1−m₀), m₀ = 0.8/0.9/0.95/0.99/0.995 | 0.0360 / 0.0420 / 0.0425 / 0.0409 / 0.0404 (∝ 1/(1−m₀)) |
| ARMD T | 0.09 / 0.12 / 0.16 / 0.22 / 0.25 (∝ log) |
| κ₁₆ path vs readout (c=0.5, L=64), m₀ = 0.8/0.95/0.99 | 1.58e−2 / 1.01e−3 / 4.02e−5 vs 0.965 |
| Normalized-step efficiency ARMD/NSR, c=0.5 / c=0.2 | 7.7 / 30.5 / 152.4 and 16.5 / 66.0 / 330.1 |
| Efficiency formula error (Monte-Carlo vs theory) | NSR ≤ 1.6%; ARMD ≤ 0.0011% |
| Stochastic K=16 normalized trajectories, steps to m ≤ 0.5 (mean of 3 seeds), c=0.5 | NSR 112 / 455 / 1925; ARMD 23 / 48 / 75 |
| Same, c=0.2 | NSR 180 / 706 / 2970; ARMD 25 / 53 / 83 |
| Measured γ vs escape (m₀=0.95) | γ = 1.0 → m_end 0.001; 0.38 → 0.238; 0.034 → 0.912; −0.17 → 0.987; −0.44 → 0.999 |
| Twin drop (τ = 0.198): ARMD / NSR / GOLD / LEX / FTUL | 0.0379 / 0.0377 / 0.0295 / 0.000 / 0.0379 |

## 3. KG2 design (summary; full version in KG2_PROTOCOL.md, thresholds frozen in KG2_PREREG.json)
- **Arms** (GRPO core, K=8, 300 steps, same rollout budget):
  - A0 GRPO
  - A1 +NSR
  - A2 +UCB-Con
  - A3 +VeriFree (needs gold)
  - **A4 +ARMD** (bit only, dead groups 0/K with modal share ≥ 0.5)
  - A5 +final-token UL
  - A6 +LEX
  - A7 +entropy
- **Models:** Qwen2.5-Math-1.5B on MI308X (main), plus a cross-family model (Llama-3.2-3B-Instruct or Qwen3-1.7B-Base). Kaggle 2×T4 is used only for the KG2-0 smoke.
- **Objection A (no gold).** Code domain:
  - Cluster programs by output signature on probe inputs that need no expected outputs.
  - a\* = the modal failing cluster. The readout is the forced "function returns" over the outputs observed on the failing test input. ARMD minimizes −log(1 − q(o\*)).
  - VeriFree is undefined for checker-judged, multi-solution or hidden-test problems; its coverage is reported.
  - Math: a\* = the whole math_verify equivalence class, so ARMD is invariant to answer form.
- **Objection B (hacking).**
  - Regularizers: KL anchor; readout-mass anchor on the *unnormalized* candidate mass Z, which blocks "everything unlikely after F"; readout-consistency CE on solved groups.
  - Trip-wires H1–H5: boxed-rate −2 pts, swap > 10%, log Z −0.5 nats, length/repetition ±25%, and the online α̂ < 0.1 twice ⇒ ARMD auto-disabled = Theorem-5 KILL.
  - MATH-P-Simple twin evaluation vs LEX.
- **PASS:**
  - P-A: deep census ≥ 1.5×; pass@64 ≥ +3 pts with CI > 0; pass@1 ≥ −1 pt.
  - P-B: code pass@16 ≥ +2 pts and census ≥ 1.5×.
  - P-C: no hacking; median α̂ ≥ 0.1.
  - P-D: NSR deep/shallow ≤ ⅓, ARMD ≥ 0.7.
  - P-E: cross-family sign.
- **KILL:**
  - K-A: < 1.2× and < +1 pt.
  - K-B: hacked after the retry.
  - K-C: final-token UL ≥ ARMD everywhere.
  - K-D: γ-fail in ≥ 2/3 seeds.
- **Pivots:** math-only; code-only; or method-without-mechanism.

## 4. Side finding (relevant to the live KG1): KG1 v2 is again INCONCLUSIVE, not a scientific PIVOT/FAIL
`armd_kg1/kaggle_out_v2/` (already pulled onto the box, files at 08:53 AM EST) shows:
- **Phase 0 succeeded:** 2,424 rollouts, **22 attractors** (11 train / 11 hold), 20 controls.
- **Phases 1–2 died** at 8:51–8:52 AM EST (13:51–13:52 UTC in the kernel log) with `ImportError: Found an incompatible version of torchao. Found version 0.10.0, but only versions above 0.16.0 are supported` from `peft/tuners/lora/torchao.py`. No adapters were made, so every gate is null.
- The script's mechanical verdict string `PIVOT_OR_FAIL` therefore reflects missing data, not evidence.
- Fix: `pip uninstall -y torchao` (or pin a peft version without the torchao dispatcher) before importing peft. Reuse the Phase-0 bank.
- I did not modify or resubmit anything.
