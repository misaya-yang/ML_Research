#!/usr/bin/env python3
"""CPU-only CALM frontier diagnostic. Never starts inference or mutates inputs."""
import argparse, gzip, hashlib, json, math
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.optimize import linprog
from scipy.stats import rankdata

ALPHA = 2.75
ORDERS = tuple(range(1, 13)) + (24, 48, np.inf)
PRIMARY = ("wald_64", "factorial_640")
INVALID = "__INVALID__"
MISSING = "__NO_SAMPLE__"


def tv(a, b):
    return float(np.abs(a-b).sum()/2)


def norm(a):
    s = a.sum()
    return a/s if s else a


def escort(p, r):
    if math.isinf(r):
        return norm((p == p.max()).astype(float)) if p.max() else p
    return norm(p**r)


def project(v, ix):
    x = v[ix]
    return np.r_[x, max(0., v.sum()-x.sum())]


def fit_two(a, b, t):
    d = b-a
    ok = np.abs(d)>1e-20
    if not ok.any():
        return 0.
    z = (t-a)[ok]/d[ok]
    w = np.abs(d[ok])
    ix = np.argsort(z)
    return float(np.clip(z[ix[np.searchsorted(np.cumsum(w[ix]), w.sum()/2)]],0,1))


def fit_hull(cols, t, ix):
    X = np.stack([project(v,ix) for v in cols],axis=1)
    y = project(t,ix)
    k,d = X.shape[1],len(y)
    A = np.block([[X,-np.eye(d)],[-X,-np.eye(d)]])
    fit = linprog(np.r_[np.zeros(k),np.ones(d)/2], A_ub=A, b_ub=np.r_[y,-y],
                  A_eq=[np.r_[np.ones(k),np.zeros(d)]], b_eq=[1.],method="highs")
    if not fit.success:
        raise ValueError(fit.message)
    return fit.x[:k] @ np.stack(cols)


def exact_arm(trials, arm, labels):
    rows=[r for r in trials if r["arm"]==arm]
    if len(rows)!=96:
        raise ValueError((arm,len(rows)))
    c=Counter(r["out"] if r["status"]=="complete" and r["out"] is not None else MISSING for r in rows)
    return norm(np.array([c[x] for x in labels],float)), float(np.mean([r["physical"] for r in rows]))


def read_inputs(root):
    seen=set()
    with ZipFile(root/"word_frontier_holdout_meta.zip") as z:
        manifest=json.loads(z.read("holdout/manifest.json"))
    expected={r[0] for r in manifest["items"]}
    for path in sorted(root.glob("word_frontier_holdout_part*.zip")):
        with ZipFile(path) as z:
            for n in sorted(x for x in z.namelist() if x.endswith(".json.gz")):
                data=z.read(n)
                raw=gzip.decompress(data)
                receipt=z.read(n.removesuffix(".gz")+".sha256").decode()
                digest=hashlib.sha256(raw).hexdigest()
                if digest not in receipt and hashlib.sha256(data).hexdigest() not in receipt:
                    raise ValueError(("checksum",n))
                row=json.loads(raw)
                if row["id"] in seen or row["id"] not in expected:
                    raise ValueError(("unexpected row",row["id"]))
                seen.add(row["id"])
                if any(sum(h.values())!=manifest["per_reference_half_raw"] for h in row["reference_word_counts"]):
                    raise ValueError(("reference count",n))
                yield row, digest
    if seen!=expected:
        raise ValueError(("missing",expected-seen))


def replay(count, rng, invalid, miss, budget=640, reps=128):
    # Sampling with replacement from reference half A; no fresh calls. All arms
    # see the same 640 physical draws, including failed word extractions.
    C=rng.multinomial(budget,norm(count),size=reps)
    C[:,invalid]=0
    n=C.sum(axis=1)
    fallback=np.eye(1,C.shape[1],miss)[0]
    def rows(v):
        s=v.sum(axis=1, keepdims=True)
        return np.divide(v,s,out=np.broadcast_to(fallback,v.shape).copy(),where=s>0)
    emp=rows(C**ALPHA)
    power2=C*np.maximum(C-1,0)
    power3=power2*np.maximum(C-2,0)
    # Treat each component as a plug-in factorial law, not as exact integer powering.
    p2=rows(power2)
    p3=rows(power3)
    mix=.25*p2+.75*p3
    # Use disjoint pilot within the same 640 to find a head; estimate on the rest.
    # Hypergeometric split is equivalent to a random 160-draw prefix of the count sample.
    heads=[]
    for c, val in zip(C,n):
        # Reinsert invalid positions to preserve the physical pilot cost.
        a=c.copy()
        a[invalid]=budget-val
        pilot=rng.multivariate_hypergeometric(a,160)
        est=a-pilot
        pilot[invalid]=est[invalid]=0
        h=np.argsort(-pilot,kind="stable")[:16]
        h=h[pilot[h]>1]
        head=np.zeros(len(c))
        head[h]=est[h]**ALPHA
        tail=est.copy()
        tail[h]=0
        t2=tail*np.maximum(tail-1,0)
        t3=t2*np.maximum(tail-2,0)
        # Local moment interpolation, with matching finite-sample factorial denominators.
        m=est.sum()
        M2=t2.sum()/max(m*(m-1),1)
        M3=t3.sum()/max(m*(m-1)*(m-2),1)
        if M2>0 and M3>0:
            tail_mass=(M2**.25*M3**.75)*m**ALPHA
            t=.25*norm(t2)+.75*norm(t3)
        else:
            tail_mass=(tail**ALPHA).sum()
            t=norm(tail**ALPHA)
        law=head+tail_mass*t
        heads.append(norm(law) if law.sum() else fallback)
    return {"replay_emp640":emp.mean(axis=0),"replay_integer_mix640":mix.mean(axis=0),
            "replay_head_tail640":np.mean(heads,axis=0)}


def analyze(row,digest,rng):
    labels=sorted(set().union(*[set(x) for x in row["reference_word_counts"]],{INVALID,MISSING},
                              {str(r["out"]) for r in row["trials"] if r["out"] is not None}))
    invalid,miss=labels.index(INVALID),labels.index(MISSING)
    arms={a:exact_arm(row["trials"],a,labels) for a in PRIMARY}
    ca,cb=[np.array([h.get(x,0) for x in labels],int) for h in row["reference_word_counts"]]
    folds=[]
    for src, ref in [(ca,cb),(cb,ca)]:
        p, b=src.astype(float),ref.astype(float)
        p[invalid]=b[invalid]=0
        p,b=norm(p),norm(b)
        target,q_ref=escort(p,ALPHA),escort(b,ALPHA)
        ix=np.argsort(-p,kind="stable")[:64]
        h=ix[:16]
        cols=[escort(p,r) for r in ORDERS]
        pred=fit_hull(cols,target,ix)
        w=fit_two(cols[1],cols[2],target)
        two=(1-w)*cols[1]+w*cols[2]
        tail=p.copy(); tail[h]=0
        q_tail=escort(tail,ALPHA)
        tilde=fit_hull([escort(tail,r) for r in ORDERS],q_tail,ix)
        ht=tilde*(1-target[h].sum()); ht[h]=target[h]
        fit_2=fit_hull(cols[:2],target,ix);fit_3=fit_hull(cols[:3],target,ix)
        rp=replay(src,rng,invalid,miss)
        # The true hardware arm output frequencies are at just 96 replicates.
        # Recompute differences using the exact frozen metric and include failure.
        floor=tv(target,q_ref)
        m={"floor":floor,"floor_top64":tv(project(target,ix),project(q_ref,ix)),
           "oracle_hull_plugin_top64":tv(project(pred,ix),project(target,ix)),
           "oracle_hull_top2_order_top64":tv(project(fit_2,ix),project(target,ix)),
           "oracle_hull_top3_order_top64":tv(project(fit_3,ix),project(target,ix)),
           "oracle_hull_cross_top64":tv(project(pred,ix),project(q_ref,ix)),
           "oracle_head_tail_cross_top64":tv(project(ht,ix),project(q_ref,ix)),
           "oracle_integer23_plugin":tv(two,target),"oracle_integer23_cross":tv(two,q_ref),
           "target_tail_mass":float(1-target[h].sum()),"fit_integer3_weight":w}
        for a,(v,cost) in arms.items():
            m[a+"_tv"]=tv(v,q_ref);m[a+"_physical"]=cost
        m["wald_gain_tv"]=m["factorial_640_tv"]-m["wald_64_tv"]
        for a,v in rp.items():
            m[a+"_tv"]=tv(v,q_ref)
            empirical=rng.multinomial(96,norm(v),size=256)/96
            m[a+"_tv_n96"]=float(np.abs(empirical-q_ref).sum(axis=1).mean()/2)
        folds.append(m)
    mean={k:(folds[0][k]+folds[1][k])/2 for k in folds[0]}
    mean["both_hull_over_003_and_floor"]=all(f["oracle_hull_plugin_top64"]>.03 and
                                              f["oracle_hull_plugin_top64"]>f["floor_top64"] for f in folds)
    mean["both_two_over_003_and_floor"]=all(f["oracle_integer23_plugin"]>.03 and
                                             f["oracle_integer23_plugin"]>f["floor"] for f in folds)
    return {"id":row["id"],"sha256":digest,"mean":mean,"folds":folds}


def summarize(rows):
    n=len(rows)
    rng=np.random.default_rng(8016675)
    ix=rng.integers(0,n,(4999,n))
    keys=rows[0]["mean"].keys()
    x={k:np.array([r["mean"][k] for r in rows],dtype=float) for k in keys}
    def stats(v):
        return {"mean":float(v.mean()),"median":float(np.median(v)),
                "ci95_mean":np.quantile(v[ix].mean(axis=1),[.025,.975]).tolist()}
    s={k:stats(v) for k,v in x.items()}
    for a,b in (("replay_head_tail640_tv","replay_integer_mix640_tv"),
                ("replay_head_tail640_tv","replay_emp640_tv"),
                ("oracle_hull_cross_top64","oracle_head_tail_cross_top64")):
        s[a+" minus "+b]=stats(x[a]-x[b])
    for a in ("oracle_hull_plugin_top64","oracle_integer23_plugin"):
        u=rankdata(x[a][ix],axis=1);v=rankdata(x["wald_gain_tv"][ix],axis=1)
        def rho(u,v):
            u=u-u.mean(axis=-1,keepdims=True);v=v-v.mean(axis=-1,keepdims=True)
            return (u*v).sum(axis=-1)/np.sqrt((u*u).sum(axis=-1)*(v*v).sum(axis=-1))
        s[a+" predicts wald_gain_tv"]={"rho":float(rho(rankdata(x[a]),rankdata(x["wald_gain_tv"]))),
                                       "ci95":np.nanquantile(rho(u,v),[.025,.975]).tolist()}
    return s


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("inputs",type=Path);arg.add_argument("out",type=Path)
    arg.add_argument("--limit",type=int,default=0)
    args=arg.parse_args()
    assert tv(np.array([.3,.7]),np.array([.6,.4]))>.299
    rows=[]
    for i,(row,digest) in enumerate(read_inputs(args.inputs)):
        rows.append(analyze(row,digest,np.random.default_rng(11235+i)))
        if args.limit==len(rows):
            break
    report={"n":len(rows),"orders":[str(r) for r in ORDERS],"summary":summarize(rows),"rows":rows}
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"n":len(rows),"summary":report["summary"]},indent=2))

if __name__=="__main__":
    main()
