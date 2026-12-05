# P4 generalization — preregistration (frozen 2026-12-05 10:40 EST, before any timed cell)

Purpose: P4 (CALM-L, α=2.75, M=1, block 256, panel 822e914f) was judged FRAGILE: heavy-tailed mean ratio 0.271 vs median 0.399 / geo-mean 0.376, single model, single α, no on-device exactness evidence, block-size dependence. This run tests whether the Image advantage over the ICLR §8 CFTP+Mendo reproduction (sample_old) generalizes.

## Code
Unchanged P4 sampler code (copied from the oral-joint-handoff redo/staged bundle into a new directory; original untouched): image = interleaved_image_wald (r=2), iclr_cftp_mendo = sample_old, pair_mendo = sample_reject, prechecked_wald. New driver `p4_general.py` only adds: fresh panel, α/model/block parameters, label logging, exactness sampling. Same NativeOracle (every raw generated row billed), cap 32768 rows, SLA 2 s, M=1, common-random-numbers: per (config, prefix, rep) all four arms reset to the same torch seed; arm order shuffled per (prefix, rep).

## Panel (fresh held-out)
64 LAMBADA-test contexts (same frozen public source sha 4aa8d02c…), excluding every lambada id and every prompt/context string found in any json/jsonl/txt/md/csv under ~/projects/ICML_2027/{results,experiments} (1192 ids, 686 prompts), ranked by sha256 of rule "p4-general-fresh-panel-v1". 8 reps per prefix per config. Stratum threshold = median pilot z2 (4096-row pilot, untimed) of the 64 prefixes per model; z2 ≤ threshold = diffuse.

## Grid (in this order; timed stages run with exclusive GPU, verified by nvidia-smi before every prefix)
- T1 CALM-L α=2.75 block 256 (fresh-panel replication of the headline)
- E1 exactness CALM-L α=2.75 (16 prefixes, n=1000 per arm, untimed)
- T2 CALM-L α ∈ {1.5, 2.25, 3.5} block 256; α=2.75 block ∈ {64, 1024}; α=2.0 block 256 (placebo)
- T3 CALM-XL: same as T1+T2 minus placebo
- E2 exactness CALM-L α=1.5 and CALM-XL α=2.75
Block = prefetch size = physical CALM microbatch.
Note on α: at integer α (2.0, 4.0) image and sample_old execute the identical cftp(k) code path, so Image vs ICLR is degenerate there; α=4.0 is replaced by fractional α=2.25 and 3.5, and α=2.0 is kept only as a placebo (expected ratio ≈ 1).

## Readouts (per config; prefix-cluster bootstrap, 10000 resamples, 95% percentile CIs)
Ratios Image/ICLR (and Image/pair, Image/prechecked): (a) mean-wall ratio = Σ elapsed / Σ elapsed (failures at their actual elapsed); (b) median ratio = median elapsed / median elapsed; (c) geometric mean over prefixes of per-prefix mean-elapsed ratios; (d) paid-rows mean ratio; (e) same per stratum. Failures (row cap / wall) counted per arm and reported; delivery delta = delivery(image) − delivery(iclr).

## Criteria (fixed now)
- H1 headline replication (T1): PASS if geo-mean ratio upper95 < 0.60 AND median ratio upper95 < 0.70 AND delivery delta ≥ −0.02. KILL if geo-mean ratio lower95 > 0.80. Else FRAGILE.
- H2 generality over fractional α × model (8 cells at block 256): GENERAL if geo-mean ratio upper95 < 0.80 in ≥ 6/8 cells and no cell has lower95 > 1.00; NARROW if ≤ 3/8; else PARTIAL.
- H3 block sensitivity (α=2.75, blocks 64/256/1024, per model): ROBUST if geo-mean upper95 < 0.80 at all three blocks; FRAGILE if any block has lower95 > 0.80.
- Placebo α=2.0: expected 95% CI of geo-mean ratio overlaps [0.9, 1.1]; if not, flag a timing/order artifact and downgrade all wall readouts to INCONCLUSIVE.
- H4 exactness: per (model, α, arm, prefix) χ² goodness of fit of the logged outputs vs plug-in q̂ ∝ p̂^α from an independent 2^20-row reference sample (bins with expected ≥ 5, rest pooled), plus image-vs-iclr two-sample homogeneity χ². PASS if no Benjamini–Hochberg q < 0.01 across all tests; FAIL otherwise (to be investigated; plug-in reference error is a known caveat and makes this a high-power but not exact test).
