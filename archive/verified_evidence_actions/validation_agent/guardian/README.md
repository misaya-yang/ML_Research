# Guardian Init — independent held-out evaluation

Of 1,000 held-out clues, combining permitted fragments across three GPT-4-Turbo traces returned 290 correct answers. Allowing fragments only within one trace returned 289. The paired difference was +0.1 percentage points, with four rescues and three harms, a 95% clue-bootstrap interval from −0.4 to +0.6 pp, and exact two-sided discordant-pair p = 1.00. **Every one of the 290 correctly delivered words was already available from literal rereading plus the same conventional clue grammar.**

## Data and delivered answers

Saha et al. released three complete reasoning responses and one shared prompt for each of 2,000 randomly selected clues from the Guardian word-init-disjoint official test split. The public code uses one chat-completions request with multiple returned choices. The evaluation split sorts string ids by SHA-256 of `guardian-init-2000-20261126-v1:` plus id, then by id. The first 1,000 clues fit the readers and pick the independent strongest baseline. All of the remaining 1,000 received a single predicted grid answer before their labels were scored. All 1,000 official answers match their public enumeration. [Original paper, Appendix B.1](https://aclanthology.org/2025.naacl-long.104.pdf) · [Fixed source revision](https://github.com/espressoVi/LMCrossword/tree/b46914556a6aae859752b2c66818e131dd4956f0)

| Reader on identical archived text | Correct / 1,000 | Paired rescues / harms of pooled construction relative to this row |
|---|---:|---:|
| Released three-sample vote | 202 | 100 / 12 |
| Explicit answer line, length check and vote | 247 | 63 / 20 |
| Independent literal rereader | 258 | 47 / 15 |
| Independent ordinary clue transformations + literal rereading, selected on development | 271 | 36 / 17 |
| Stronger matched literal + the treatment's own conventional clue grammar | 286 | 7 / 3 |
| Same-trace fragments + same grammar | 289 | 4 / 3 |
| Cross-trace fragments + same grammar | 290 | — |

The independent comparison was +1.9 pp (95% 0.5 to 3.3). The matched grammar comparison was +0.4 pp (95% −0.2 to 1.0). The frozen treatment and its matched controls each fit their own score function using only the 1,000 development labels; the final one-word readout has no access to a success verifier. The published last-uppercase-token majority exactly matches all 1,000 released predictions. Of its 380 length-invalid answers, 225 acquired a length-valid readout after reparsing the answer line and 45 became correct. The length-aware parser rescued 45 and harmed zero across the full 1,000 (gain +4.5 pp, 95% 3.3 to 5.8). [Published answer-extraction code](https://github.com/espressoVi/LMCrossword/blob/b46914556a6aae859752b2c66818e131dd4956f0/Code/LLM-Inference/src/postprocess.py)

## Which words actually required composition?

| Candidate support | Gold available / 1,000 | Of the 290 correct pooled deliveries, already available |
|---|---:|---:|
| Whole-word trace mentions in the treatment's literal pool | 373 | 263 |
| Treatment's conventional clue grammar | 181 | 97 |
| Union of literal reading and that grammar | 463 | 290 |
| With single-trace fragments | 470 | 290 |
| With cross-trace fragments | 471 | 290 |

The extra eight eligible gold words above the literal-plus-grammar pool occurred at ids 72021, 92517, 71303, 134504, 126997, 35662, 48972 and 131044. Cross-trace composition added one of these beyond single-trace composition, id 126997. The final reader returned zero of the eight. The maximum increase to oracle coverage from cross-trace composition alone on this fixed panel was therefore 1/1,000. The generous independent full-text mention diagnostic ignores punctuation and permits contiguous words to be joined; it finds the gold string in 375 cases, compared with 373 under the treatment's literal generator.

| ID | Gold | Same-trace delivery | Cross-trace delivery |
|---|---|---|---|
| 2660 | ESPALIER | SKELETON | ESPALIER |
| 141586 | MITREJOINT | SECONDHAND | MITREJOINT |
| 49468 | COVER | CATCH | COVER |
| 18543 | TARPAULIN | FUNDAMENT | TARPAULIN |
| 84935 | ADMIT | ADMIT | ALLOW |
| 46503 | BATTER | BATTER | WICKET |
| 77786 | INSTEAD | INSTEAD | LECTERN |

Among 708 retrospectively identified clues whose three root answers all missed, the pooled reader returned 36 correct and the independently implemented conventional reader returned 19. Across the 625 where the gold did not occur as any consecutive word sequence anywhere in the three texts, these readers returned 27 and 13. These subgroups use the gold answer after scoring. WordNet links and exact letter operations mechanically establish lexical compatibility, while the benchmark's reference answer grades the intended clue meaning.

## Costs and the comparison boundary

Every reader received the same three complete archived responses on each clue. On the held-out set these 3,000 replies contain 913,622 visible generated tokens under the official GPT-4-Turbo `cl100k_base` encoding. Individual reply lengths were 52 minimum, 266 median and 1,000 maximum. Per-clue totals ranged from 214 to 2,359, median 866. One instance's three texts are equal in every arm. The readouts use varying amounts of generated text across clues. Three complete, previously generated responses exhaust the available tape; a fresh-restarter with additional responses and a fixed hard per-question allowance is outside this comparison.

Visible shared prompt content accounts for 192,544 tokens in total. Including the two message role strings gives 194,544 once per clue or 583,632 when charging three uncached prompt copies. The archive omits server-side framing, stop-token usage, effective cached-prefill work, original retries, provider latency and any unreturned completions. The original readout's completed and all reinterpreted paid responses use the same visible content. Incremental offline model calls are zero. [Published GPT request implementation](https://github.com/espressoVi/LMCrossword/blob/b46914556a6aae859752b2c66818e131dd4956f0/Code/LLM-Inference/src/api_llm.py) · [OpenAI tokenizer definition and official rank hash](https://github.com/openai/tiktoken/blob/main/tiktoken_ext/openai_public.py)

The original formation and scoring of all five treatment-family arms over all 2,000 clues took 28.244 seconds elapsed. The six independent control readouts together took 5.695 seconds in-process, including 2.204 seconds for common archive and lexical preparation and 0.101 seconds for both training fits. Held-out feature computation summed to 1.675 seconds across the 1,000 clues. These are local CPU-pipeline times, with the individual stage boundaries identified in their receipts. `outputs/reproduction.json` reports elapsed, user CPU and system CPU for a separate reproduction process per stage, including Python initialization and file I/O. In that reproduction, generating all five treatment-family readouts took 28.741 s elapsed (39.549 s user CPU and 0.945 s system CPU); all six independently constructed readouts took 6.778 s elapsed (6.151 s user and 0.608 s system).

## Reproduce

Keep `theory_agent` and `validation_agent` as sibling directories. With Python 3.12, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0 and threadpoolctl installed, run from their common parent:

```bash
python validation_agent/guardian/reproduce.py --out /tmp/guardian_replay
```

Use a new or empty output directory for each independent reproduction. The command rebuilds the question panel and its resources, regenerates all model-family and independent readouts, verifies frozen predictions before loading held-out labels, reruns the paired and support scorers, reconstructs tokens and reports per-stage CPU times. It uses the published, pinned corpus and lexical resources with SHA-256 checks; when local caches are missing it retrieves their public originals. The rank table is verified against OpenAI's published SHA-256. Optional flags are `--source-cache /path/to/raw_inputs` and `--ranks /path/to/cl100k_base.tiktoken`. The output manifest checks semantic values independently from process timestamps.

The original per-question outputs are in `outputs/item_scores.jsonl`, `outputs/item_supports.jsonl` and `outputs/token_ledger.jsonl`. The compact aggregate results are `outputs/score.json`, `outputs/supports.json` and `outputs/token_summary.json`. The pre-evaluation protocol and output freeze are `PROTOCOL.md` and `outputs/readout_freeze.json`. The indicator inventory used for the independent conventional baseline is from Robin Deits' CrypticCrosswords.jl under its included MIT license; the implemented baseline is a subset of its clue operations. [Source solver](https://github.com/rdeits/CrypticCrosswords.jl)
