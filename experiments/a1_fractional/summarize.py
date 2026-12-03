from collections import defaultdict
from math import log, exp, log2
from pathlib import Path
from statistics import mean, median
from random import Random
import json
from sweep import MS, ALPHAS, moment
P=Path('evidence')
B=2000
def load(p): return json.loads(p.read_text())
def fit(xs,ys):
    m=mean(xs); v=mean(ys)
    return sum((x-m)*(y-v) for x,y in zip(xs,ys))/sum((x-m)**2 for x in xs)
def ci(xs):
    ys=sorted(xs); return [ys[int(.025*len(ys))],ys[int(.975*len(ys))-1]]
def bm(r,x): return mean(r.choices(x,k=len(x)))
def generate():
    r=Random(2026120302); x=[log(m) for m in MS]
    old=[load(P/'slope'/f'{m}-2-cftp.json')['costs'] for m in MS]
    rows=[]
    for a in ALPHAS:
        alpha=float(a)
        for arm in ('joint','calibrated'):
            raw=[load(P/'slope'/f'{m}-{a}-{arm}.json')['costs'] for m in MS]
            z=[(moment(m,2)/moment(m,alpha),moment(m,alpha-1)/moment(m,alpha)) for m in MS]
            ratios=[(mean(o)*p+q)/mean(v) for o,v,(p,q) in zip(old,raw,z)]
            boot=[[log((bm(r,o)*p+q)/bm(r,v)) for o,v,(p,q) in zip(old,raw,z)] for _ in range(B)]
            t=dict(alpha=alpha,beta=round(alpha-2,2),arm=arm,
                full=fit(x,[log(v) for v in ratios]),full_ci=ci([fit(x,s) for s in boot]),
                last4=fit(x[-4:],[log(v) for v in ratios[-4:]]),
                last4_ci=ci([fit(x[-4:],s[-4:]) for s in boot]),
                points=[{'m':m,'old':mean(o)*p+q,'new':mean(v),'ratio':k,
                         'ratio_ci':[exp(b) for b in ci([bs[i] for bs in boot])]}
                         for i,(m,o,v,(p,q),k) in enumerate(zip(MS,old,raw,z,ratios))])
            rows.append(t)
    (P/'slope_summary.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows

def svg(rows):
    W,H=980,420; y0,wh=330,255
    colors={'calibrated':'#075b65','joint':'#ac5625'}
    items=['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="420" viewBox="0 0 980 420">',
        '<rect width="980" height="420" fill="#fff"/><style>text{font:13px sans-serif; fill:#182027}.label{font:16px sans-serif}.title{font:bold 19px sans-serif}</style>',
        '<text x="40" y="25" class="title">Exact fractional powering: old / new mean oracle draws</text>',
        '<text x="40" y="47">Synthetic rare heads + dust; 128 draws-to-output trials per cell. Bars: bootstrap 95% intervals.</text>',
        '<text x="475" y="385" text-anchor="middle">m (log₂ scale)</text>',
        '<text x="19" y="238" transform="rotate(-90 19 238)">Old / new (log₂ scale)</text>',
        '<text x="180" y="407" style="fill:#075b65">● Independent calibrated gate</text>',
        '<text x="440" y="407" style="fill:#ac5625">● Joint sampler</text>',
        '<text x="640" y="407">– – theoretical slope (anchored)</text>']
    X=lambda i,j: 66+313*i+43*j
    Y=lambda v:y0-(log2(v)+3)*wh/11
    for i,a in enumerate([float(x) for x in ALPHAS]):
        items.append(f'<text class="label" x="{X(i,0)+102}" y="70" text-anchor="middle">β = {a-2:.2f}</text>')
        for v in (.125,.25,.5,1,2,4,8,16,32,64,128,256):
            items.append(f'<path d="M{X(i,0)} {Y(v)}H{X(i,5)}" stroke="#e0e5e5"/>')
            if i==0:items.append(f'<text x="{X(i,0)-6}" y="{Y(v)+4}" text-anchor="end">{v:g}</text>')
        for j,m in enumerate(MS):
            items.append(f'<text x="{X(i,j)}" y="349" text-anchor="middle">{m}</text>')
        subset=[q for q in rows if q['alpha']==a]
        anchor=subset[1]['points'][0]['ratio']
        items.append(f'<path d="M{X(i,0)} {Y(anchor)}L{X(i,5)} {Y(anchor*32**(a-2))}" stroke="#5f666b" stroke-dasharray="5 5"/>')
        for q in subset:
            color=colors[q['arm']]; pts=q['points']; dx=2 if q['arm']=='joint' else -2
            points=' '.join(f'{X(i,j)+dx},{Y(p["ratio"])}' for j,p in enumerate(pts))
            items.append(f'<polyline fill="none" stroke="{color}" stroke-width="1.6" points="{points}"/>')
            for j,p in enumerate(pts):
                l,h=p['ratio_ci']; xx=X(i,j)+dx; yy=Y(p['ratio'])
                items.append(f'<path d="M{xx} {Y(h)}V{Y(l)}" stroke="{color}"/><circle cx="{xx}" cy="{yy}" r="3.5" fill="{color}"/>')
    (P/'scaling.svg').write_text('\n'.join(items+['</svg>'])+'\n')
def real():
    r=Random(32908731)
    screen={(x['dataset'],x['pid']):x for x in map(json.loads,(P/'screen_rows.jsonl').read_text().splitlines())}
    rows=defaultdict(dict)
    for p in sorted((P/'replay').glob('*.json')):
        x=load(p); rows[x['family'],x['m']][x['arm']]=x
    arms=('old','reject','joint','calibrated','pilot','mix')
    assert len(rows)==38 and all(set(a)==set(arms) for a in rows.values())
    d={}
    for (ds,pid),a in sorted(rows.items()):
        s=screen[ds,pid]; m={k:mean(a[k]['costs']) for k in arms}
        d.setdefault(ds+(':pass' if s['gate'] else ':control'),[]).append(dict(pid=pid,arms=m,
           both_halves=s['split_agrees']==2,gamma=s['gamma'],
           competitive={a:min(m['old'],m['reject'])/m[a] for a in ('joint','calibrated','pilot','mix')}))
    d['combined:pass']=[v for name,p in list(d.items()) if name.endswith(':pass') for v in p]
    summary=[]
    for group,rr in d.items():
        out={'group':group,'questions':len(rr),'median_gamma':median(v['gamma'] for v in rr),'arms':{}}
        for arm in ('joint','calibrated','pilot','mix'):
            x=[v['competitive'][arm] for v in rr]
            out['arms'][arm]={'median':median(x),'CI_question_bootstrap':ci([median(r.choices(x,k=len(x))) for _ in range(B)]),
                 'wins':sum(t>1 for t in x),'ge1_5':sum(t>=1.5 for t in x),
                 'ratio_agg':sum(min(v['arms']['old'],v['arms']['reject']) for v in rr)/sum(v['arms'][arm] for v in rr)}
        summary.append(out)
    (P/'replay_summary.json').write_text(json.dumps({'summary':summary,'per_problem':d},indent=2)+'\n')
    return summary
if __name__=='__main__':
    z=generate(); svg(z)
    for q in z:
        print(q['alpha'],q['arm'],round(q['full'],3),[round(v,3) for v in q['full_ci']],round(q['last4'],3),[round(v,3) for v in q['last4_ci']],round(q['points'][-1]['ratio'],2))
    for q in real(): print(q)
