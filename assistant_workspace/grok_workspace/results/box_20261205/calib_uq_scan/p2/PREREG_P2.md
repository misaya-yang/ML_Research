# P2 — Does the sampler change the semantic-entropy conclusion? Frozen 2026-12-05 10:40 EST BEFORE any generation.
Model: Qwen/Qwen2.5-7B-Instruct, bf16, HF transformers (no vLLM; shared card, ~25 GB footprint), Colab G4 session a1-calm-g4-3ade0321, /content/calib_p2/.
Data: TriviaQA rc.nocontext validation (HF mandarjoshi/trivia_qa). Seeded permutation (numpy seed 0): first 10 = few-shot examples (chat turns), next 1000 = evaluation set.
Prompt: first user turn "Answer the following question with a short answer of a few words, no explanation." then 10 Q/A turns, then the test question.
Arms (10 samples/question, max_new_tokens 24, explicit GenerationConfig overriding model defaults, repetition_penalty 1.0; identical torch seeds per batch across arms):
  A: T=1.0, no top-p, no top-k (exact model law)
  B: T=1.0, top-p 0.9, top-k 50 (Nature SE setting)
  C: T=0.5, no top-p/top-k (Kuhn best)
  G: greedy answer (correctness reference, Kuhn protocol)
Answer = text before first newline, stripped.
Correctness of an answer: SQuAD-style normalisation (lowercase, strip punctuation/articles/extra spaces); correct iff normalised answer equals a normalised alias, or a normalised alias appears as a whole-word substring of it.
Clustering (per question, per arm, over the 10 samples + greedy answer): identical normalised strings merge; otherwise Kuhn et al. greedy representative clustering with microsoft/deberta-large-mnli, bidirectional entailment (argmax = ENTAILMENT both ways) on "question + answer".
PRIMARY metrics (per arm):
  AUROC of discrete SE (entropy of cluster frequencies of the 10 samples) for predicting greedy answer wrong.
  ECE (15 equal-width bins) of semantic confidence = share of the 10 samples in the greedy answer's cluster, vs greedy correctness.
SECONDARY (reported, not gated): likelihood-weighted SE (cluster mass from untruncated T=1 sequence probabilities of unique samples), SE_conf protocol (correctness of the top cluster's representative, confidence = top share), selective accuracy at 20% rejection.
Inference: paired bootstrap over questions, 10,000 resamples, 95% percentile CI, for Δ = A − B (PRIMARY) and Δ = A − C (secondary).
Gate (applied to A vs B; same rule reported for A vs C):
  PASS iff |ΔAUROC| >= 0.02 with CI excluding 0, OR |ΔECE| >= 0.03 with CI excluding 0.
  KILL iff |ΔAUROC| < 0.01 and |ΔECE| < 0.01 and both CIs inside [-0.02, 0.02].
  Otherwise INCONCLUSIVE.

## Operational note 10:40 EST (before any metric was computed)
First launch (BS=16) used 57 GB VRAM on the shared card; killed our own PID after 5 batches of arm A, partial gen_A discarded. Relaunched with BS=4 and a 0.30 per-process memory cap. Only batch size / torch seed indices change; arms, seeds-identical-across-arms, metrics and gate unchanged.

## Operational note 11:10 EST (before any metric): NLI stage crashed (DeBERTa fp16 dtype error). Switched NLI model to fp32 and skip reloading the generator when all generations are done. Generations untouched.
