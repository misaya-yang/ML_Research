"""Audit aggregate receipts only; do not print prompts, labels, or logs."""
import argparse
import hashlib
import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean,median

def ci(ds, seed=201091):
    rng=random.Random(seed)
    b=sorted(mean(rng.choices(ds,k=len(ds))) for _ in range(5000))
    return [b[125],b[4874]]

def main(root):
    hashes={}
    def read(dirname,pat):
        out=[]
        for f in sorted((root/dirname).glob(pat)):
            b=f.read_bytes()
            hashes[str(f.relative_to(root))]=hashlib.sha256(b).hexdigest()
            out.append(json.loads(b))
        return out
    single=read('02_calm_l_single48','single_*.json')
    poe=read('04_calm_l_poe36','poe_*.json')
    ar=read('05_calm_l_ar12','ar_*.json')
    bias=read('03_calm_l_bias16','bias_*.json')
    assert len(single)==48 and len(poe)==36 and len(ar)==12 and len(bias)==16

    def panel(group):
        return {k:{m:{'censored':sum(a['summary'][k][m]['censored'] for a in group),
                       'trials':sum(a['summary'][k][m]['n'] for a in group),
                       'median_context_mean_ms_including_call_caps':median(a['summary'][k][m]['mean_ms'] for a in group),
                       'median_context_mean_physical_draws':median(a['summary'][k][m]['mean_calls'] for a in group),
                       'median_context_mean_logical_draws':median(a['summary'][k][m]['mean_logical'] for a in group)}
                  for m in group[0]['summary'][k]} for k in group[0]['summary']}
    def pairs(group, ref, new):
        out={}
        for k in group[0]['summary']:
            ds=[]
            for a in group:
                x,y=(a['summary'][k][m] for m in (ref,new))
                assert x['n']==y['n']
                ds.append((x['censored']-y['censored'])/x['n'])
            out[k]={'delta_delivered':mean(ds),'context_bootstrap95':ci(ds)}
        return out
    arsum={k:{m:{'fallbacks':sum(a['results'][k][m]['censored_steps'] for a in ar),
                'planned_steps':sum(a['n_chunks'] for a in ar),
                'median_ms_per_step':median(a['results'][k][m]['ms_per_chunk'] for a in ar)}
              for m in ar[0]['results'][k]} for k in ar[0]['results']}
    ps=[]; by_shard={}
    for p in sorted(root.glob('06_qwen_dualview_dev_*')):
        rs=read(p.name,'shard_*.json')
        by_shard[p.name]=sum(len(x['problems']) for x in rs)
        ps.extend(y for x in rs for y in x['problems'])
    assert len(set(x['unique_id'] for x in ps))==len(ps)
    qwen={'problems':len(ps),'by_job':by_shard}
    if ps:
        qwen['symbolic_p1']=mean(x['sym_p1'] for x in ps)
        qwen['symbolic_p4']=mean(x['sym_p4'] for x in ps)
        qwen['pot_p4']=mean(x['pot_p4'] for x in ps)
        qwen['disjoint_support']=sum(x['empty_intersection'] for x in ps)
        qwen['fallback_product']={}
        for j in ('1x1','2x1','2x2'):
            ds=[(x[f'prod_{j}_acc'] if x[f'prod_{j}_acc'] is not None else x['sym_p4'])-x['sym_p4'] for x in ps]
            qwen['fallback_product'][j]={'delta_vs_symbolic_p4':mean(ds),'question_bootstrap95':ci(ds)}
        qwen['sequence_p4_subset_n']=sum(x['len_stats']['seq_p4_acc'] is not None for x in ps if x.get('len_stats'))
    summary={'as_of_utc':datetime.now(timezone.utc).isoformat(),'single_48':panel(single),
      'prefix_minus_cftp_delivery':pairs(single,'cftp','leaveout_prefix'),
      'poe_36':panel(poe),'monomial_minus_recursive_delivery':pairs(poe,'recursive_poe','leaveout_monomial'),
      'bias_16_contexts':len(bias),'ar_12':arsum,'qwen_dev':qwen,'source_artifact_sha256':hashes}
    print(json.dumps(summary,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);main(a.parse_args().source)
