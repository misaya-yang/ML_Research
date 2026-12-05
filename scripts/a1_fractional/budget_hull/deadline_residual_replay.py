"""Frozen-grid CALM CPU replay of timeout-state fallback; no logits or GPU."""
import argparse,gzip,hashlib,json,math,random,sys
from collections import Counter
from pathlib import Path
from fractions import Fraction
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Claude_worksapce/A_STAR_Long/calm_quality"))
from collision_power import stopped_coin, sample_collision
from fractional_power import cftp,power_coin

CAP=640
GRID=[(e,r) for e in [2.,2.75,3.5] for r in [0.,.25,.5,.75,1.]]
BASE=(2.75,0.)
BASELINES=("mix","factorial","phase_oracle")
APPROX={f"only_{b}_{e}":(b,e) for b in (192,256,384,640) for e in (2.,2.5,2.75,3.,3.5,4.)}
APPROX.update({f"envelope_{b}_{t}":(b,("env",t)) for b in (192,256,384,640) for t in (0.,.5,1.)})
ALL=GRID+list(BASELINES)+list(APPROX)

def norm(w):
    t=sum(w.values())
    return {i:x/t for i,x in w.items()}

def add(d,w,coef=1):
    for i,v in w.items():d[i]+=coef*v

def fact(c,e):
    return norm({i:n*(n-1)*(n-.5)**(e-2) for i,n in c.items() if n>=2} or c)

ENV=[0.,0.,math.gamma(3)/math.gamma(.25)]
for j in range(3,641):ENV.append(ENV[-1]*j/(j-2.75))
def approx(c,e):
    if not isinstance(e,tuple):return fact(c,e)
    theta=e[1]
    return norm({i:ENV[n]*(theta if n==2 else 1.) for i,n in c.items()
                 if n>=3 or (theta>0 and n==2)} or c)

def mix(c):
    d=Counter()
    add(d,fact(c,2),.25)
    add(d,norm({i:n*(n-1)*(n-2) for i,n in c.items() if n>=3} or fact(c,2)),.75)
    return d

class Oracle:
    def __init__(self,row,draw):
        self.row=row.tolist(); self.j=self.n=0; self.draw=draw
        self.x=None; self.trial=0; self.at_cap=None
    def draw_one(self):
        if self.n==CAP:self.at_cap=(self.x,self.trial)
        self.n+=1
        if self.j==len(self.row):
            self.row=self.draw(256).tolist(); self.j=0
        x=self.row[self.j];self.j+=1
        return x

def wald(o,rng):
    while True:
        o.trial+=1; o.x=None
        x=cftp(o,2); o.x=x
        if power_coin(rng,Fraction(3,4),lambda:stopped_coin(o,rng,x,2)):
            return x

def seed(*x):return int.from_bytes(hashlib.sha256(repr(x).encode()).digest()[:8],"big")

def run_context(h,ident,side,reps):
    p,alt=h[side],h[1-side]
    exact=norm({i:x**2.75 for i,x in p.items()})
    ref=norm({i:x**2.75 for i,x in alt.items()})
    keys=np.array(list(p));cdf=np.cumsum(np.array(list(p.values()),dtype=float));cdf/=cdf[-1]
    head=set(sorted(exact,key=lambda k:(-exact[k],k))[:16])
    projected=lambda d: .5*(sum(abs(d.get(k,0)) for k in head)+abs(sum(d.get(k,0) for k in head)))
    fold=[];aux=Counter()
    for g in range(2):
        nr=np.random.default_rng(seed("draw",ident,side,g))
        rng=random.Random(seed("coin",ident,side,g))
        draw=lambda n:keys[np.searchsorted(cdf,nr.random(n))]
        tab={k:Counter() for k in ALL}
        for j,row in enumerate(draw(reps*CAP).reshape(reps,CAP)):
            c=Counter(row.tolist()); o=Oracle(row,draw)
            if j==0:
                check_rng=random.Random();check_rng.setstate(rng.getstate())
                check=Oracle(row,lambda n: (_ for _ in ()).throw(EOFError()))
                try:
                    old=sample_collision(check,check_rng,"2.75",r=2)
                except EOFError:
                    old=None
            y=wald(o,rng)
            if j==0:
                assert (old is None)==(o.at_cap is not None)
                assert old is None or (old==y and check.n==o.n)
            add(tab["mix"],mix(c));add(tab["factorial"],fact(c,2.75))
            counts={CAP:c}
            for name,(budget,e) in APPROX.items():
                if budget not in counts:counts[budget]=Counter(row[:budget].tolist())
                add(tab[name],approx(counts[budget],e))
            aux["raw"]+=min(o.n,CAP)
            if o.at_cap is None:continue
            x,t=o.at_cap
            aux["timeout"]+=1
            aux["pending"]+=x is not None
            hit=x is not None and o.trial==t
            aux["pending_win"]+=hit
            for k in GRID:
                e,r=k;f=fact(c,e);w=r if x is not None else 0.
                tab[k][y]-=1
                add(tab[k],f,1-w)
                if w:tab[k][x]+=w
            # Diagnostic only: one peek at the future identifies acceptance in
            # the pending gate; no peek is used by the actual portfolio.
            tab["phase_oracle"][y]-=1
            if hit:tab["phase_oracle"][x]+=1
            else:add(tab["phase_oracle"],fact(c,2.75))
        score={}
        for k,d in tab.items():
            d={i:v/reps for i,v in d.items()}
            if isinstance(k, str) and k!="phase_oracle":
                for i,v in exact.items():d[i]=d.get(i,0)-v
            score[k]=d
        fold.append(score)
    out={}
    for k in ALL:
        a,b=(z[k] for z in fold)
        mean={i:(a.get(i,0)+b.get(i,0))/2 for i in a.keys()|b.keys()}
        proxy=Counter(mean);add(proxy,exact);add(proxy,ref,-1)
        lower=(sum(b.get(i,0) for i,v in a.items() if v>0)+sum(a.get(i,0) for i,v in b.items() if v>0))/2
        out[str(k)]=[projected(proxy),projected(mean),lower]
    return out,{k:v/(reps*2) for k,v in aux.items()}

def main():
    global CAP, APPROX, ALL
    a=argparse.ArgumentParser();a.add_argument("--input",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True)
    a.add_argument("--reps",type=int,default=128);a.add_argument("--split",choices=["dev","holdout"],required=True)
    a.add_argument("--select-from",type=Path)
    a.add_argument("--cap",type=int,choices=[256,640],default=640)
    x=a.parse_args()
    CAP=x.cap
    APPROX={k:v for k,v in APPROX.items() if v[0]<=CAP}
    ALL=GRID+list(BASELINES)+list(APPROX)
    raw=x.input.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="bc52f2f23a11156f309c8fd36b86034b7f75f89d756a6bf5a021b58b32cafa38"
    candidates=[str(k) for k in GRID]
    if x.split=="holdout":
        assert x.select_from
        dev=json.loads(x.select_from.read_text()); assert dev["split"]=="dev" and dev["cap"]==CAP
        selected=dev["selection"]; matched=dev["matched"]; tight=dev["tight"]
    rows={}
    for ident,d in sorted(json.loads(gzip.decompress(raw))["pools"].items()):
        if d["stage"]!=x.split:continue
        h=[{i:v for i,v in raw.items() if i!="__INVALID__"} for raw in d["raw"]]
        fs=[run_context(h,ident,s,x.reps) for s in [0,1]]
        scores={k:np.mean([f[0][k] for f in fs],axis=0).tolist() for k in map(str,ALL)}
        stats={k:np.mean([f[1].get(k,0) for f in fs]) for k in ("raw","timeout","pending","pending_win")}
        rows[ident]=dict(scores=scores,stats=stats)
    vec=lambda k:np.array([r["scores"][k] for r in rows.values()])
    if x.split=="dev":
        selected=min(candidates,key=lambda k:vec(k)[:,0].mean())
        matched=min((k for k,(b,_) in APPROX.items() if b==CAP),key=lambda k:vec(k)[:,0].mean())
        tight=min((k for k,(b,_) in APPROX.items() if b==256),key=lambda k:vec(k)[:,0].mean())
    rr=np.random.default_rng(6103).integers(len(rows),size=(4000,len(rows)))
    def summ(a):return np.column_stack([a.mean(axis=0),np.quantile(a[rr].mean(axis=1),[.025,.975],axis=0).T]).tolist()
    out=dict(split=x.split,cap=CAP,reps=x.reps,n=len(rows),selection=selected,matched=matched,tight=tight,metrics=["cross-half projected TV","same-law projected TV","cross-fit full-TV lower witness"],summary={k:summ(vec(k)) for k in map(str,ALL)},contrasts={str(k):summ(vec(selected)-vec(str(k))) for k in (BASE,*BASELINES,matched,tight)},stats={k:float(np.mean([r["stats"][k] for r in rows.values()])) for k in next(iter(rows.values()))["stats"]},rows=rows)
    x.out.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k not in ("rows","summary")}))

if __name__=="__main__":main()
