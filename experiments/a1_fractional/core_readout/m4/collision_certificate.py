"""Fixed threshold 4/25: empirical coverage and disjoint-half validation."""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path
from margin_f import evaluate
from replay42 import ANCHOR, dump, features, interval, load_file

def describe(labels):
    c=Counter(x for x in labels if x not in ('<none>', '', None))
    n=sum(c.values())
    ss=sum(v*v for v in c.values())
    return dict(valid=n, cert=25*ss <= 4*n*n if n else None,
                unbiased_z2=(ss-n)/(n*(n-1)) if n>1 else None,
                gate=features([v/n for v in sorted(c.values(),reverse=True)],ANCHOR)['gate'] if n else None)

def analyze(source, existing):
    pool=defaultdict(dict)
    for q,i,label in load_file(source):
        if i in pool[q]: raise ValueError(f'duplicate {q}/{i}')
        pool[q][i]=label
    old={str(r['pid']):r for r in json.loads(existing.read_text())['rows']}
    rows=[]
    for q,d in sorted(pool.items()):
        assert sorted(d)==list(range(len(d))) and len(d)%2==0
        labels=[d[i] for i in range(len(d))]
        h=len(labels)//2
        full,a,b=map(describe,(labels,labels[:h],labels[h:]))
        rows.append(dict(pid=q,full=full,a=a,b=b,predict=a['cert'],test_win=old.get(q,{}).get('test_win'),
                         test_cert=b['cert'],test_gate=b['gate']))
    def coverage(vals):
        valid=[x for x in vals if x is not None]; k=sum(valid)
        return dict(k=k,n=len(valid),wilson95=interval(k,len(valid)))
    assert all(not v['gate'] or v['cert'] for r in rows for v in (r['full'],r['a'],r['b']))
    return dict(full=coverage(r['full']['cert'] for r in rows),
                first_half=coverage(r['a']['cert'] for r in rows),
                cross_half_cost=evaluate(rows,'predict','test_win'),
                cross_half_cert=evaluate(rows,'predict','test_cert'),
                cross_half_shape=evaluate(rows,'predict','test_gate'),rows=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pool',type=Path);p.add_argument('existing_margin',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();d=analyze(a.pool,a.existing_margin);dump(a.out,d);print(json.dumps({k:v for k,v in d.items() if k!='rows'}))
