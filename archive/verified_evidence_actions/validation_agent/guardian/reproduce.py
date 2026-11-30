"""Rebuild the frozen Guardian comparison in a fresh output directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parent
THEORY=ROOT.parents[1]/'theory_agent'
TOKEN_SHA='223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7'
TOKEN_URL='https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def semantics(path):
    h=hashlib.sha256()
    for line in path.read_text().splitlines():
        row=json.loads(line)
        for key in ['feature_wall_seconds','prediction_wall_seconds']:
            row.pop(key,None)
        h.update(json.dumps(row,sort_keys=True,separators=(',',':')).encode()+b'\n')
    return h.hexdigest()


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--source-cache',type=Path,default=THEORY/'_scratch_inputs')
    ap.add_argument('--ranks',type=Path,default=ROOT/'_cache'/'cl100k_base.tiktoken')
    args=ap.parse_args()
    out=args.out.resolve()
    if out.exists() and any(out.iterdir()):
        ap.error('--out must be new or empty, to preserve existing frozen results')
    out.mkdir(exist_ok=True,parents=True)
    worker=out/'theory_agent'; worker.mkdir()
    cache=worker/'_scratch_inputs'; cache.mkdir()
    for name in ['guardian_panel.py','guardian_resources.py','guardian_wordplay.py']:
        shutil.copyfile(THEORY/name,worker/name)
    panel_ref=json.loads((THEORY/'guardian_source_receipt.json').read_text())
    res_ref=json.loads((THEORY/'guardian_resource_receipt.json').read_text())
    inputs=panel_ref['input_sha256']|{k:v['sha256'] for k,v in res_ref.items()}
    for name,digest in inputs.items():
        existing=args.source_cache/name
        if existing.is_file():
            assert sha(existing)==digest, f'Public source hash mismatch for {name}'
            shutil.copyfile(existing,cache/name)
    env=os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONHASHSEED='0')
    measurements={}
    def run(name,script,*cmd):
        before=resource.getrusage(resource.RUSAGE_CHILDREN)
        begin=time.perf_counter()
        with (out/f'{name}.log').open('w') as f:
            subprocess.run([sys.executable,str(script),*map(str,cmd)],check=True,
                           stdout=f,stderr=subprocess.STDOUT,env=env)
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        measurements[name]={'wall_seconds':time.perf_counter()-begin,
                            'user_cpu_seconds':after.ru_utime-before.ru_utime,
                            'system_cpu_seconds':after.ru_stime-before.ru_stime}
    run('project_archive',worker/'guardian_panel.py')
    run('prepare_lexicon',worker/'guardian_resources.py')
    assert all(sha(cache/k)==v for k,v in inputs.items())
    assert sha(cache/'guardian_blind.jsonl')==panel_ref['blind_sha256']
    run('treatment_and_infamily_controls',worker/'guardian_wordplay.py')
    frozen=json.loads((THEORY/'guardian_prediction_receipt.json').read_text())
    assert sha(worker/'guardian_predictions.jsonl')==frozen['prediction_sha256'], 'Treatment result changed'
    products=out/'outputs'
    run('independent_readers',ROOT/'readers.py','--cache',cache,'--out',products)
    original_sem=semantics(ROOT/'outputs'/'readouts.jsonl')
    fresh_sem=semantics(products/'readouts.jsonl')
    assert fresh_sem==original_sem, 'Independent answer outputs changed'
    run('paired_scoring',ROOT/'score.py','--cache',cache,'--readers',products,'--out',products,
        '--treatment',worker/'guardian_predictions.jsonl','--frozen-sha256',frozen['prediction_sha256'],
        '--alternative-fields','same_trace','literal_and_clue','clue_grammar','literal')
    run('support_attribution',ROOT/'supports.py','--features',cache/'guardian_feature_cache.jsonl.gz',
        '--scores',products/'item_scores.jsonl','--out',products/'supports.json')
    ranks=args.ranks
    if not ranks.is_file():
        ranks=out/'cl100k_base.tiktoken'
        with urllib.request.urlopen(TOKEN_URL,timeout=45) as f:
            ranks.write_bytes(f.read())
    assert sha(ranks)==TOKEN_SHA
    run('text_token_audit',ROOT/'token_ledger.py','--cache',cache,'--ranks',ranks,'--out',products)
    comparable=['item_scores.jsonl','item_supports.jsonl','token_ledger.jsonl','coverage.jsonl']
    for name in comparable:
        assert sha(products/name)==sha(ROOT/'outputs'/name), f'Frozen audit changed: {name}'
    # Time fields and gzip headers depend on the execution. Check semantic products separately.
    receipt={'verification':'All frozen prediction values, semantic coverage and item-level grades match.',
             'independent_readout_semantic_sha256':fresh_sem,'treatment_prediction_sha256':frozen['prediction_sha256'],
             'verified_sha256':{name:sha(products/name) for name in comparable},'measured_stages':measurements,
             'scope':f'{sys.platform} subprocess wall, user and system CPU, including interpreter startup, file loading and writes. Model serving is outside this replay.'}
    (out/'reproduction.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))


if __name__=='__main__': main()
