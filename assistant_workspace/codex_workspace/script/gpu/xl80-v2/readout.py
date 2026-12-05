from pathlib import Path
import argparse,math,random,collections,json
from statistics import mean
from run_xl80 import read,digest,binom_tail,evaluate
def boot(vals,tail=.025,reps=8000):
    r=random.Random(4015)
    seq=sorted(mean(r.choices(vals,k=len(vals))) for _ in range(reps))
    return [seq[int(reps*tail)],seq[min(reps-1,int(reps*(1-tail)))]]
def items(folder):
    assert (folder/'verified.json').exists(),folder
    seal=read(folder/'complete.json'); p=folder/'protocol.json'
    assert digest(p)==seal['protocol']
    assert all(digest(folder/k)==v for k,v in seal['receipt_shas'].items())
    return read(p),[read(folder/k) for k in sorted(seal['receipt_shas'])]
def compare(folder):
    p,cells=items(folder)
    by=collections.defaultdict(list)
    coactivity=sum(bool((x.get('telemetry_start') or {}).get('foreign') or (x.get('telemetry_end') or {}).get('foreign')) for x in cells)
    for x in cells:
        for m in p['ms']:
            k=x['thresholds'][str(m)]
            for cap in p['caps']:
                selected={a:[r for r in x['rows'] if r['arm']==a and r['m']==m and r['cap']==cap] for a in p['arms']}
                for a in p['arms']:
                    if a=='image_fallback':continue
                    b=selected['image_fallback']; base=selected[a]
                    assert len(b)==len(base)==p['reps']
                    d=mean(t['delivered'] for t in b)-mean(t['delivered'] for t in base)
                    for j,h in enumerate(x['tail_refs']):
                        t=binom_tail(m,h,k)
                        diff=evaluate(x['rows'],a,cap,m,t,k)-evaluate(x['rows'],'image_fallback',cap,m,t,k)
                        by[cap,m,a,j+2].append((diff,d))
    main={}
    for (cap,m,a,h),v in by.items():
        f,de=zip(*v);name=f'{cap}:{m}:{a}:ref{h}'
        main[name]=dict(n=len(f),fidelity_delta=mean(f),fidelity_ci=boot(f,.025/len(by)),
                        delivery_delta=mean(de),delivery_ci=boot(de,.025/len(by)))
    return dict(stage=p['stage'],scoped='faithfulness of one projected tail-count event; not total joint TV',
                observed_coactivity_prefixes=coactivity,total_prefixes=len(cells),comparisons=main)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    print(json.dumps(compare(a.directory),indent=2))
