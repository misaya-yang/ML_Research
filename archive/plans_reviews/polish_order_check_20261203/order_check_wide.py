import math, numpy as np
from order_check import ratio
def env(alpha, r):
    rows=[]
    for a in np.logspace(-11, -0.1, 70):
        for logN in np.linspace(1, 24, 70):
            N=10**logN; rest=1-a
            R,q=ratio(alpha,r,[a,rest/N],[1,N]); rows.append((R,q))
    rows=np.array(rows); bins=np.logspace(2,10,17); xs=[];ys=[]
    for lo,hi in zip(bins[:-1],bins[1:]):
        s=(rows[:,0]>=lo)&(rows[:,0]<hi)
        if s.sum(): i=np.argmax(rows[s,1]); xs.append(rows[s,0][i]); ys.append(rows[s,1][i])
    lx,ly=np.log10(xs),np.log10(ys)
    loc=np.diff(ly)/np.diff(lx)
    return lx,ly,loc
for alpha,r in [(3.5,2),(3.75,2),(4.25,2),(4.25,3)]:
    k=math.floor(alpha);b=alpha-k;eta=b*(alpha-1-r)/(r*(alpha-2))
    lx,ly,loc=env(alpha,r)
    print(alpha,r,'pred eta',round(eta,4),'last-4 local slopes',np.round(loc[-4:],3),'fit last half',round(np.polyfit(lx[len(lx)//2:],ly[len(ly)//2:],1)[0],4))
