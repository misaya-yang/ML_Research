# Air / Colab runbook (2026-12-03)

Base main: 23f0cd799d729bb7df8fb43de9059873f4896a09.
Duet source: 93c375704f57d81d0c57d1ab4ce0e095822f078d.
This integrates the cross-tokenizer experiment only. The separate APD target
audit is not part of this branch. For tonight's paper decision, APD is the
closer continuation of the powering main line; cross-tokenizer is a backup
and its A smoke does not justify allocating the only GPU. No raw runs or credentials are included.

## First job: validate the pipeline without a GPU allocation

From the repository root on Air:

```bash
python3 -B archive/duet/cross_tokenizer/m4_gap/selftest.py
python3 -B archive/duet/cross_tokenizer/m4_gap/measure_gap.py --help
```

## First real run: pair A on the device already allocated

Pick one host. On Air use `device=mps` (or `cpu` if MPS is unsuitable).
In Colab upload this branch's `archive/duet/cross_tokenizer/m4_gap` directory, install
the dependencies from README, and use `device=cuda` only on an active GPU
runtime. Set the output location to a mounted Drive directory before running
in Colab. Do not reuse the same run directory for a different device.

```bash
src=archive/duet/cross_tokenizer/m4_gap
device=mps   # or cuda on Colab
out="results/local_runs/duet-cross-tokenizer-$(date +%Y%m%d-%H%M%S)-$device"
mkdir -p "$out"
python3 -B "$src/measure_gap.py" --pair A --prompts 2 --per-prompt 3 \
  --device "$device" --out "$out/A_smoke.json"
```

After the smoke run has finite, sensible metrics and reasonable runtime, run
full A and B (20 prompts × up to 10 positions per prompt), with separate JSON
files. C is a replication pair, not a substitute for a failed A/B smoke.
For tokenizer-only branch lengths, run in the output directory with your
absolute path to `branch_length.py`; that script writes `branch_length.json`
to its current directory and does not load model weights.

Inspect same-drafter gaps and both search diagnostics (`tail`, `cut`) first.
Large residuals mean the estimate can be inconclusive, not that the methods
tie. This Air branch charges pruned draft mass in the upper bounds and
bootstraps by prompt, not by token position. An apparent gap below 5% on the
lower-bound estimate cannot establish a tie; a small-gap verdict requires
the upper certificate. Intervals for the smoke are exploratory. The script measures one-step
acceptance, not decoding speed or task accuracy. Outputs are written at the
end of each pair, so keep each pair as a separate job and save its JSON before
starting the next one. No idle keepalive is part of this workflow.

## Decision before using the main card

The separate Claude APD plan asks whether answer-level powering is useful
as a student training target, rather than promising better inference
answer accuracy. Its current stage 0 compares a B-capped Wald+empirical
fallback arm against tuned empirical power. Name it as a hybrid, not an
exact finite-B output. Log uncapped exact cost, capped cost and fallback
rate separately; the uncapped mean <=B gate in the upstream audit is a
different eligibility condition than the hard-B hybrid comparison.

Before regenerating 300 x 512 completions, use available answer banks for
a CPU *screen*, not a confirmatory result. Compare tuned empirical power,
falling-factorial weights, and capped Wald with identical B and shared
prefixes; stratify gold-is-mode vs gold-is-not-mode and report unparsed
mass separately from genuine answer diversity. Freeze one primary budget
on dev or use simultaneous test intervals. Only fresh held-out evidence
supports a decision to train. Stage 0 target correctness alone does not
prove student pass@1/pass@k gains.
