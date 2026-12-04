# G4 next run: can an exact attempt plus a fallback improve answers before a deadline?

> 历史试验协议；保留其 panel/runner 作为对照，不是当前队列。现役入口：[有限预算与 CALM 确认](../../../experiments/a1_fractional/budget_hull/README.md)。

Prior frozen 512-draw math replays did not beat voting. Prior CALM word runs show distribution fidelity and mean latency, not a correctness gain. This run asks a different question: can a capped exact attempt, with a reserved raw answer instead of abstention, improve **correct words delivered by 750 ms** against a tuned-class approximation? It also tests whether the apparent win is just recovering abstentions while worsening the output law.

## First available GPU minute
- Use an authorized Colab allocation through normal capacity controls. G4 first; do not stop or duplicate an already-running GPU queue. No dummy load, headroom filler, session-reset or artificial activity. Existing checkpointed registered science jobs can start immediately on a free G4 instead of waiting on CALM weights.
- Check that the existing CUDA CALM environment satisfies the pinned backend prerequisites (including its existing transformers 4.43.0). Do not install Python, create an environment, or change an active queue. If the CALM preflight fails, leave that experiment pending and use the existing answer-pool generation queue/verified Granite checkpoint on compatible hardware.
- Do not reuse a prior output root. Use a durable root (e.g. existing mounted private Drive) and verify actual SHA read-back from a second machine. Chunk receipts are individually resumable. Run from the pinned isolated branch, not main.

```bash
cd /path/to/ICML_2027/Claude_worksapce/A_STAR_Long
PY=python3  # or the already-installed CALM interpreter
OUT=/content/drive/MyDrive/ICML2027/guarded-deadline-g4-v1
"$PY" -c 'import torch,transformers; assert torch.cuda.is_available() and torch.cuda.is_bf16_supported() and transformers.__version__=="4.43.0"; print(torch.cuda.get_device_name(0))'
test -d /content/drive/MyDrive
"$PY" -Bu NextCard/guarded_deadline.py --stage dev --out "$OUT" --max-new 1
# Verify the first context receipt plus its SHA on durable storage, then run with no limit.
"$PY" -Bu NextCard/guarded_deadline.py --stage dev --out "$OUT"
"$PY" -Bu NextCard/guarded_deadline.py --stage holdout --out "$OUT"
```

## Design and decisions
- Pin LAMBADA source hash, CALM-L weights / vendor source, model device, precision, arm schedules, context IDs, source seeds and code hashes. 16 dev + 96 holdout, disjoint from bundled earlier quality/word-frontier panels; 24/64 independent pairs per context. Check older external runs for additional overlaps before calling this independently confirmatory.
- Same raw stream distribution and physical cap (512 / 2048), randomized interleaved per-context arm order, 750 ms total wall-clock including prefill and host work. Capped Wald without fallback, guarded Wald, raw, mode, empirical-power and factorial-corrected empirical-power. At cap 2048, the primary comparator is the best dev accuracy among raw, mode, empirical and factorial-corrected (including a 640-draw arm) choices, with RMST as tie-break. Freeze that choice before holdout. Exact gold string and every timeout counts as incorrect. Also report strongest of remaining baselines descriptively; claim a general accuracy gain only when the evidence against all relevant controls supports it. Count GPU batch overshoot in wall time, and report physically generated vs consumed labels separately.
- Guarded: reserve the first eligible raw word, then run Wald on the remaining FIFO stream (same already-prefetched GPUs, no new request for the anchor). When the 90%-deadline internal stop or physical cap censors it, use the saved word if the external deadline has not expired. Only the uncapped Wald is exact. Coupling to its continued run gives TV at most P(fallback or abstention), on the extended alphabet. **No assumption that time-to-complete is independent of the word.** Exactness refers to the conditional eligible-word projection, not to unfiltered patches. Do not call fallback output exact or infer TV from top-word overlap. Worst-case TV certificates may be loose.
- On positive held-out accuracy vs strong approximate baseline and credible p95, run replication with CALM-XL and fresh contexts under a separately pinned manifest. If only availability rises, call it a serving tradeoff. If word accuracy does not improve, freeze this line as a negative application test rather than spending another card on near-identical sampling. Afterward, use remaining compute for the existing nonduplicated checkpoint continuation, or release it.
