# A100 fallback experiment: same exact semantics, paired free-running continuation

Use this only after the existing corrected selective smoke has a receipt or is rejected in development. Do not replace the protected Qwen dual-temperature process or launch two versions concurrently. No fitting on confirm. The initial native smoke is two already-frozen fresh prompts, with physical 32-row prefetch on both arms, same horizon, same total and per-step allowance. It uses the existing pinned Qwen revision. Requires the pre-existing CUDA Python environment.

```sh
B=experiments/a1_fractional/budget_hull
python -Bu "$B/qwen_exact_ar_match.py" --panel "$FROZEN_TWO_PROMPTS" --out "$AR_MATCH_SMOKE" --horizon 32 --alpha 2.75 --raw 16384 --per-token 640 --seconds 60
```

Each request truly appends its own selected tokens. If any step hits the raw or time cutoff the request abstains; the partial path is diagnostic only. Both policies are eventually exact without cutoff. On the extended output space including whole-request abstention, the TV to the unbounded sequence is the probability of abstention, not a bound on the conditional TV of survivors. No comparison with a manipulated pilot-conditioned target.

Phase success: 4 hashed per-arm/request records with actual full or aborted CUDA paths, unchanged source revision and same budgets; look at truncation and available headroom before any 16-context dev/independent holdout, and never claim smoke is a win. The script reuses same-source seeds where prefixes coincide, interleaves arm order per prompt, and keeps evaluation log p/log q separate from counted policy time. Selected-token likelihood is not answer quality, and entropy is not Distinct-n.

Local status: CLI parses under the existing NumPy environment and the physical budget allocator passed 28,672 randomized transition checks. CUDA has not been tested for this new entry.

Clock accounting: every new CUDA draw batch is checked before launch and after return. A batch already launched is charged in full even if it finishes past the deadline; in-flight CUDA is not cancelled. Wall and raw abstentions are separate. Logit computation is also charged; the evaluation-only scoring block is excluded from the online clock and exported separately. Do not infer a delivery guarantee for any real service from this offline measurement.

Use a fresh output directory for this protocol when upgrading from an older script; resume the same directory only with matching script, oracle, panel, and options. The process ID is logged to stderr, not included in the immutable summary.
