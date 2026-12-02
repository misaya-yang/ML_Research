"""Small independent checks of error-correlation, sharp calibration bounds and query routing."""
from fractions import Fraction as F
from itertools import combinations, product
import json

from scipy.optimize import linprog


def weighted(pi, x):
    return sum(w*v for w,v in zip(pi,x))


def four_values(pi, ls, us, lw, uw, a, q):
    return (weighted(pi,map(max,ls,lw)), a+weighted(pi,[max(0,x-y) for x,y in zip(lw,us)]),
            q+weighted(pi,[max(0,x-y) for x,y in zip(ls,uw)]), a+q-weighted(pi,map(min,us,uw)))


def two_layer_exact(pi, ls, us, lw, uw, a, q):
    """Independent vertex enumeration after eliminating the second layer; no filling formula."""
    t,v=pi
    sl,sh=max(ls[0],(a-v*us[1])/t),min(us[0],(a-v*ls[1])/t)
    wl,wh=max(lw[0],(q-v*uw[1])/t),min(uw[0],(q-v*lw[1])/t)
    assert sl<=sh and wl<=wh
    points=set(product((sl,sh),(wl,wh)))
    for offset in (F(0),(a-q)/t):
        points.update((s,s-offset) for s in (sl,sh) if wl<=s-offset<=wh)
        points.update((w+offset,w) for w in (wl,wh) if sl<=w+offset<=sh)
    return min(t*max(s,w)+v*max((a-t*s)/v,(q-t*w)/v) for s,w in points)


def raw_bayes_lp(pi, lows, highs, means):
    """Minimize the *full jointly observed*, known-law classifier's accuracy over raw joint masses."""
    m=len(means)
    votes=list(product((0,1),repeat=m))
    atoms=[(b,h,v) for b in range(len(pi)) for h in (0,1) for v in votes]
    reports=[(b,v) for b in range(len(pi)) for v in votes]
    dim=len(atoms)+len(reports)
    obs_idx={x:i+len(atoms) for i,x in enumerate(reports)}
    objective=[0]*len(atoms)+[1]*len(reports)
    eq,eb,ub,lim=[],[],[],[]
    def row(f):
        return [f(b,h,v) for b,h,v in atoms]+[0]*len(reports)
    for b,mass in enumerate(pi):
        for h in (0,1):
            eq.append(row(lambda b1,h1,v:int((b1,h1)==(b,h))));eb.append(float(mass/2))
        for j in range(m):
            r=row(lambda b1,h,v:int(b1==b and v[j]==h))
            ub+=[r,[-x for x in r]]
            lim+=[float(mass*highs[j][b]),-float(mass*lows[j][b])]
    for j,mu in enumerate(means):
        eq.append(row(lambda b,h,v:int(v[j]==h)));eb.append(float(mu))
    for j,(b,h,v) in enumerate(atoms):
        r=[0]*dim;r[j]=1;r[obs_idx[b,v]]=-1;ub.append(r);lim.append(0)
    sol=linprog(objective,A_eq=eq,b_eq=eb,A_ub=ub,b_ub=lim,bounds=(0,None),method="highs")
    assert sol.success,sol.message
    return sol.fun


def source_vertices(prices):
    """Extrema of a source's incident accuracies with weighted mean exactly 3/4."""
    n=len(prices)
    if not n:
        return [()]
    target=sum(prices)*F(3,4)
    vs=set()
    for free in range(n):
        for ends in product((F(1,2),F(1)),repeat=n-1):
            vals=list(ends);vals.insert(free,F(0))
            v=(target-weighted(prices,vals))/prices[free]
            if F(1,2)<=v<=1:
                vals[free]=v;vs.add(tuple(vals))
    return vs


def graph_check(n, edges, masses):
    mass=[F(v,sum(masses)) for v in masses]
    incident=[[i for i,e in enumerate(edges) if j in e] for j in range(n)]
    mins=[]
    for inc in incident:
        weights=[mass[i] for i in inc]
        vertices=source_vertices(weights)
        mins.append({bits:min(sum(weights[k]*v[k] for k,bit in enumerate(bits) if bit)
                              for v in vertices) for bits in product((0,1),repeat=len(inc))})
    best=F(0)
    for picks in product((0,1),repeat=len(edges)):
        chosen=[e[p] for e,p in zip(edges,picks)]
        worst=sum(mins[j][tuple(int(chosen[e]==j) for e in inc)] for j,inc in enumerate(incident))
        best=max(best,worst)
    cut=max(sum(mass[e] for e,(i,j) in enumerate(edges) if sides[i]!=sides[j])
            for sides in product((0,1),repeat=n))
    assert best==F(1,2)+cut/4
    return {"vertices":n,"edges":len(edges),"max_cut_weight":str(cut),"deterministic":str(best),
            "randomized":str(F(3,4))}


def main():
    half=F(1,2); equal=(half,half)
    one=[]
    for eta in map(F,("0","0.05","0.10","0.15","0.20","0.30")):
        s=[F(3,5),F(19,20)];q=F(4,5)
        lo=[max(half,q-eta)]*2;hi=[min(1,q+eta)]*2
        vals=four_values(equal,s,s,lo,hi,weighted(equal,s),q)
        actual=two_layer_exact(equal,s,s,lo,hi,weighted(equal,s),q)
        assert actual==max(vals)==max(q,F(7,8)-eta/2)
        assert abs(raw_bayes_lp(equal,[s,lo],[s,hi],[weighted(equal,s),q])-float(actual))<1e-9
        one.append([str(eta), str(actual)])
    specs=[
        ("both_lower",[.9,.5],[1,1],[.5,.9],[1,1],.7,.7),
        ("self_global",[.5,.5],[.65,1],[.8,.5],[1,.9],.8,.7),
        ("external_global",[.8,.5],[1,.9],[.5,.5],[.65,1],.7,.8),
        ("both_upper",[.5,.5],[1,.6],[.5,.5],[.6,1],.775,.775)]
    four=[]
    for i,(name,ls,us,lw,uw,a,q) in enumerate(specs):
        ls,us,lw,uw=[[F(str(y)) for y in x] for x in (ls,us,lw,uw)]
        a,q=F(str(a)),F(str(q))
        vals=four_values(equal,ls,us,lw,uw,a,q)
        exact=two_layer_exact(equal,ls,us,lw,uw,a,q)
        assert vals[i]==exact==max(vals) and vals.count(exact)==1
        raw=raw_bayes_lp(equal,[ls,lw],[us,uw],[a,q])
        assert abs(raw-float(exact))<1e-9
        four.append({"case":name,"four_terms":list(map(str,vals)),"independent_exact":str(exact),"raw_lp":raw})
    graph_cases=[]
    for n,edges,mass in [
        (3,[(0,1),(1,2),(2,0)],[1,1,1]),(3,[(0,1),(1,2),(2,0)],[1,2,4]),
        (4,[(0,1),(1,2),(2,3),(3,0)],[1]*4),
        (5,[(i,(i+1)%5) for i in range(5)],[1]*5),
        (4,list(combinations(range(4),2)),[1]*6),(5,list(combinations(range(5),2)),[1]*10)]:
        graph_cases.append(graph_check(n,edges,mass))
    tri=[(0,1),(1,2),(2,0)]
    lows=[[half]*3 for _ in range(3)]
    highs=[[F(1) if j in e else half for e in tri] for j in range(3)]
    tri_raw=raw_bayes_lp([F(1,3)]*3,lows,highs,[F(2,3)]*3)
    assert abs(tri_raw-.75)<1e-9
    print(json.dumps({"single_source_known_eta":one,"four_distinct_optimal_routes":four,
                      "graph_endpoint_enumerations":graph_cases,"triangle_all_signals_raw_bayes_lp":tri_raw},
                     indent=2))


if __name__=="__main__":
    main()
