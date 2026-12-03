#!/bin/bash
# usage: final01.sh <prov 0/1>   (requires pools/aime60_n64_complete.scored.jsonl copied from M4)
set -e
cd /workspace/a1_rescue/src
PY=../.venv/bin/python
R=/workspace/a1_rescue/results7b_aime
nice -n 10 $PY cost_pools.py --pool 7b_aime64 --src /workspace/a1_rescue/pools/aime60_n64_complete.scored.jsonl --outdir $R --workers 4
$PY phase0_summary.py $R/cost_7b_aime64_singleton.jsonl $R/phase0_summary > /dev/null
nice -n 10 $PY feats_pools.py 7b_aime64 /workspace/a1_rescue/pools/aime60_n64_complete.scored.jsonl /workspace/a1_rescue/feats/7b_aime64.json
R15=/workspace/icml_audit/a1_b0/results15; R7=/workspace/icml_audit/a1_b0/results7b; FE=/workspace/a1_rescue/feats
$PY phase1_eval.py /workspace/a1_rescue/phase1_final "1.5B_math500=$R15/cost_math500_singleton.jsonl=$FE/math500.json" "1.5B_aime60=$R15/cost_aime60_singleton.jsonl=$FE/aime60.json" "7B_math500=$R7/cost_7b_math500_singleton.jsonl=$FE/7b_math500.json" "7B_aime64=$R/cost_7b_aime64_singleton.jsonl=$FE/7b_aime64.json" > /dev/null
mkdir -p /workspace/a1_rescue/out/phase0 /workspace/a1_rescue/out/phase1
$PY make_report_p01.py $R/phase0_summary.json /workspace/a1_rescue/phase1_final.json /workspace/a1_rescue/out/phase0 /workspace/a1_rescue/out/phase1 $1 60
