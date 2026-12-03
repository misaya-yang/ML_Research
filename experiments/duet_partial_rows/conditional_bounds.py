"""Guaranteed bounds on one K=2, 5%-margin row given normalized named probabilities and caps."""
import argparse
from fractions import Fraction as F
import gzip
from itertools import product
import json
from pathlib import Path

FACTOR=F(21,20)


def h(b,A,c,cp,x):
    return min(cp,A*x)-FACTOR*min(c,b*x)


def setup(row, observed, common_cap=1, individual=None):
    b,A=F(row["b"]),F(row["A"])
    sizes=int(row["vocab_size"])
    terms={int(t):(F(c),F(cp)) for t,c,cp in row["children"]}
    if (sizes<=0 or not 0<=b<=A<=1 or len(terms)!=len(row["children"]) or
            any(not 0<=t<sizes or not 0<=c<=cp<=1 for t,(c,cp) in terms.items())):
        raise ValueError("Invalid exposure coefficients or duplicate native children")
    known={int(t):F(x) for t,x in observed.items()}
    caps={int(t):F(x) for t,x in (individual or {}).items()}
    cap=F(common_cap)
    if not 0<=cap<=1 or len(known)!=len(observed) or len(caps)!=len(individual or {}):
        raise ValueError("Malformed observations or default cap")
    if known.keys() & caps.keys() or any(not 0<=t<sizes or not 0<=x<=1 for t,x in (*known.items(),*caps.items())):
        raise ValueError("Invalid native ID, probability or overriding cap")
    remainder=1-sum(known.values(),F(0))
    if remainder<0:
        raise ValueError("Named probabilities sum to more than one")
    fixed=sum((h(b,A,*terms[t],x) for t,x in known.items() if t in terms),F(0))
    def cap_for(t):
        return min(cap,caps.get(t,cap))
    free={t:(min(remainder,cap_for(t)),c,cp) for t,(c,cp) in terms.items() if t not in known}
    invisible=sizes-len(known)-len(free)
    zero_cap=cap*invisible+sum((cap_for(t)-cap for t in caps if t not in free),F(0))
    if invisible:
        free[-1]=(min(remainder,zero_cap),F(0),F(0))
    total=sum((x[0] for x in free.values()),F(0))
    if total<remainder:
        raise ValueError("Known probabilities and individual caps leave insufficient total tail capacity")
    graphs={}
    for t,(top,c,cp) in free.items():
        low=max(F(0),remainder-(total-top))
        xs={low,top}
        for num,den in ((c,b),(cp,A)):
            if den and low<num/den<top:
                xs.add(num/den)
        graphs[t]=[(x,h(b,A,c,cp,x)) for x in sorted(xs)]
    return fixed,remainder,graphs


def line_value(graph,x):
    if x==graph[-1][0]:
        return graph[-1][1]
    for (a,y),(b,z) in zip(graph,graph[1:]):
        if a<=x<=b:
            return y+(x-a)*(z-y)/(b-a)
    raise ValueError("Outside the feasible interval")


def hull_cert(fixed,remainder,graphs,sign):
    """Bound a maximum of sign*h using concave envelopes. Recover a feasible witness."""
    bound=sign*fixed
    assigned={}
    segments=[]
    for t,graph in graphs.items():
        hull=[]
        for x,y0 in graph:
            y=sign*y0
            while len(hull)>1:
                a,Y=hull[-2]; b,Z=hull[-1]
                if (Z-Y)*(x-b)>(y-Z)*(b-a):
                    break
                hull.pop()
            hull.append((x,y))
        assigned[t]=hull[0][0]
        bound+=hull[0][1]
        for (a,y),(b,z) in zip(hull,hull[1:]):
            segments.append(((z-y)/(b-a),t,b-a))
    remaining=remainder-sum(assigned.values(),F(0))
    for slope,t,length in sorted(segments,key=lambda s:-s[0]):
        take=min(remaining,length)
        bound+=take*slope
        assigned[t]+=take
        remaining-=take
        if not remaining:
            break
    if remaining:
        raise ValueError("No feasible allocation")
    achieved=fixed+sum((line_value(graphs[t],x) for t,x in assigned.items()),F(0))
    return sign*bound,achieved


def exact_vertices(fixed,remainder,graphs):
    """Exact small-row oracle; exponential in the number of exposed unresolved children."""
    if not graphs:
        return fixed,fixed
    seq=list(graphs.values())
    values=[]
    for j,g in enumerate(seq):
        others=seq[:j]+seq[j+1:]
        for picked in product(*others):
            x=remainder-sum((p[0] for p in picked),F(0))
            if g[0][0]<=x<=g[-1][0]:
                values.append(fixed+sum((p[1] for p in picked),F(0))+line_value(g,x))
    if not values:
        raise ValueError("No compatible row")
    return min(values),max(values)


def certificate(row,observation,enumerate_small=False):
    args=setup(row,observation.get("known",{}),observation.get("cap",1),observation.get("caps",{}))
    lower,lower_w=hull_cert(*args,-1)
    upper,upper_w=hull_cert(*args,1)
    ans={"lower":str(lower),"attained_near_lower":str(lower_w),"attained_near_upper":str(upper_w),
         "upper":str(upper),"lower_sharp":lower==lower_w,"upper_sharp":upper==upper_w}
    if enumerate_small:
        lo,hi=exact_vertices(*args)
        assert lower<=lo<=lower_w and upper_w<=hi<=upper
        ans["exact"]=[str(lo),str(hi)]
    return ans


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rows",type=Path);ap.add_argument("observation",type=Path)
    ap.add_argument("--enumerate-small",action="store_true",help="enumerate polytope vertices; small examples only")
    a=ap.parse_args()
    obs=json.loads(a.observation.read_text(),parse_float=F)
    with gzip.open(a.rows,"rt") as src:
        for line in src:
            row=json.loads(line)
            if (row["target"],row["doc"],row["u"])==(obs["target"],obs["doc"],obs["u"]):
                print(json.dumps(certificate(row,obs,a.enumerate_small),indent=2));return
    raise ValueError("The requested native history is absent from the extracted file")


if __name__=="__main__":
    main()
