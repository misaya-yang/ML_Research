"""Save portable numeric evidence without the machine paths, prompt texts or CPU timings."""
import argparse,json,math,random
from pathlib import Path
from statistics import mean
from pilot import sha,write,summary,SIZES
def pack(run,out):
    comp=json.loads((run/'complete.json').read_bytes()); prot=json.loads((run/'protocol.json').read_bytes())
    assert prot['mode']=='archive' and sha((run/'protocol.json').read_bytes())==comp['protocol']
    assert all(sha((run/q).read_bytes())==v for q,v in comp['receipts'].items())
    caps={}
    for m in SIZES:
        ps=[]
        for f in sorted((run/'screen').glob('*.json')):
            c=json.loads(f.read_bytes())
            by={a:summary([r for r in c['rows'] if r['m']==m and r['arm']==a],False) for a in ('shared','serial','image')}
            ps.append(dict(id=c['id'],arms={a:[z['complete'],z['n'],z['penalized_rows']] for a,z in by.items()}))
        rr=random.Random(3911);idxs=[rr.choices(range(len(ps)),k=len(ps)) for _ in range(5000)]
        v={}
        for other in ('serial','image'):
            def calc(ii):
                a=[ps[i]['arms']['shared'] for i in ii];b=[ps[i]['arms'][other] for i in ii]
                return (sum(z[0] for z in a)/sum(z[1] for z in a)-sum(z[0] for z in b)/sum(z[1] for z in b),
                        sum(z[2] for z in a)/sum(z[2] for z in b))
            dd=sorted(x[0] for x in map(calc,idxs)); ratio=sorted(x[1] for x in map(calc,idxs))
            v[other]=dict(delta_delivery_ci95=[dd[124],dd[4875]],penalized_row_ratio_ci95=[ratio[124],ratio[4875]])
        caps[m]=dict(prefix_cells=ps,exploratory_prefix_bootstrap=v,overall=comp['screen'][str(m)])
    write(out,dict(scope='Finite empirical CALM-word DEV bank; this archive previously informed candidate shapes, so not independent confirmation; CPU wall intentionally omitted. Cases hold fixed prefix and include all non-returns.',mode='archive',rule=prot['rule'],data_sha=prot['source_hash'],method_digests=prot['source'],grouped_attempts=sum(len(json.loads((run/q).read_bytes())['rows']) for q in comp['receipts']),cap=prot['cap'],selected=comp['picks'],decision=comp['decision'],fields=['complete','attempts','mean penalized physical rows'],prefixes_bootstrap=5000,results=caps))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('run',type=Path);ap.add_argument('out',type=Path);x=ap.parse_args();pack(x.run,x.out)
