"""Pair-specific endpoint construction, prospective rankings and exact strict reversals."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import ceil, sqrt

import numpy as np

METHODS=("heldout_increment","pooled_margin","pooled_standardized","validation_margin","validation_standardized","discovery_margin","consensus_margin")


def exact_means(panel):
    """Interpret every published float as the exact binary64 value stored in the archive."""
    ans=[]
    for y in panel:
        arr=np.asarray(y)
        if arr.ndim!=2 or len(arr)==0 or not np.all(np.isfinite(arr)&(arr>=0)&(arr<=1)):
            raise ValueError("Invalid score panel")
        ans.append([sum((Fraction.from_float(float(v))*n for v,n in Counter(col).items()),Fraction())/len(arr)
                    for col in arr.T])
    return ans


def best_weights(gaps):
    n=len(gaps)
    slots=[Fraction(1,2*n)]*(n//2)+([Fraction(1,n)] if n%2 else [])+[Fraction(3,2*n)]*(n//2)
    order=sorted(range(n),key=lambda k:gaps[k])
    weights=[None]*n
    i=0
    while i<n:
        j=i+1
        while j<n and gaps[order[i]]==gaps[order[j]]:j+=1
        w=sum(slots[i:j],Fraction())/(j-i)
        for k in order[i:j]:weights[k]=w
        i=j
    return weights


def centered_min(direction, uniform, weighted, se0=1.0, se1=1.0):
    return min(-direction*uniform/se0,direction*weighted/se1)


def paired_variances(A,B):
    out=[]
    for a,b in zip(A,B,strict=True):
        y=np.vstack((a,b)).astype(float)
        yc=y-y.mean(axis=0)
        diag=(yc*yc).sum(axis=0)
        centered=np.maximum(diag[:,None]+diag[None,:]-2*(yc.T@yc),0)
        out.append((centered+1)/len(y))
    return np.stack(out)


def dot(x,y):
    return sum((a*b for a,b in zip(x,y,strict=True)),Fraction())


def stable_rank(score):
    return round(float(score),12)


def forecasts(A,B,h_sizes,models,tasks,rate,min_calls):
    sizes=np.asarray(h_sizes)
    if (sizes.ndim!=1 or len(sizes)!=len(tasks) or sizes.dtype.kind not in "iu"
            or not len(tasks) or np.any(sizes<=0)):
        raise ValueError("Holdout sizes must be positive integers on the frozen task axis")
    if (len(A)!=len(tasks) or len(B)!=len(tasks)
            or any(np.asarray(y).ndim!=2 or len(y)==0 or np.asarray(y).shape[1]!=len(models) for y in [*A,*B])):
        raise ValueError("Discovery matrices must align with the complete task and model axes")
    a,b=exact_means(A),exact_means(B)
    na=np.array([len(y) for y in A]);nb=np.array([len(y) for y in B])
    h=np.asarray(h_sizes,dtype=float)
    n_tasks=len(tasks)
    if len(models)!=len(set(models)) or models!=sorted(models) or len(set(tasks))!=n_tasks:
        raise ValueError("Freeze an ordered, unique roster and task axis")
    u=Fraction(1,n_tasks)
    vf=paired_variances(A,B)
    rows=[]
    for left,right in combinations(range(len(models)),2):
        aa=[r[left]-r[right] for r in a];bb=[r[left]-r[right] for r in b]
        pool=[(int(na[k])*aa[k]+int(nb[k])*bb[k])/int(na[k]+nb[k]) for k in range(n_tasks)]
        hi=best_weights(aa)
        var=vf[:,left,right]
        va0=float(np.sum(float(u)**2*var*(1/(na+nb)+1/h)))
        vb0=float(np.sum(float(u)**2*var*(1/nb+1/h)))
        U0=u*sum(pool);UA=u*sum(aa);UB=u*sum(bb)
        for s in (1,-1):
            wt=hi if s==1 else [2*u-x for x in hi]
            w=np.asarray(wt,dtype=float)
            coef_a=float(u)*na/(na+nb)
            var_w=float(np.sum(var*(coef_a**2/na+(w-coef_a)**2/nb+w**2/h)))
            var_b=float(np.sum(var*w**2*(1/nb+1/h)))
            var_p=float(np.sum(var*w**2*(1/(na+nb)+1/h)))
            wa,wb,wp=dot(wt,aa),dot(wt,bb),dot(wt,pool)
            w_cross=U0+wb-UB
            m_a=centered_min(s,UA,wa);m_b=centered_min(s,UB,wb)
            scores={
                "heldout_increment":centered_min(s,float(U0),float(w_cross),sqrt(va0),sqrt(var_w)),
                "pooled_margin":centered_min(s,U0,wp),
                "pooled_standardized":centered_min(s,float(U0),float(wp),sqrt(va0),sqrt(var_p)),
                "validation_margin":m_b,
                "validation_standardized":centered_min(s,float(UB),float(wb),sqrt(vb0),sqrt(var_b)),
                "discovery_margin":m_a,"consensus_margin":min(m_a,m_b),
            }
            rows.append(dict(left=left,right=right,direction=s,weights=[str(x) for x in wt],
                scores={name:stable_rank(value) for name,value in scores.items()},
                uniform_estimate=float(U0), weighted_estimate=float(w_cross)))
    n=len(rows)//2
    k=max(min_calls,ceil(n*rate))
    if k>n:raise ValueError("Alert budget exceeds the model-pair universe")
    selected={}
    for method in METHODS:
        order=sorted(range(len(rows)),key=lambda i:(-rows[i]["scores"][method],rows[i]["left"],rows[i]["right"],-rows[i]["direction"]))
        used=set();indices=[]
        for i in order:
            pair=(rows[i]["left"],rows[i]["right"])
            if pair in used:continue
            used.add(pair);indices.append(i)
            if len(indices)==k:break
        selected[method]=indices
    return dict(models=models,tasks=tasks,task_weights_unit="exact rational probability",rows=rows,selected=selected,
                pairs=n,directed_endpoints=len(rows),alert_budget=k,discovery_sizes=na.tolist(),validation_sizes=nb.tolist(),
                planned_holdout_sizes=[int(n) for n in h_sizes])


def truths(H,frozen):
    if (len(H)!=len(frozen["tasks"]) or
            any(np.asarray(y).ndim!=2 or np.asarray(y).shape[1]!=len(frozen["models"]) for y in H)):
        raise ValueError("Truth matrices must align with frozen task and model axes")
    m=exact_means(H);T=len(m)
    out=[]
    for x in frozen["rows"]:
        a,b,s=x["left"],x["right"],x["direction"]
        gaps=[r[a]-r[b] for r in m]
        ug=sum(gaps,Fraction())/T
        wg=dot([Fraction(v) for v in x["weights"]],gaps)
        out.append(dict(truth=bool(s*ug<0 and s*wg>0),uniform_gap=float(ug),
                        weighted_gap=float(wg),uniform_tied=ug==0,weighted_tied=wg==0))
    return out


def confusion(y,selected):
    y=np.asarray(y,dtype=bool);selected=np.asarray(selected,dtype=int)
    positives=int(y.sum());k=len(selected);tp=int(y[selected].sum())
    return dict(tp=tp,fp=k-tp,fn=positives-tp,tn=len(y)-k-positives+tp,actual_positives=positives,
                calls=k,precision=tp/k if k else None,recall=tp/positives if positives else None)
