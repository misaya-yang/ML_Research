# Air / Colab runbook (2026-12-03)

Base main: 23f0cd799d729bb7df8fb43de9059873f4896a09.
Duet source: 93c375704f57d81d0c57d1ab4ce0e095822f078d.
This integrates the cross-tokenizer experiment only. The separate APD target
audit is not part of this branch. No raw runs or credentials are included.

## First job: validate the pipeline without a GPU allocation

From the repository root on Air:

```bash
python3 -B duet/cross_tokenizer/m4_gap/selftest.py
python3 -B duet/cross_tokenizer/m4_gap/measure_gap.py --help
```

## First real run: pair A on the device already allocated

Pick one host. On Air use `device=mps` (or `cpu` if MPS is unsuitable).
In Colab upload this branch's `duet/cross_tokenizer/m4_gap` directory, install
the dependencies from README, and use `device=cuda` only on an active GPU
runtime. Set the output location to a mounted Drive directory before running
in Colab. Do not reuse the same run directory for a different device.

```bash
src=duet/cross_tokenizer/m4_gap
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
tie. The script's default bootstrap resamples contexts, not source prompts:
treat it as exploratory because positions from the same prompt may correlate.
Do not report it as a confirmatory interval. The script measures one-step
acceptance, not decoding speed or task accuracy. Outputs are written at the
end of each pair, so keep each pair as a separate job and save its JSON before
starting the next one. No idle keepalive is part of this workflow.
