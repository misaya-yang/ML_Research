"""Frozen main experimental gate. Does not judge acceptance or auto-release compute."""
import argparse, math, sys
from pathlib import Path
from statistics import mean
import json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'gpu/xl80-v2'))
from readout import boot,items
from run_xl80 import binom_tail,evaluate,read
def decide(devdir,confirmdir):
    d,_=items(devdir); p,z=items(confirmdir)
    assert d['stage']=='dev' and p['stage']=='confirm' and p['ms']==[128] and p['model']=='XL'
    b=read(devdir/'complete.json')['ranked_approx_dev_only'][0]
    assert b in p['arms'] and 65536 in p['caps']
    fid=[[],[]]; delivery=[]; harmed=0; ref=[]; gevo=[]
    for x in z:
        th=x['thresholds']['128']; tails=[binom_tail(128,s,th) for s in x['tail_refs']]
        ref.append(abs(tails[0]-tails[1]))
        for j,t in enumerate(tails):
            fid[j].append(evaluate(x['rows'],b,65536,128,t,th)
                         -evaluate(x['rows'],'image_fallback',65536,128,t,th))
        ar={a:[v['delivered'] for v in x['rows'] if v['arm']==a and v['cap']==65536] for a in (b,'image_fallback')}
        assert len(ar[b])==len(ar['image_fallback'])==p['reps']
        f0=evaluate(x['rows'],b,65536,128,0.,th)-evaluate(x['rows'],'image_fallback',65536,128,0.,th)
        f1=evaluate(x['rows'],b,65536,128,1.,th)-evaluate(x['rows'],'image_fallback',65536,128,1.,th)
        gevo.append(abs(f1-f0))
        ds=mean(ar['image_fallback'])-mean(ar[b]);delivery.append(ds)
        harmed+=ds<0
    ci=[boot(f,.05) for f in fid] # Each reference must support improvement: intersection–union rule.
    dc=boot(delivery,.05)
    zero_harm_ucb=1-.05**(1/len(z)) if harmed==0 else None
    lower=min(dc[0],-zero_harm_ucb) if zero_harm_ucb is not None else dc[0]
    return {'contract':{'cap':65536,'m':128,'s':8,'alpha':2.75}, 'frozen_opponent':b,'n_prefixes':len(z),
            'fidelity_gain_h2h3':[mean(a) for a in fid],'reference_only_event_disagreement_mean':mean(ref),
            'fidelity_onesided_lower95_h2h3':[c[0] for c in ci],
            'delivery_diff':mean(delivery),'delivery_onesided_lower95':lower,'observed_harmed_prefixes':harmed,
            'reference_uniform_shift_to_erase_point_gain':max(0,min(mean(f) for f in fid))/mean(gevo) if mean(gevo)>0 else None,
            'primary_native_gate':min(c[0] for c in ci)>0 and lower>=-.05,
            'scope':'single tail-count projection, empirical references, joint deadline category; cannot establish whole-law TV or automatically assign paper score'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('verified',type=Path);v=a.parse_args()
    print(json.dumps(decide(v.verified/'dev',v.verified/'confirm'),indent=2))
