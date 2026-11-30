# Track 1 (RB-7): tighter weight-derived bound on accessible outputs. Results, 2026-11-27

**Overall verdict: INCONCLUSIVE.** No candidate PASSES the pre-registered 2× gate. C1 (linearised reach) is FALSIFIED as an upper bound by a counterexample. C2e (effective-rank counting law) lands at 2.3–2.7×, which is between PASS and KILL. KG2 (Kaggle 2×T4) shows that the KG1 targets used for the original brief ("~7 at binary, ~18 at fp32") were partly optimizer-budget artifacts. At 8000 steps, fp32 n50 rises to 26.7 (gamma 1.25, INTERMEDIATE) and L=2 n50 rises to 8.0.

All numbers below come from files in `track1_accessibility/tight/` and `track1_accessibility/kaggle_out_kg2/`. No git operations were run. No M4 Max was used. Kaggle work was one private T4 kernel.

## 0. Pre-registrations (frozen before computing)
Embedded sha = sha256(json.dumps(content without the sha256 field, sort_keys=True)).

| file | embedded sha256 | frozen |
|---|---|---|
| tight/TIGHT_PREREG.json (C1 + SSM item) | f7f7a079…6f78 | 19:46 EST |
| tight/KG2_PREREG.json (= kernel_kg2/) | 620871…50d8 (also embedded in kernel output) | 20:08 EST |
| tight/C2_PREREG.json (effective-rank law, called "C2e" here to avoid a clash with the SSM item) | file sha256 a698512d…0220 | 20:26 EST |

Why bounds of the counting type cannot be tight (recorded in the prereg): any bound that depends only on (d, L, |V|) is ≥ d·log2 L / log2|V|, and Theorem A shows this exponent is tight over free weights. Also, KG1 L16 = L256 = 17.6, so resolution is not the binding quantity.

## 1. Candidate C1: linearised reach LP. FALSIFIED as a bound; predictive gate FAIL
**Statement.** Linearise the final-LN hidden states around the KG1 init: h_i(x) ≈ h_i(x0) + J_i(x−x0). Then t is linearly accessible over the cube [−c_L, c_L]^768, with c_L = r_q(1−1/L), iff the LP of the margins (f_{t_i}−f_j)^T h_i ≥ 0 over all i and all j∈V is feasible.
- Implementation: HiGHS, top-64 competitors, iterated constraint generation over the full vocabulary.
- J is computed by central finite differences in float64 (delta 2e-3, about 1.5% error vs jvp).
- Target banks are the exact KG1 banks (seed 777).

| L | LP-feasible fraction (n=4 / 8 / 16) | n50_LP | n50_KG1 | ratio | KG1 successes in the same bank |
|---|---|---|---|---|---|
| 2 | 4/8, 1/8, 0/8 | 4.0 | 6.67 | 0.60 | n4 8/8, n8 2/8 → **counterexample** |
| 3 | 7/8, 0/8 | 5.71 | 11.43 | 0.50 | n8 7/8 vs LP 0/8 → **counterexample** |
| 4 | 5/8, 0/8 | 4.8 | 12.0 | 0.40 | n8 8/8 vs LP 0/8 → **counterexample** |
| 16 | 7/8, 2/8, (n16 0/8) | 6.4 | 17.6 | 0.36 | n16 5/8 vs LP 0/8 → **counterexample** |
| 256 | 6/8, 2/8, 0/8 | 6.0 | 17.6 | 0.34 | n16 5/8 vs LP 0/8 → **counterexample** |

- Witness check: the true model evaluated at the grid-projected LP solution was accessible in 0 of all LP-feasible cases.
- **Verdict.** Ratios fall in 0.34–0.60, so the PASS gate fails. No ratio is below 0.2, so the ratio KILL is not triggered. The pre-registered counterexample test fires at every level, so C1 is not an upper bound.
- **Interpretation.** The optimizer reaches far outside the first-order reach set around init. Accessibility is a genuinely nonlinear phenomenon, and local linearisation under-counts it. This kills only the linear-reach sub-path. A second-order or trust-region version would be a new candidate and would need its own prereg.

## 2. KG2 (Kaggle, private, 2×T4): are the KG1 n50 values capacity or optimizer budget?
- Kernel: `mingjieyang1/track1-access-kg2-20261127-eeaa`, COMPLETE, 1176 s. Environment: torch 2.11.0+cu130, transformers 5.20.2.
- Same cramming pipeline and KG1 banks as before; budget up to 8000 steps.

| spec | n50 @ base | @2000 | @4000 | @8000 | gamma | pre-registered verdict |
|---|---|---|---|---|---|---|
| fp32 (base 1000) | 21.33 | 23.0 | 26.0 | 26.67 | 1.25 | INTERMEDIATE |
| L=2 (base 1200) | 4.0* | 4.0* | 4.0* | 8.0 | 2.0 | OPTIMIZER-LIMITED* |

- fp32 curve at 8000 steps: n16 7/8, n20 8/8, n24 8/8, n28 2/8, n32 0/8. Going from 4000 to 8000 steps adds only 0.67, so fp32 looks close to saturating near 27.
- L=2 curve: n8 4/8 at 8000 steps (2/8 at 1200); n12 0/8 at 8000 steps.
- \*Caveat on L=2. The KG2 L=2 grid starts at n=8, and under the n50 convention a first point below 0.5 gives n/2 = 4. That is why the base n50 is 4.0, not KG1's 6.67. If KG1's n4 = 8/8 point is merged in (not pre-registered), the base is 6.67 and the 8000-step value is 8.0, giving gamma = 1.20, exactly the SATURATED boundary. I report the literal verdict and this caveat side by side. Either way, the binary ceiling for this optimizer is about 8, not about 7.
- Consistency with KG1 at the KG1 budget (within 2/8, not gated): fp32 n16 6/8 vs 6/8 ✓; fp32 n24 0/8 vs 0/8 ✓; L2 n8 2/8 vs 2/8 ✓.
- Under AMP, fp32-re-evaluated success is lower than the latched count (fp32 n24: 8 latched vs 5 under fp32 eval). Accessibility is precision-of-evaluation dependent, which matches audit item A4.
- **Updated empirical targets:** fp32 ≈ 26.7 (still rising slowly); L=2 ≈ 8.

## 3. Candidate C2e: effective-rank counting law. INCONCLUSIVE (2.3–2.7×)
**Statement (heuristic, not a rigorous bound).** Let k_eff be the Roy–Vetterli entropy effective rank of the stacked Jacobian ∂h_{1..16}/∂x (12288×768). It is computed at the KG1 init seed for the n=16 bank, targets 0–3. Predicted n50(L) = k_eff·log2 L / log2 50277.
- This is a covering-type count of "L levels on k_eff effective directions".
- Disclosed in the prereg: the data-fit value from KG1 was about 100, and that was known before freezing. Only the erank definition was registered.

**Results.**
- erank per target: 247.4 / 265.2 / 266.4 / 248.9; mean k_eff = 256.99.
- Predictions: L2 16.45, L3 26.08, L4 32.91.

| L | prediction | KG1 n50 | ratio |
|---|---|---|---|
| 2 | 16.45 | 6.67 | 2.47 |
| 3 | 26.08 | 11.43 | 2.28 |
| 4 | 32.91 | 12.0 | 2.74 |

- Against the KG2 L=2 value of 8 (post hoc, not gated): ratio 2.06.
- **Verdict.** Every ratio is above 2 and below 5, so the result is INCONCLUSIVE. C2e over-predicts consistently, which is at least compatible with it behaving like an upper bound, but a 2.5× overshoot is not "tight". C2e does not model the saturation at L ≥ 16, so it says nothing about fp32.
- A non-gated diagnostic, the participation ratio (about 43), would under-predict by about 2.5×. I mention it only to show that the conclusion is sensitive to the effective-rank definition. I do not substitute it for the registered measure.

## 4. SSM (Mamba-130M): does a bounded or contractive state give the same ceiling or a tighter one?
**Formal statement (Theorem C, proved and verified earlier in THEORY_AND_VERIFICATION.md).**
- |h| ≤ bΔmax/(1−e^{−aΔmax}) ≤ b(1/a+Δmax), uniformly in sequence length.
- So with m soft vectors, the number of accessible outputs is ≤ min[(1+2r/ε)^{d·m}, (1+2R/ε_s)^{S}], with S = 24·1536·(16+3) = 700,416 (SSM state plus conv state).
- The second term is m-independent, so a contractive SSM has a ceiling that no prompt length can exceed. A transformer has no analogue, because its KV cache grows with m.

**Consequences.**
- At m = 1 (the cramming setting), both architectures share the same input-side bound (d = 768). The state term binds only once d·m > S, i.e. m ≳ 912 (crossover range 912–1824 depending on the ε/ε_s ratio, from the earlier derivation).
- Empirically, Mamba fp32 n50 was 16.0 at 600 steps (E3), vs Pythia 18.7 at 1000 steps. This is consistent with "same ceiling at m = 1", with the confound that the step budgets differ.

**Pre-registered decay-horizon report (weights only, Δ = softplus(dt_bias), i.e. Δ at zero dt-input; input-dependent Δ will differ).**
- τ = 1/(a·Δ): median of per-layer medians 1.37 tokens; minimum 6.5e-6; maximum 5.5e8.
- Out of 589,824 SSM slots, 121,377 (20.6%) have τ > 27 tokens and 80,377 have τ > 100 tokens.
- Most channels forget the soft vector within about one token, but a long-memory subset of about 1.2e5 slots survives an n≈27 decode.
- Refined (heuristic) crossover: m* ≈ S_eff/d ≈ 121,377/768 ≈ 158 soft vectors. This is still far above m = 1.
- **SSM verdict.** At m = 1 the contractive state gives the same ceiling, not a tighter one. It becomes tighter only for long soft prompts (m ≳ 158–912). This is a falsifiable prediction for a future m-sweep, which was not run.

## 5. Honest summary and next principled candidates
- Killed as an upper bound: C1 (linear reach).
- Inconclusive: C2e (2.3–2.7× over).
- Moving target: the empirical ceilings themselves moved under more optimizer budget (fp32 18.7 → 26.7, binary 6.7 → 8). Any bound that "predicts 7/18" would have been fitting an optimizer artifact.
- Next candidates, each needing its own prereg:
  - (a) trust-region second-order reach, with the radius taken from the KG2 trajectories;
  - (b) a margin-Lipschitz covering bound using a per-position logit-margin Lipschitz constant measured along successful KG2 solutions;
  - (c) a Mamba m-sweep that tests the m* ≈ 158–912 crossover.
- Only (c) needs a GPU, about 1 h on a T4.

## Artifacts
- tight/c1_lp.py, c1_results_L2.json, c1_results_rest.json, c1_log_*.txt
- tight/c2_erank.py, c2_results.json, c2_log.txt
- tight/ssm_horizon.py, ssm_horizon.json
- kernel_kg2/run.py, kaggle_out_kg2/{results,worker0,worker1}.json + log
