#!/usr/bin/env python3
"""Screen M128 receipt projections; not a preregistered test or full joint TV."""
import argparse, collections, hashlib, json, math, random
from pathlib import Path

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def tail_prob(n, p, k):
    return math.fsum(math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))

def loss(obs, q):
    # Unbiased squared distance of categorical frequencies to the reference law.
    # Categories: missed deadline, delivered below tail threshold, delivered at/above.
    counts=collections.Counter(obs)
    n=len(obs)
    assert n>=2 and len(q)==3
    return (sum(c*(c-1) for c in counts.values())/(n*(n-1))
            -2*sum(c*q[j] for j,c in counts.items())/n + sum(x*x for x in q))

def compare(d, nboot=4000):
    seal=json.loads((d/'complete.json').read_bytes())
    proto=d/'protocol.json'
    assert sha(proto)==seal['protocol']
    protocol=json.loads(proto.read_bytes()); m=protocol['m']
    assert len(seal['receipt_shas'])==32
    allrows=collections.defaultdict(list)
    for name,digest in sorted(seal['receipt_shas'].items()):
        assert Path(name).name==name and sha(d/name)==digest
        x=json.loads((d/name).read_bytes()); assert x['protocol']==seal['protocol']
        rates=[x['target_h2'][-1],x['target_h3'][-1]]
        k=max(1,min(m,math.ceil(m*sum(rates)/2)))
        groups=collections.defaultdict(list)
        for row in x['rows']: groups[row['cap'],row['arm']].append(row)
        for cap in protocol['budgets']:
            assert all(len(groups[cap,arm])==4 for arm in protocol['arms'])
            for i,p in enumerate(rates):
                t=tail_prob(m,p,k)
                vals={}
                for arm in protocol['arms']:
                    rows=groups[cap,arm]
                    vals[arm]=loss([0 if not r['delivered'] else 1+int(r['counts'][-1]>=k) for r in rows],(0,1-t,t))
                for arm in protocol['arms']:
                    if arm!='image_fallback':
                        allrows[cap,i+2,arm].append(vals[arm]-vals['image_fallback'])
    out=[]
    # Bonferroni simultaneous percentile intervals over reported comparisons.
    rng=random.Random(1205); lo=.025/max(1,len(allrows))
    for (cap,half,arm), vals in sorted(allrows.items()):
        b=sorted(sum(rng.choices(vals,k=len(vals)))/len(vals) for _ in range(nboot))
        out.append(dict(cap=cap,half=half,opponent=arm,positive_favors_image=sum(vals)/len(vals),
                        approximate_simultaneous_ci=[b[int(nboot*lo)],b[min(nboot-1,int(nboot*(1-lo)))]]))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('directory',type=Path,nargs='?');p.add_argument('--selftest',action='store_true');a=p.parse_args()
    if a.selftest:
        assert loss([1]*4,(0,1,0))==0
        assert loss([0]*4,(0,1,0))==2
        assert abs(tail_prob(128,.03,1)-(1-.97**128))<1e-12
        print('self-test passed')
    else:
        print(json.dumps({'scope':'finite projection screen, conditional on empirical reference halves; no true-law joint TV claim','results':compare(a.directory)},indent=2))
