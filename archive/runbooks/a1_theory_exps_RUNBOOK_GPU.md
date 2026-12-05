# Tonight: reproduce ICLR Table 3 before scaling out

**First card: the paper replication, not APD, not LoRA, and not Duet.** Start from
the validated integration checkout when available. If the card arrives first,
clone the pinned upstream source in Colab: branch `claude/polish-plan-20261203`,
commit `0a6e0553a4048cfb00cce57c9c790ccfb3bcb8e1`. Do not use a pending local
integration revision that is not on GitHub. Use distinct persistent Drive
directories for smoke and paper. Mount Drive and set OUT before commands.

```bash
git clone --branch claude/polish-plan-20261203 https://github.com/misaya-yang/ML_Research.git /content/ml_research
git -C /content/ml_research checkout --detach 0a6e0553a4048cfb00cce57c9c790ccfb3bcb8e1
cd /content/ml_research/Claude_worksapce/a1_theory_exps
python -m pip install vllm datasets
OUT=/content/drive/MyDrive/ICML/a1-table3-20261203
mkdir -p "$OUT"
nvidia-smi
python -u exp5_llm_generate.py --out "${OUT}-smoke" --model qwen7b --datasets math500 --limit 4 --requests_per_call 512
python -u exp5_llm_generate.py --out "$OUT" --plan paper
python -u exp5_llm_generate.py --out "$OUT" --manifest "$OUT/manifest_paper.json" --worker 0 --workers 1 --requests_per_call 1024
# On the integrated branch (not the emergency upstream checkout):
python -u exp5_llm_replay.py --out "$OUT/replay-paper" --pools "$OUT/pools" --grid paper --subsample paper --validate-pools-only
python -u exp5_llm_replay.py --out "$OUT/replay-paper" --pools "$OUT/pools" --grid paper --subsample paper
```

- Smoke should write 4 complete, nonoverlapping question/block files of 128 rows.
  Keep that output out of the paper run. In upstream 0a6e055, do **not** pass
  `--limit 4` with `--manifest`: the subprocess silently loses it.
- The paper manifest explicitly omits GPQA. Estimated hours assume a given
  GPU throughput; use the observed tokens/s/finish reasons and remaining
  jobs to decide whether to queue all work on one allocation. Retain metadata,
  per-block labels and time receipts. Same OUT and same manifest resume.
  Don't run a second worker with overlapping job ownership. Change worker
  count only after all prior workers stop.
- Compare like with like to ICLR'27 Table 3, not raw headline speedups:
  qwen7b/MATH500 87 draws, 7B/AIME 64, 1.5B/MATH500 328, comparable parsing,
  dataset split and alpha/k. The paper used their own answer samples and the old parser may not be fully reproducible. Report missing tasks, failed extraction and
  capped trials; 4-question smoke is never a Table 3 result.
- Only after that comparison is understood, build extreme and **strip GPQA
  jobs before any execution** if authorization is absent. Upstream 0a6e055
  includes them by default. Integration may default to excluding GPQA;
  the filter below is harmless for either version. GPUs use distinct integer
  worker IDs with the same worker count. Do not run APD along this route.

```bash
python exp5_llm_generate.py --out "$OUT" --plan extreme
python - "$OUT" <<'PY'
import json,sys
from pathlib import Path
r=Path(sys.argv[1])
a=json.loads((r/'manifest_extreme.json').read_text())
a['jobs']=[x for x in a['jobs'] if x['job'].split(':')[1]!='gpqa_diamond']
a['est_gpu_hours_total']=sum(x['est_gpu_hours'] for x in a['jobs'])
(r/'manifest_extreme_public.json').write_text(json.dumps(a,indent=2)+'\n')
PY
# Set i to a distinct worker index 0,1,…,N−1 and N to the same worker count on each GPU.
python -u exp5_llm_generate.py --out "$OUT" --manifest "$OUT/manifest_extreme_public.json" --worker "$i" --workers "$N" --requests_per_call 1024
```

Datasets: five public source counts were verified by M4 --list (500,30,15,15,40).
GPQA-Diamond has 198/train in the upstream benchmark definition; M4 has no
Hugging Face login, so it was not loaded. Keep any later authorized GPQA
generation output off Git and store answer labels only.
