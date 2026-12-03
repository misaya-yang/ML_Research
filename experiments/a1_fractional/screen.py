import argparse, collections, csv, hashlib, json, math, random
from pathlib import Path
from statistics import median
A=2.75
def metrics(counts):
    p=sorted((x/sum(counts) for x in counts),reverse=True)
    z=lambda s: math.fsum(q**s for q in p)
    # coefficient of ∏(1+p_i t), scaled by j! on insertion
    none=[1.]
    for q in p:
        none.append(0.)
        for j in range(len(none)-1,0,-1): none[j]+=j*q*none[j-1]
    mu=math.fsum(none)
    return dict(unique=len(p),top1=p[0],top2=sum(p[:2]),powered2=sum(q**A for q in p[:2])/z(A),
        gamma=math.sqrt(z(2))/z(A-1), R=z(A-1)/z(A),
        old_over_R_lb=1+mu*z(2)/z(A-1),mu2=mu)
def good(x,one=.30,pow2=.80): return x['top1']<=one and x['top2']<=.40 and x['powered2']>=pow2

def run(src,tag,size):
    inp=src.read_bytes()
    groups=collections.defaultdict(dict)
    for line in inp.splitlines():
        q=json.loads(line); i=q['sample_idx']; pid=q['pid']; ans=q['extracted_answer']
        assert i not in groups[pid],(pid,i)
        groups[pid][i]=ans if isinstance(ans,str) and ans.strip() else None
    assert len(groups)==size and all(set(g)==set(range(64)) for g in groups.values())
    table=[]
    for pid,g in sorted(groups.items()):
        cnt=collections.Counter(x for x in g.values() if x is not None)
        x=metrics(list(cnt.values()))
        sens=metrics(list(collections.Counter(g.values()).values()))
        halves=[metrics(list(collections.Counter(g[i] for i in ii if g[i] is not None).values())) for ii in (range(32),range(32,64))]
        row=dict(dataset=tag,pid=pid,valid=sum(cnt.values()),counts=sorted(cnt.values(),reverse=True),**x,gate=good(x),
          null_gate=good(sens),split_agrees=sum(good(h) for h in halves),split_metrics=halves)
        table.append(row)
    grid={f'{x:.2f}/{y:.2f}':sum(good(r,x,y) for r in table) for x in (.20,.30,.40) for y in (.70,.80,.90)}
    info=dict(dataset=tag,N=len(table),rows=64*len(table),valid=sum(r['valid'] for r in table),
        sha256=hashlib.sha256(inp).hexdigest(),grid=grid,structural_pass=sum(r['gate'] for r in table),
        sensitivity_null=sum(r['null_gate'] for r in table),both_halves_and_full=sum(r['gate'] and r['split_agrees']==2 for r in table),
        medians={k:median(r[k] for r in table) for k in ('top1','top2','powered2','R','gamma','old_over_R_lb')},
        maxima={k:max(r[k] for r in table) for k in ('gamma','old_over_R_lb')},
        passing=[{k:r[k] for k in ('pid','top1','top2','powered2','gamma','R','old_over_R_lb','split_agrees','null_gate')}
              for r in table if r['gate']])
    return table,info
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('pools',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    dat=[run(a.pools/file,tag,n) for file,tag,n in [('aime60_n64.scored.jsonl','AIME60',60),('math500.scored.jsonl','MATH500',500)]]
    (a.out/'screen_summary.json').write_text(json.dumps([s for _,s in dat],indent=2)+'\n')
    (a.out/'screen_rows.jsonl').write_text(''.join(json.dumps(x)+'\n' for rr,_ in dat for x in rr))
    for _,s in dat: print(json.dumps(s))
