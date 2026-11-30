# Track 1: reviewer-attack list (one page). Written 2026-11-27 ~23:55 EST.
Each item gives the objection, our current evidence, and what would answer it. "Have" means a file exists; "need" means not yet run.

1. **"It's just 'optimize longer': an experimental detail, not a finding."** (CROSS_VENUE §8 flags this exact risk.)
   - Have: a 1.27–1.41× gain that saturates (KG3). The pre-registered ≥1.5× was NOT met (INTERMEDIATE).
   - Need: KG4 showing the change alters a published conclusion, i.e. the slope behind Table 1 (G_oral ≥ 1.5). If G_oral ≤ 1.2, the honest paper is a robustness confirmation, and the reframe should say so.
2. **"Your 'strong' search is arbitrary; a different one would move n50 again, so 'saturated' means nothing."**
   - Have: saturation only within one family (Adam + cosine + restarts).
   - Need: one qualitatively different searcher (discrete or GCG-style token search, or a second-order method) at m=1. Also a restart-count sweep R ∈ {1, 2, 4, 8} to test the restart model's prediction (§4.6) that extra restarts add little.
3. **"8 or 12 targets per cell is too few; n50 differences of 30% are within noise."**
   - Have: no confidence intervals on n50. The S fp32 curve is non-monotone at n28/n32 because of bank variance.
   - Need: a bootstrap CI on n50 per protocol (CPU-feasible from saved first-success steps) and ≥20 targets (the anchor uses 20).
4. **"Different targets from the anchor (uniform tokens, not PG19 / GloVe)."**
   - Have: KG4 uses the anchor's GloVe-word recipe (12 strings, prefixes).
   - Need: PG19 spans. Table 1 is computed on PG19, so the G_oral inference is only indirect until then.
5. **"One small model."**
   - Have: Pythia-160M only, plus low-power Mamba-130M.
   - Need: ≥3 sizes or families (Pythia-410M, Qwen-0.5B, Gemma-270M), at least at m ∈ {1, 3, 5}.
6. **"The fp32-recheck point is about numerics, not accessibility; fp16 IS the deployed model."**
   - Have: a 20–23% target-level fail rate, but only a −3% to −6% n50 effect.
   - Answer: we do not claim fp32 is "right". The claim is that the definition must name ν, because certificates do not transfer across numerics. Need: bf16 and fp32 training (not just recheck) to separate optimisation from scoring effects.
7. **"The Mamba comparison is underpowered."**
   - Have: two truncated cells (n50(1) > 20, n50(2) ≥ 24).
   - Need: a faster SSM kernel (mamba-ssm CUDA) or a larger GPU, then m=1..5 at matched protocol. Until then, Mamba stays out of the headline.
8. **"Bounds section is a pile of negative results."**
   - Have: C1 falsified (counterexamples), B1 6.96×, B1e 4.18×, C2e 2.3–2.7×, B2 vacuous.
   - Answer: frame them as evidence that the empirical side, not the counting exponent, is the bottleneck (with Theorem A: the exponent is tight over free weights). Need: either one candidate that passes 2×, or a short appendix only.
9. **"Patience 500 is a reasonable default; you changed several knobs at once."**
   - Have: arm S differs in lr, betas, schedule, restarts and steps simultaneously. From KG3 restart wins, lr 3e-2 contributed most (27 and 30 successes vs 18 and 20 at lr 1e-2).
   - Need: a one-knob-at-a-time ablation (lr, schedule, restarts, patience) at m=1 on CPU-cheap sizes or a single T4 session.
10. **"Prereg was amended."**
    - Have: KG4 v1 was superseded by v2 before any push, with the reason recorded (kg3m throughput). Both shas are logged in STATUS.md and KG4_PREREG_v1_superseded.json.
    - Answer: full disclosure of the timeline in the appendix.
