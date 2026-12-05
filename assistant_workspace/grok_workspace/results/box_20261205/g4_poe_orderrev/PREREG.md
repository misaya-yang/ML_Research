# PREREG — S5 PoE (vocab-aligned) + U_N order reversal M>=2048
Written 2026-12-05 09:57 EST, BEFORE launch. Both jobs are CPU replay (pure Python/numpy on sealed spectra / synthetic U_N);
neither uses the GPU. Run on G4 CPU: <=24 procs total, nice 19. No GPU contention with Codex P4.

## (a) PoE Qwen7B x Qwen1.5B, aligned vocabulary
Alignment: Qwen7B bank [256,152064] -> first 151936 columns, renormalised in float64. Full vocabulary, no top-k.
Gate A (abort/KILL if fails): ids/domains/panel_sha/token_sha equal across banks; tokenizer.json token->id maps identical
(both 151665 real tokens, hashed); 7B mass dropped beyond col 151936 <= 1e-6 per context.
Design: 64 stratified contexts (first 16 per domain, same as original S5), power pairs (1,1),(2,1),(1,2),(2,2),
algorithms exact_monomial (leave-out, exact) vs naive_reject. REPS=96 per (ctx,pair,alg) (orig 24), cap 2^18 draws, censored reps counted.
Naive reject expected cost is computed EXACTLY from the probability vectors (Wald: E_attempt / Z, Z=sum p1^a p2^b) -> no tail sampling error there.
Harness sanity: empirical naive mean within 3 SE of exact value in >=90% of uncensored (ctx,pair) cells, else status INCONCLUSIVE.
Verdicts per pair (paired over contexts, bootstrap 95% CI of mean(mono - naive), plus ratio of means):
 - PASS(mono cheaper): CI upper < 0 and censored frac <= 5% for both algs.
 - KILL(mono not cheaper): CI lower > 0.
 - INCONCLUSIVE otherwise or censoring > 5%.
Also report fraction of mean cost from the top 1% most expensive reps (tail representation) and the share of exact naive cost from tokens with p<1e-5.
Exactness of the monomial sampler is NOT re-tested here (done in earlier suites); only cost.

## (b) U_N order reversal, M in {512(anchor),2048,4096,8192}, N in {64,256,1024}
Per (N,M): reps=24 independent seeds; arms: k2 CFTP (M outputs), k2 leave-out, alpha=1.5 independent Wald, alpha=1.5 universal joint (one-log) sample_group.
Metric r = mean cost(alpha=1.5 joint) / mean cost(k=2 CFTP) (bootstrap 95% CI over reps). Prior data (N=256): r=4.43,8.55,... ,2.34 (M=256), 1.89 (M=512): decreasing, no r<1 up to M=512.
 - PASS(order reversal): exists N and M>=2048 with joint complete-rate >=0.9 and CI upper of r < 1.
 - KILL(no reversal in range): at M=8192, for every N with complete-rate >=0.9, CI lower of r >= 1, and fitted log-log slope of r vs M over {512..8192} reported.
 - INCONCLUSIVE: joint complete-rate < 0.9 (draw cap hit) in cells that decide the verdict.
Also report amortization = ind Wald / joint (>1 means joint amortizes).
Costs are raw oracle draws (sampling work); no wall-time claim.
