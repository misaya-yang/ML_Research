"""Audit decision utility on archived, scored candidate streams. CPU, stdlib only."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import exp, log, sqrt, fsum
from pathlib import Path
import random
import statistics

ALPHA = 2.75
SEED = "decision-audit-v1-20261203"

def digest(s):
    return sha256(s.encode()).hexdigest()

def dump(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + ".tmp")
    t.write_text(json.dumps(d, indent=2, sort_keys=True, allow_nan=False) + "\n")
    t.replace(p)

def read(path, n, k):
    raw=path.read_bytes()
    by_id=defaultdict(dict)
    for line in raw.splitlines():
        d=json.loads(line)
        key=d["pid"]
        i=d["sample_idx"]
        if i in by_id[key]:
            raise ValueError(f"duplicate draw: {key}:{i}")
        grade=int(d["correct"])
        label=d["extracted_answer"]
        if label is None and grade:
            raise ValueError(f"invalid draw counted correct: {key}:{i}")
        by_id[key][i]=(label, grade, int(d["n_tokens"]), str(d["finish_reason"]))
    if len(by_id)!=n or any(set(g)!=set(range(k)) for g in by_id.values()):
        raise ValueError(f"bad bank shape {path}: {len(by_id)} IDs")
    return {q:[g[i] for i in range(k)] for q,g in by_id.items()},sha256(raw).hexdigest()

def split_of(q):
    # Question (not completion) is split unit; qid contains benchmark identity.
    return "dev" if int(digest(f"{SEED}:split:{q}"),16)%5<3 else "holdout"

def vote(rows):
    c=Counter(x[0] for x in rows if x[0] is not None)
    best=max(c, key=lambda x:(c[x],-int(digest(str(x)),16)),default=None)
    # Same mined label with conflicting grades breaks a label-level endpoint.
    g=defaultdict(set)
    for label, grade, _, _ in rows:
        if label is not None:
            g[label].add(grade)
    if any(len(a)!=1 for a in g.values()):
        raise ValueError("conflicting grades within one extracted label")
    grade={k:next(iter(a)) for k,a in g.items()}
    return c,best,grade

def policy_metrics(rows):
    n=len(rows)
    c,best,grade=vote(rows)
    vals=sorted(c.values(),reverse=True)
    t1=(vals[0] if vals else 0)/n
    t2=(vals[1] if len(vals)>1 else 0)/n
    t3=(vals[2] if len(vals)>2 else 0)/n
    null=n-sum(vals)
    entropy=-fsum((v/n)*log(v/n) for v in [*vals,*([1]*null)])
    correct=int(grade.get(best,0))
    # An invalid originally incapable of delivering is not a single voteable mode;
    # retain each charged invalid as a separate never-correct marker.
    powers={}
    for a in (1.0,2.0,ALPHA,4.0,8.0):
        z=fsum(v**a for v in vals)+null
        powers[str(a)]={"correct":fsum(c[k]**a*grade[k] for k in c)/z,
                       "mode":c[best]**a/z if best is not None else 0.,
                       "failure":null/z}
    sub1,b1,_=vote(rows[:max(1,n//2)])
    sub2,b2,_=vote(rows[max(1,n//2):])
    tok=[r[2] for r in rows]
    lo=0 if not tok else min(tok)
    hi=0 if not tok else max(tok)
    # No reference, correctness, future label or answer identity enters features.
    fbase=[t1,t1-t2,t2-t3,entropy,null/n,sum(v==1 for v in vals)/n,len(vals)/n,
           sum(r[3]!="stop" for r in rows)/n,log(1+sum(tok)/n), log(1+hi-lo), float(b1!=b2)]
    faug=fbase+[powers[str(ALPHA)]["mode"],
               fsum((c[k]/n)**2 for k in c),log(1+(vals[0] if vals else 0))-log(1+(vals[1] if len(vals)>1 else 0))]
    return dict(correct=correct, delivered=best is not None, label=best,
                support=len(vals), top1=t1, margin=t1-t2, entropy=entropy,
                count_features=fbase, augmented_features=faug, power=powers,
                oracle=int(any(grade.values())), tokens=sum(tok))

def learn(x,y):
    """Bounded L2 logistic reg, deterministic, no test-derived scaler/threshold."""
    m=len(x)
    cols=list(zip(*x))
    mu=[sum(c)/m for c in cols]
    sd=[max(1e-6,sqrt(sum((v-a)**2 for v in c)/m)) for c,a in zip(cols,mu)]
    pack=lambda r:[1.,*(max(-10.,min(10.,(v-a)/b)) for v,a,b in zip(r,mu,sd))]
    sigmoid=lambda u:1/(1+exp(-max(-40.,min(40.,u))))
    fit=list(map(pack,x))
    w=[0.]*(len(cols)+1)
    for _ in range(300):
        grad=[0.]*(len(w))
        for row,a in zip(fit,y):
            e=sigmoid(sum(b*v for b,v in zip(w,row)))-a
            for j,v in enumerate(row):
                grad[j]+=e*v
        for j in range(len(w)):
            w[j]-=.15*(grad[j]/m+(.05*w[j] if j else 0.))
    return lambda r: sigmoid(sum(b*v for b,v in zip(w,pack(r))))

def upper_scores(qs, score, qid=None):
    if qid is None:
        qid=lambda q:q
    return sorted(qs,key=lambda q:(-score(q),digest(f"{SEED}:ties:{qid(q)}")))

def mean(xs):
    xs=list(xs)
    return None if not xs else fsum(xs)/len(xs)

def paired_ci(values, seed, reps=3000):
    rr=random.Random(digest(f"{SEED}:bootstrap:{seed}"))
    n=len(values)
    xs=sorted(mean(rr.choices(values,k=n)) for _ in range(reps))
    return [xs[int(.025*reps)],xs[int(.975*reps)]]

def report_risk(train,test,data):
    # Standalone 7B label chosen by vote, no changing labels between slates.
    v=lambda q:data[q]
    probs=[]
    for feature_key in ["count_features","augmented_features"]:
        probs.append(learn([v(q)[feature_key] for q in train],[v(q)["correct"] for q in train]))
    fs={"top1":lambda q:v(q)["top1"],
        "margin":lambda q:v(q)["margin"],
        "neg_entropy":lambda q:-v(q)["entropy"],
        "power2p75":lambda q:v(q)["power"][str(ALPHA)]["mode"],
        "learn_counts":lambda q:probs[0](v(q)["count_features"]),
        "learn_counts_power":lambda q:probs[1](v(q)["augmented_features"])}
    report={}
    for name,f in fs.items():
        ranking=upper_scores(test,f)
        ys=[int(not v(q)["correct"]) for q in ranking]
        cum=0
        summ=0
        for k,y in enumerate(ys,1):
            cum+=y
            summ+=cum/k
        report[name]={"aurc":summ/len(ys)}
        for cov in [.25,.5,.75,1.]:
            k=max(1,round(cov*len(test)))
            keep=ranking[:k]
            rec=report[name].setdefault("coverage",{})
            rec[str(cov)]={"n":len(keep),"risk":mean(not v(q)["correct"] for q in keep),
                           "nonoutput":sum(not v(q)["delivered"] for q in keep)}
    # Score winners must be chosen on dev. Display-all heldout is descriptive.
    return report

def utility(train,test,sm,bg,batch,measure):
    # Source-A feature prefix and independent Source-B return. The same B receipt
    # is rerouted virtually; no timing inferred from this retrospective selection.
    xa=[sm[q]["count_features"] for q in train]
    a=learn(xa,[1-sm[q]["correct"] for q in train])
    win=learn(xa,[int(bg[q]["correct"] and not sm[q]["correct"]) for q in train])
    harm=learn(xa,[int(sm[q]["correct"] and not bg[q]["correct"]) for q in train])
    aug=lambda q:sm[q]["count_features"]
    f={"hash_fixed":lambda q:0.,
       "low_top1":lambda q:-sm[q]["top1"],
       "low_margin":lambda q:-sm[q]["margin"],
       "high_entropy":lambda q:sm[q]["entropy"],
       "low_q_alpha":lambda q:-sm[q]["power"][str(ALPHA)]["mode"],
       "learned_error_priority":lambda q:a(aug(q)),
       "learned_incremental_gain":lambda q:win(aug(q))-harm(aug(q))}
    source_a=mean(sm[q]["correct"] for q in test); source_b=mean(bg[q]["correct"] for q in test)
    rows={}
    for coverage in (.15,.30,.50):
        n=max(1,round(coverage*len(test)))
        rows[str(coverage)]={}
        kept={}
        rv={}
        for k, fn in f.items():
            kept[k]=set(upper_scores(test,fn)[:n])
            rv[k]={q:(bg[q]["correct"] if q in kept[k] else sm[q]["correct"]) for q in test}
        for k, K in kept.items():
            w=sum(bg[q]["correct"] and not sm[q]["correct"] for q in K)
            l=sum(sm[q]["correct"] and not bg[q]["correct"] for q in K)
            rows[str(coverage)][k]={"strong_bundle_count":n,"strong_calls":n*batch,
                "rescues":w,"harms":l,"accuracy":mean(rv[k].values()),
                "additional_generated_tokens":sum(bg[q]["tokens"] for q in K)}
        d=[rv["learned_incremental_gain"][q]-rv["learned_error_priority"][q] for q in test]
        rows[str(coverage)]["incremental_minus_error"]={"delta":mean(d),"paired_qid_CI95":paired_ci(d,f"{measure}:{coverage}")}
        d=[rv["learned_incremental_gain"][q]-rv["high_entropy"][q] for q in test]
        rows[str(coverage)]["incremental_minus_entropy"]={"delta":mean(d),"paired_qid_CI95":paired_ci(d,f"{measure}:{coverage}:e")}
    return dict(A_accuracy=source_a,B_accuracy=source_b,
               tuple_counts={f"{a}{b}":sum(sm[q]["correct"]==a and bg[q]["correct"]==b for q in test)
                             for a in range(2) for b in range(2)},
               A_calls=len(test)*batch,A_generated_tokens=sum(sm[q]["tokens"] for q in test),matched=rows)

def one_dataset(tag,large,small,books):
    assert set(large)==set(small)
    ids=sorted(large)
    train=[q for q in ids if split_of(q)=="dev"]
    test=[q for q in ids if split_of(q)=="holdout"]
    k_take=[8,16,32,64]
    summaries={}
    paired={}
    for k in k_take:
        lg={q:policy_metrics(large[q][:k]) for q in ids}
        if k==8:
            sm={q:policy_metrics(small[q][:k]) for q in ids}
            paired=utility(train,test,sm,lg,k,tag)
        tab={s:dict(n=len(gr),p_correct=mean(lg[q]["power"]["1.0"]["correct"] for q in gr),
                    correct_label_seen=mean(lg[q]["oracle"] for q in gr),
                    plurality_MAP=mean(lg[q]["correct"] for q in gr),
                    p_power_alpha_choice=mean(lg[q]["power"][str(ALPHA)]["correct"] for q in gr),
                    p_power2_choice=mean(lg[q]["power"]["2.0"]["correct"] for q in gr),
                    p_power4_choice=mean(lg[q]["power"]["4.0"]["correct"] for q in gr),
                    p_power8_choice=mean(lg[q]["power"]["8.0"]["correct"] for q in gr),
                    majority_confident_wrong=sum(lg[q]["top1"]>=.5 and not lg[q]["correct"] for q in gr),
                    null_rows=sum(sum(r[0] is None for r in large[q][:k]) for q in gr),
                    all_null_questions=sum(not lg[q]["delivered"] for q in gr),
                    support_median=statistics.median(lg[q]["support"] for q in gr),
                    generated_tokens=sum(lg[q]["tokens"] for q in gr)) for s,gr in [("all",ids),("holdout",test)]}
        if k==16:
            tab["holdout"]["risk_metrics"]=report_risk(train,test,lg)
        summaries[str(k)]=tab
    return dict(dataset=tag,n=len(ids),holdout=len(test),dev=len(train),source_hash=books,
                scope="old replay only; immutable question split; no hardware timing",sample_law=summaries,
                heldout_equal_additional_bundle_replay=paired)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--pool-root",type=Path,default=Path.home()/"a1_pools/pools")
    a.add_argument("--out",type=Path,required=True)
    a=a.parse_args()
    ds=[]
    for tag,n,a_name,b_name,samples_a in [
        ("AIME60",60,"aime60.scored.jsonl","aime60_n64.scored.jsonl",256),
        ("MATH500",500,"math500.scored.jsonl","math500.scored.jsonl",64)
    ]:
        a0,ha=read(a.pool_root/"qwen2.5-1.5b-instruct"/a_name,n,samples_a)
        b0,hb=read(a.pool_root/"qwen2.5-7b-instruct-4bit"/b_name,n,64)
        ds.append(one_dataset(tag,b0,a0,{"A_1p5B":ha,"B_7B":hb}))
    dump(a.out,{"data":ds,"alpha":ALPHA,"method_id":SEED})
    for d in ds:
        print(d["dataset"],"existing replay heldout",d["holdout"])
        print(json.dumps(d["sample_law"]["64"]["all"],sort_keys=True))
        print(json.dumps(d["heldout_equal_additional_bundle_replay"]["matched"]["0.3"],sort_keys=True))

if __name__=="__main__":
    main()
