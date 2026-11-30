# Track 2 Rare-Event Pass@k Calibration Report (2026-11-27)

- **Kernel:** `mingjieyang1/track2-rea-kg1-20261127-681c` — `COMPLETE` (NOT a Kaggle quota error).
- **Runtime:** 12:36 PM EST – 5:06 PM EST (`16,237 s` ≈ 4h 31m); hit internal time guard after completing 4 of 12 calibration problems (`pair-17`, `pair-1699`, `pair-1997`, `pair-3158`). Secondary TPS/MBAR and bonus dead-problem Base-vs-Instruct probe did not run due to the time guard.
- **Pre-registration:** `/workspace/icml_audit/track2_rare_event_rlvr/KG1_PREREG.json` (frozen 2026-11-27 12:35 EST).

## Overall Verdict: **HARD KILL (pre-registered criterion D) + INCONCLUSIVE sample size (`|S| = 4 < 6`)**

Even on the 4 completed problems (all 4 have `p_gt ∈ [0.005, 0.05]`), the primary twisted SMC estimator (`beta=0.5`, `N=64`) **loses decisively to wall-clock-matched AND decode-token-matched brute-force Monte Carlo** on every accuracy/variance metric:

| Gate | Criterion | Observed (`beta=0.5`, `|S|=4`) | Matched-Wall MC | Status |
|---|---|---|---|---|
| Sample size | `|S| >= 6` | `4` | — | **INCONCLUSIVE** |
| A1 (median within 2× / no >5×) | `>=70%` within 2×, `0` outside 5× | `50.0%` (2/4), `1` outside 5× | — | **FAIL** |
| A2 (per-rep within-2× rate) | SMC > MC | `37.5%` | `70.8%` | **FAIL** |
| B (zero-estimate rate) | SMC < MC | `37.5%` | `12.2%` | **FAIL** |
| C (median min-ESS) | `>= 2.0` (KILL < 1.5) | `19.44` / 64 | — | PASS |
| **D (pooled relMSE)** | **SMC < MC (KILL if >= MC)** | **`1.938`** | **`0.465`** (tok: `0.564`) | **HARD KILL** |
| E (pooled mean ratio) | `[0.5, 2.0]` (KILL outside `[0.2, 5]`) | `1.165` | `1.000` | PASS (cancels zeros & overestimates) |

### Secondary `beta=1.0` (even worse)
- `A1`: `25.0%` within 2×, `2` outside 5×; `B` zero rate: `56.2%`; `C` median min-ESS: `6.73`; `D` relMSE: `0.706` vs MC `0.465`; `E` pooled ratio: `0.232`.

## Per-Problem Breakdown (`beta=0.5`, primary)

| Problem | `p_gt` (`hits/1024`) | `N_mc_wall` | `N_mc_tok` | SMC `p_hat` (4 reps) | Median ratio | SMC relMSE | MC relMSE (wall) | min-ESS (4 reps) |
|---|---:|---:|---:|---|---:|---:|---:|---|
| `pair-17` | `0.0244` (25/1024) | 78 | 78 | `[0.00873, 0.01743, 0.03764, 0.0171]` | `0.71×` | `0.219` | `0.512` | `[26.7, 18.5, 33.3, 20.4]` |
| `pair-3158` | `0.0186` (19/1024) | 87 | 65 | `[0.03278, 0.06497, 0.08335, 0.0602]` | `3.37×` | `6.019` | `0.608` | `[16.0, 23.5, 17.8, 10.8]` |
| `pair-1699` | `0.0254` (26/1024) | 86 | 67 | `[0.0, 0.0, 0.0, 0.0]` | `0.00×` | `1.000` | `0.446` | `[41.9, 36.7, 41.4, 46.6]` |
| `pair-1997` | `0.0381` (39/1024) | 86 | 71 | `[0.04313, 0.0, 0.0, 0.04535]` | `0.57×` | `0.513` | `0.294` | `[2.5, 3.2, 9.9, 2.5]` |

## Diagnosis & Honest Stop-Loss
- **Proxy mismatch:** High min-ESS (~18–33/64) paired with 4/4 zeros on `pair-1699` (`p_gt=2.54%`) and 2/4 zeros on `pair-1997` (`p_gt=3.81%`), plus 3.37× systematic overestimation on `pair-3158` (`p_gt=1.86%`), giving 4.17× worse relMSE than wall-matched MC (3.44× worse than decode-token-matched MC), shows the intermediate forced answer-readout potential does not reliably guide particles toward true solution trajectories.
- **Verdict:** **KILL** this forced-readout SMC rare-event calibration sub-path. Do NOT use it for RLVR-vs-Base rare-event claims.

## Raw Outputs
- `/workspace/icml_audit/track2_rare_event_rlvr/kaggle_out/`
