# CALM exact temperature for a user-visible next word

**Decision this lane can change:** Does sampler-only fractional power improve a real autocomplete decision at a fixed latency, once an action-aware cheap baseline is allowed? A faster warmed-up draw of a four-token patch is not that result. In this test full-patch and user-visible-word temperature are different targets, and we test both.

## Target and closest work

CALM-L releases a 735M next-vector base model, a K=4 decoder and no normalized likelihoods over decoded patches. CALM's [paper §§5/7.5](https://arxiv.org/html/2510.27688v1) analyzes approximate temperature via WikiText n-gram gold accuracy and collision (not user-visible next-word utility). Its [pinned implementation](https://github.com/shaochenze/calm/blob/0249935517df77466a0ef76e33e5a8f18e3fd90a/models/modeling_calm.py) only accepts reciprocal-integer T in the approximate API, using the highest available collision order then weights C(count,k). It also pads prompts on the right to a patch boundary. We reproduce that cascade on the same task-valid output space (not a claim to reproduce its native performance or WikiText task). Fractional count powering is an additional strong same-inverse-temperature approximate comparison. Stanford NLP's prior [semantic-temperature note](https://www-nlp.stanford.edu/blog/maximum-likelihood-decoding-with-rnns-the-good-the-bad-and-the-ugly/) already describes powering groups and preserving within-group temperature. **The target itself is not new.** The experiment is about exact sample-only realization, retained raw patch content, cost, observable failure, and real task utility against action-aware controls.

For one raw CALM patch X conditioned on prompt h, V is the event that X contains a complete leading lexical word (intrinsic patch validity, independent of gold). We condition on V in **all** arms. Invalid raw draws remain in time/cost. Define W=g(X) on V (case-folded first complete lexical word, optional opening quote and leading whitespace; conservative rejection of fragments/invalid special tokens, EOS is a boundary). The two useful quantities are:

- Patch-first: q_chunk(w) = ∑_{x:g(x)=w} p(x|h,V)^α / ∑_x p(x|h,V)^α.
- Word-first: q_word(w) = p(w|h,V)^α / ∑_u p(u|h,V)^α, α=11/4.

Their relative odds differ by the ratio of within-word power moments. Equivalently the log odds in the first target add (1−α) times the difference in order-α Rényi entropies of the two conditional patch laws. An otherwise equally probable word split into m equally likely suffix spellings loses m^(1−α) in the patch-first law. The exact word-first sampler returns the first raw patch mark observed with its chosen word. Since all selector choices apart from the deadline see only words and independent coins, conditional on its entire word stream and chosen word, the mark has exactly p(x|w,h,V). No extra model call. This is a **one-step conditional law**. Extending it over successive contexts gives a product of local escorts, not a globally powered joint autoregressive sequence. The comparison between exact algorithms **within** one target can establish sampler efficiency; a patch-first and word-first utility difference is a target/representation intervention, not an algorithmic speedup on the same law.

## Source, splits, and utility

- [LAMBADA benchmark (Paperno et al.)](https://aclanthology.org/P16-1144/), [original OpenAI English test JSONL](https://openaipublic.blob.core.windows.net/gpt-2/data/lambada_test.jsonl). SHA256 `4aa8d02cd17c719165fc8a7887fddd641f43fcafa4b1c806ca8abc31fabdb226`; 5,153 original rows. Public corpus downloaded to private run cache; no passages are repackaged. Only rows with an independently determinable last lexical word and a unique exact prefix are eligible. Thin random deterministic split by SHA rank, no model scores. Dev, holdout, and canary never overlap: 4, 24, 160 contexts. The holdout has 136/160 gold words literally present in the prefix. Copy present/absent is a fixed descriptive subgroup, not a filtering rule or a mechanism win. Contamination of this public task during pretraining has not been ruled out.
- Model-side input is just the text with the final word removed (no examples, no answer string in the model call). CALM padding follows its official sampler. Runner includes tokenizer, prompt forward, draws, projection and decision time per request, plus physical draw cap. Private receipts store answer/output hashes rather than benchmark passage text. Model and AE Hub revisions locked; five source files pinned and SHA checked. Same fixed microbatch of 64 for every arm, same source seed within each paired prompt/trial; each method's internal coins use independent separate seeds. Timing is same-card, interleaved, and never pooled by SKU or mixed within a partial pair after a restart.
- **Primary:** probability of emitting the gold word by 750 ms. Timeout, invalid-only and draw-cap attempts cost time and count as no delivered gold. Hard stop is 1 s or 8,192 physical raw draws; report 250 ms and 1 s as secondary, without choosing best after seeing holdout. Approximate selectors select only after their prespecified pool returns (nonpreemptible final burst can overshoot; such costs are recorded). Actual wall-clock and draw counts are separate.
- Secondary: delivery and false suggestion, utility `correct − .25 wrong` (fixed illustrative value, not inferred user preference), restricted time to valid delivery, chance two independent visible outputs collide, proper multiclass Brier reward `2 Pr(gold) − Pr(same action)`. Each method's repetitions are independent within context for the U-statistic; timed-out suggestions are a special abstention action, not a correctly sampled word. For exact eventual-law gold we separately report the identification interval [observed gold, observed gold + unresolved] / allocated attempts, **not** a statistical CI.
- Same-arm repetitions are not treated as new contexts. Report paired context-cluster bootstrap; for primary contrast against three cheap families, Bonferroni-simultaneous 95% intervals. Also emit a rough dev-only MDE at the frozen sample size with optimistic selection caveat. A statistically inconclusive result does not exclude a small application gain.

## Baselines and diagnostic

All eight arms deliver a whole valid word from the same raw CALM source. Exact `word_stopped` and `chunk_stopped` use the independent r=2 collision gate from the previous bundle. Exact references independently select the best dev transport for each target among early direct rejection, classic CFTP+Mendo, calibrated leave-one and joint, with a common prefetch grid. Exact arm configurations are selected using delivery/latency, never gold labels. Cheap predictive families tune on disjoint dev gold: chunk empirical fractional power or integer CALM cascade (including N=200), direct word empirical power (2.75 or more aggressive 5.5), and word mode. The untuned raw T=1 valid-word arm controls for no sharpening. Dev schedules 3,528 cells (49 configurations × 24 × 3); holdout 7,680 cells (eight × 160 × 6). Strict per-cell wall cap 1 s is preemptive only between requests, so upper bound including overhead is not strict; arithmetic cell budget around 3.1 hours excluding setup, overshoots, diagnostics, Drive writes. Budget a 45–90 min engineering estimate on A100, subject to real canary/development rates.

For the entropy mechanism, two private independent 2,048-draw pools per context are not used to tune arms or select confirmation tasks. A nominates its top two valid word labels, and B independently measures oriented mass and chunk-collision gaps. At α=2, the B per-label chunk power moments are unbiased histogram pair statistics conditional on the retained sample count when it is at least two. We report whether the same reversal direction appears in both halves, B's mean oriented mass and collision gap and the **actual timely** decision shift from stopped chunk to stopped word on A-nominated contexts. Empirical α=2.75 reversal summaries are explicitly exploratory and potentially biased, not an exact true rank certificate. No TV on sparse samples.

**Outcome interpretations:** 1) Word hangs onto accuracy only relative to rounded chunk temperature but loses to tuned word mode/power: projection useful diagnostic, not new practical sampler. 2) Two exact word methods tie: semantic objective may be useful, but new r=2 gate not necessary. 3) Chunk-to-word flips with failure to improve gold suggest p(word) confidence is not aligned with the target; do not claim arbitrary reward correction. 4) A meaningful application pass requires at least +2 pp in timely gold and positive simultaneous LCB for stopped word against **all three** tuned cheap families. The new gate claim separately requires paired RMST upper CI below 0 vs the frozen fastest exact word comparator, and delivery point estimate not worse by >3pp (an operational check, not an NI proof). Expansion to XL only if both pass on full real L holdout. A failure, incomplete data and mocks never auto-expand.

## Run in the new-card queue

Use the queue's dedicated environment (`transformers==4.43.0`, working CUDA torch BF16, huggingface_hub). Cache model input once and keep raw results in mounted private Drive. Model download is public read, not an external upload.

```bash
OUT=/content/drive/MyDrive/ICML_ASTAR/runs/NEW_CARD/calm_quality_L
python calm_quality/run.py --out "$OUT" --prepare-only --model L
for stage in canary dev holdout; do
  python calm_quality/run.py --out "$OUT" --stage "$stage" --model L || exit 1
done
python calm_quality/analyze.py --out "$OUT"
```

Repeat with the same OUT after a VM reset (identical hardware and software stratum). `--limit-new-blocks N` checkpoints deliberately without pretending a stage completed. Partial pairs from a changed epoch are preserved under `interrupted/` and reacquired whole. Keep input lock, manifests, checked per-cell JSON, dev tuning, diagnostics, summary, and decision. Never merge real and mock, old and new card, or L and XL in one output path. An average across same-SKU runtime strata contains only complete within-instance pairs; runtime membership is reported. Mock is standard-library-only:

```bash
python -m unittest discover -s calm_quality -p test_quality.py
for stage in canary dev holdout; do
  python calm_quality/run.py --out /tmp/calm-q-mock --stage "$stage" --mock
done
python calm_quality/analyze.py --out /tmp/calm-q-mock
```

Evidence today: official code, fixed corpus digest, exact model revision metadata, and the CPU suite (toy rank reversal and mark law plus full protocol). No real CALM output or GPU timings have been generated in this lane.
