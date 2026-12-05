"""Frozen secondary XL 128 readout: nested tail bins plus missing SLA, not total-TV claim."""
import argparse, json, math, collections, sys
from pathlib import Path
from statistics import mean
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'gpu/xl80-v2'))
from readout import boot,items
from run_xl80 import binom_tail,read
def k90(m,p,lo):
    for k in range(lo+1,m+1):
        if binom_tail(m,p,k)<=.10:return k
    return m+1
def physical_cat(r,low,high):
    if not r['delivered']:return 0
    n=r['counts'][-1]
    return 1+(n>=low)+(n>=high)
def squared_projected(u,t):
    n=len(u);z=collections.Counter(u)
    return sum(c*(c-1) for c in z.values())/(n*(n-1))-2*sum(z[i]*t[i] for i in range(4))/n+sum(v*v for v in t)
def run(root):
    _,dev=items(root/'dev');p,z=items(root/'confirm')
    assert len(z)==64 and p['ms']==[128] and p['stage']=='confirm'
    old=read(root/'dev/complete.json')['ranked_approx_dev_only'][0]
    vals=[[],[]]
    for c in z:
        grp={a:[v for v in c['rows'] if v['arm']==a and v['cap']==65536 and v['m']==128] for a in (old,'image_fallback')}
        a=c['thresholds']['128']; b=k90(128,c['pilot_tail_target'],a)
        for j,r in enumerate(c['tail_refs']):
            s=binom_tail(128,r,a);t=binom_tail(128,r,b)
            q=(0,1-s,s-t,t)
            by={m:squared_projected([physical_cat(x,a,b) for x in u],q) for m,u in grp.items()}
            vals[j].append(by[old]-by['image_fallback'])
    return dict(m=128,cap=65536,n=len(z),opponent=old,positive_favors_image=[mean(a) for a in vals],
                ci95_per_ref=[boot(a) for a in vals],
                scope='secondary, two predeclared pilot-derived nested thresholds, projected squared event-law loss with abstention')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('verified',type=Path,nargs='?');p.add_argument('--selftest',action='store_true');a=p.parse_args()
    if a.selftest:
        assert k90(128,.1,13)>13 and k90(128,1.,128)==129
        assert squared_projected([0,0],(0,0,0,1))==2
        assert squared_projected([3,3],(0,0,0,1))==0
        print('SECONDARY_TAIL_SHAPE_SELFTEST_OK')
    else:print(json.dumps(run(a.verified),indent=2))
