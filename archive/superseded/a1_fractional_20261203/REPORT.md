# A1 fractional powering · decision report · 2026-12-03

**Theory passes; the unrestricted decomposition lower bound is false; 7B empirical superiority does not pass.** The paper should lead with the **information boundary**, not “integer-first can never be optimal.” In matched sample-only access, the published match-only fractional extension is provably polynomially suboptimal; our new calibrated independent gate closes the gap and is instance-optimal among *all* universal exact algorithms. The real-answer screen finds the concentration mechanism but not an observed speedup, and CALM-L must be reported separately.

## 1. Proved results and boundaries

- [Self-contained proof and model](../../../experiments/a1_fractional/THEOREM.md). For α=k+β, let Z_s=Σp_x^s and R=Z_(α−1)/Z_α. Every universal exact sampler costs at least (1−β)R, and the calibrated construction achieves O_α(R) without knowing support or probabilities. “Universal” is over every countable discrete law; constants can depend on fixed α, not m or p. This also covers infinite R as an infinite-mean statement.
- For an independent gate observing only fresh bits 1[Y=x], universal exactness forces acceptance c p_x^β, c≤1. The exact optimum across **all** universal integer proposal algorithms and all such gates is R + (Z_k/Z_α) inf E[T_k]. This includes a potentially better integer core than published CFTP. It gives Θ(m^(1+β)) vs Θ(m) on the two-rare-label family. The largest possible blow-up of the **match-only** factorization scales as the inverse k-collision scale raised to β.
- **Counterexample to the broader claim:** After an exact p^k proposal, the calibrated gate sees the occupancy of fresh full labels without retaining the proposal's transcript. Its acceptance is C(p) p_x^β, not c p_x^β with a universal constant. It is still independent conditional on x and attains Θ_α(R). Observable labels vs match bits is the difference; reusing old randomness or learning p is not required.
- “Both ends” proved as an α-dependent constant-factor guarantee against the best universal decomposition on concentrated laws, Zipf and elsewhere, with Θ(m) on the rare family. Two exact options (12-draw pilot, or mix a cheap direct attempt into independent calibrated attempts) have complementary finite-cost behavior. No near-1 worst-case guarantee or priority-complete novelty audit. A finite hard query cap does not preserve conditional exactness in general.

Independent cold proof audit fixed the disjoint-tuple second moment term and checked the gate cost; a separate full-label construction audit provided the counterexample. [Rational/enumerative gate tests](../../../experiments/a1_fractional/test_calibrated.py) pass (four checks, including 1,452 fixed-path/label equalities and 20 population identities); [joint smoke](../../../experiments/a1_fractional/evidence/joint_smoke.jsonl) independently verifies exact proposal arithmetic.

## 2. M4 CPU scaling, no LLM inference or GPU

Shared dust exponent 6; 128 uncensored replicates/cell at m=128 to 4096. CFTP square cost is observed and its independent fractional gate/retries are integrated analytically. The calibrated and joint costs are observed full runs. Bootstrap intervals are over independent simulator runs within each size; different from the asymptotic theorem.

| β | Calibrated slope, all sizes [95% CI] | Largest four sizes | Old/calibrated at m=4096 |
|---:|---:|---:|---:|
| 0.25 | 0.251 [0.185, 0.315] | 0.224 [0.101, 0.342] | 0.89× |
| 0.50 | 0.427 [0.365, 0.488] | 0.433 [0.325, 0.540] | 6.47× |
| 0.75 | 0.674 [0.615, 0.734] | 0.703 [0.590, 0.812] | 48.77× |

The largest-four intervals all contain β. All-size intervals for β=.50 and .75 exclude β; finite-scale crossover is material. For β=.25 the new method had not crossed over at m=4096 despite scaling in the predicted direction. [Core figure](../../../experiments/a1_fractional/evidence/scaling.svg) · [All points, fits and intervals](../../../experiments/a1_fractional/evidence/slope_summary.json).

**Extended, variance-reduced check:** independently resample the integer proposal cost, pilot length and residual count envelope, then integrate both factory stages and renewal. Over m=1,024–65,536, slopes are **.242 [.222,.261]**, **.494 [.477,.511]**, **.743 [.726,.759]**. All three include theoretical β. At m=65,536 estimated old/calibrated ratios are 1.93×, 27.79× and 418.14×, respectively. These are estimated expected logical costs using the known synthetic law for Rao–Blackwellization, **not** observed long trajectories or milliseconds. At shared m=4,096, all three reconstructed ratios are within the corresponding full-trajectory bootstrap intervals. [Variance-reduced receipt](../../../experiments/a1_fractional/evidence/rb_summary.json).

## 3. Real-answer diagnostic, before A100

Read the existing 7B scored pools, **60×64 AIME and 500×64 MATH500 unique question×draw indices**; primary conditioning on valid extraction leaves 3,799/3,840 and 31,960/32,000. The screen was locked before computing the metrics: empirical raw maximum ≤.30, raw top two ≤.40, α=2.75 powered top two ≥.80. Same-string labels, null-as-label sensitivity, three-by-three thresholds, split-half stability and source SHA-256 in [screen summary](../../../experiments/a1_fractional/evidence/screen_summary.json). The predictor Γ and 1+μ₂Z₂/Z₁.₇₅ are respectively a scale proxy and a lower bound relative to R, not forecasts of a calibrated implementation's speed.

| Pool | Structural passes | Passes in full pool and both halves | Old/calibrated median on passes | Old/12-draw router median on passes |
|---|---:|---:|---:|---:|
| AIME60 | 15/60 | 2/60 | 0.615× | 0.745× |
| MATH500 | 14/500 | 3/500 | 0.585× | 0.728× |

All 29 positives and 9 frozen concentrated controls were replayed with 256 uncensored outputs per question/arm. The denominator above is the new implementation; the old comparison is per-question cheapest of CFTP+Mendo and direct early-abort rejection. New calibrated 0/29 wins; pooled median .591 [95% question bootstrap .559, .617]. 12-draw router .729 [.692, .765], 0/29 wins. A single-attempt mixture recovered concentrated controls better (.856 AIME; .869 MATH) but also won 0/29 positives, median .613 [.593, .643]. Replay treats each empirical table as the oracle; the 64 original draws limit support and are not 7B population truth or a latency trial. The 29 positives have Γ only 1.86–2.48, while the synthetic large-win cases reach a much larger Γ. **Top-two sharpening alone is not enough; the scale advantage has to pay for calibration.** [Per-question replay and summary](../../../experiments/a1_fractional/evidence/replay_summary.json).

## 4. CALM-L A100 decision and scope

Structural screen passes, so an independent CALM-L test is warranted; the Qwen replay does not warrant spending GPU to repeat these same questions. Lock disjoint canary/tuning/confirmation contexts, compare with the strongest exact baseline, use identical batch search budget and engine, and measure logical draws, physical draws, censored delivery curves and common-deadline RMST. Pilot or canary is not confirmation. Prior Gemini k=2 produced 38/144 and 39/144 prefix vs CFTP censored cells and is neither a fractional experiment nor a common-wall-clock survival comparison. No completed-only timings or conditional-exact claim.

Actual status: the original A100 was occupied by Gemini’s existing CALM-L PoE run. The separate A100 allocation request retried and returned Colab Service Unavailable. No fractional GPU performance result yet; do not interrupt the existing queue. [Frozen executable protocol and status](../../../experiments/a1_fractional/gpu/README.md), including durable Drive checkpoints and restart procedure. The CPU protocol tests passed. A bounded allocation/resume retry is scheduled.

## 5. Reproduce

Python 3 standard library; no model/API use. From this directory:
~~~sh
python3 -B test_calibrated.py
python3 -B validate_and_bench.py --smoke
python3 -B screen.py /path/to/qwen2.5-7b-instruct-4bit evidence
python3 -B sweep.py --arm cftp
python3 -B sweep.py --arm joint
python3 -B sweep.py --arm calibrated
python3 -B sweep.py --arm replay
python3 -B sweep.py --arm mix
python3 -B summarize.py
~~~
The raw new CPU replicate ZIP is in private Drive (SHA-256 31497e16cce5dafaa78a14ca6c6c3133b15be41167cfe06a98221efaa4c067d5). Restore its evidence/slope and evidence/replay to recompute without rerunning. Source scored files are not committed or re-shared. The extended reconstruction rows and per-question screening counts are in a second private archive (SHA-256 a43a55765fdca25e9fc3c46d1fe697b8e8ac1626abe2aaf9faa59fe141cb20c8). Only aggregate and per-question derived receipts belong in Git.
