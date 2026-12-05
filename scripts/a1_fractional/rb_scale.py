"""Known synthetic law only: marginalize factory/restarts without assuming an exact cost oracle."""
from fractional_power import cftp,collision
from sweep import Dust,moment
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from random import Random
from statistics import mean
from math import log
from pathlib import Path
import json
M=[1024,2048,4096,8192,16384,32768,65536]
A=[2.25,2.5,2.75]
Q=192
def runs(m):
    a=Dust(m,42123134+m); c=Dust(m,7534731+m)
    rows=[]
    for i in range(Q):
        pre=a.calls; cftp(a,2); T=a.calls-pre
        n=collision(c,2)[2]
        b=1/(2+max(Counter(c.draw_batch(n-1)).values(),default=0))
        rows.append((T,n,b))
    return m,rows
def means(m,raw,a):
    p=(2/m,1/m,(1-3/m)/m**6); w=(p[0]**2,p[1]**2,p[2]*(1-3/m))
    z2=sum(w); beta=a-2; za=moment(m,a); R=moment(m,a-1)/za
    d=mean(T for T,_,_ in raw)
    f=mean(b*n*sum(ww/z2*((1+1/(n*u))**(1-beta)+(n*u)**beta) for ww,u in zip(w,p)) for _,n,b in raw)
    Rg=(d+2*mean(n for _,n,_ in raw)+f)/(za/z2*mean(b*n**beta for _,n,b in raw))
    return d*z2/za+R,Rg
def study(rows):
    def fit(x,y):
        xx=mean(x); yy=mean(y)
        return sum((i-xx)*(j-yy) for i,j in zip(x,y))/sum((i-xx)**2 for i in x)
    def bstats(m,raw,a):
        p=(2/m,1/m,(1-3/m)/m**6); w=(p[0]**2,p[1]**2,p[2]*(1-3/m))
        z=sum(w); beta=a-2; za=moment(m,a); R=moment(m,a-1)/za
        return [(T,n,b*n**beta,b*n*sum(ww/z*((1+1/(n*u))**(1-beta)+(n*u)**beta) for ww,u in zip(w,p))) for T,n,b in raw],z/za,R
    def ratios(S,fac,R):
        T,n,b,f=map(mean,zip(*S)); A=T*fac+R; C=(T+2*n+f)*fac/b
        return A,C
    rng=Random(673429302); result=[]
    for a in A:
       models=[bstats(m,row,a) for m,row in rows]
       obs=[ratios(*z) for z in models]; x=[log(m) for m,_ in rows]
       boot=[]
       for _ in range(3000):
           ts=[ratios(rng.choices(S,k=len(S)),fac,R) for S,fac,R in models]
           boot.append(fit(x,[log(p/q) for p,q in ts]))
       boot.sort(); result.append(dict(alpha=a,slope=fit(x,[log(p/q) for p,q in obs]),CI=[boot[75],boot[-76]],
          points=[dict(m=m,old=p,calibrated=q,ratio=p/q) for (m,_),(p,q) in zip(rows,obs)]))
    return result
if __name__=='__main__':
    raw=Path('evidence/rb_raw.json')
    if not raw.exists():
        with ProcessPoolExecutor(max_workers=4) as e: d=list(e.map(runs,M))
        raw.write_text(json.dumps(d)+'\n')
    else: d=json.loads(raw.read_text())
    result=study(d); Path('evidence/rb_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print([(x['alpha'],x['slope'],x['CI'],x['points'][-1]['ratio']) for x in result])
