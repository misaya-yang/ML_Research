"""Learn whether a separately billed evidence read can change what should be served."""
from collections import defaultdict
import hashlib
import numpy as np
from sklearn.linear_model import Ridge


MENU = ("current", "update", "individual")
ACTIONS = ("keep", "fresh", "patch")


def fold(cluster, salt, n=5):
    return int.from_bytes(hashlib.sha256((salt+"|"+cluster).encode()).digest()[:4],"big")%n


def features(row, check, paid):
    card=row["checks"][check]
    pre=[float(v) for _,v in sorted(card["pre"].items())]
    if not paid:
        return pre
    post=card["post"]
    confident=[float(v) for _,v in sorted(post.items())]
    interactions=[post["grounded"]*post["end_cue"]*post["tested_old"],
                  post["grounded"]*post["new_quote"]*post["tested_new"],
                  post["grounded"]*post["new_quote"]*card["pre"]["is_open"],
                  post["future_cue"]*post["replace"],post["multi_cue"]*post["tested_old"],
                  float(card["conservative"] is not None)]
    return pre+confident+interactions


def regress(xs, ys):
    if not xs:
        raise ValueError("At least one independent development example is needed")
    model=Ridge(alpha=12.).fit(xs,ys)
    return dict(coef=np.asarray(model.coef_).tolist(),intercept=float(model.intercept_))


def predict(model, x):
    return float(np.dot(model["coef"],x)+model["intercept"])


def fit_actions(rows,truth):
    fit={}
    for menu in MENU:
        for paid in (False,True):
            sets=({"fresh":rows,"patch":[r for r in rows if r["checks"][menu]["grounded"] is not None]}
                    if paid else {"fresh":rows})
            for action,rs in sets.items():
                if not rs:
                    fit[(menu,paid,action)]=None
                    continue
                x=[features(r,menu,paid) for r in rs]
                y=[truth[r["item_id"]][menu if action=="patch" else action]-truth[r["item_id"]]["keep"] for r in rs]
                fit[(menu,paid,action)]=regress(x,y)
    return fit


def choice(row,check,fit,penalty,fresh_seconds,paid):
    scores={"keep":0.}
    x=features(row,check,paid)
    for action in ("fresh","patch") if paid else ("fresh",):
        if action=="patch" and row["checks"][check]["grounded"] is None:
            continue
        model=fit.get((check,paid,action))
        if model is not None:
            scores[action]=predict(model,x)-(penalty*fresh_seconds if action=="fresh" else 0.)
    return max(scores,key=scores.get)


def fit(rows, truth, penalty):
    # Each cost is an estimate known *before* evaluation. No future per-request
    # measured latency is used to choose a check.
    if len({r["cluster"] for r in rows})<3:
        raise ValueError("Insufficient split-independent training groups")
    fresh_sec=float(np.median([r["fresh_s"] for r in rows]))
    fees={c:float(np.median([r["checks"][c]["read_s"] for r in rows])) for c in MENU}
    ids=[fold(r["cluster"],"patch-gain-oof-v1",3) for r in rows]
    samples=defaultdict(list)
    for stage in sorted(set(ids)):
        training=[r for r,f in zip(rows,ids) if f!=stage]
        testing=[r for r,f in zip(rows,ids) if f==stage]
        inner=fit_actions(training,truth)
        inner_sec=float(np.median([r["fresh_s"] for r in training]))
        for r in testing:
            y=truth[r["item_id"]]
            default=choice(r,"current",inner,penalty,inner_sec,False)
            for c in MENU:
                after=choice(r,c,inner,penalty,inner_sec,True)
                reward=y[c if after=="patch" else after]-y[default]
                reward-=penalty*inner_sec*((after=="fresh")-(default=="fresh"))
                samples[c].append((features(r,c,False),reward))
    value={c:regress([x for x,_ in data],[y for _,y in data]) for c,data in samples.items()}
    return dict(action_models=fit_actions(rows,truth),value_models=value,
                fresh_seconds=fresh_sec,check_fees=fees,penalty=penalty)


def allocate(rows, model, *, sharing, choose_check=True, allowed=MENU):
    """Allocate in a known simultaneous batch. Individual arrivals pass one row.

    Each covered request can use just one check. A repeated check across requests
    costs once for precisely identical lookup, version and evidence bytes.
    """
    penalty=model["penalty"]
    base={r["item_id"]:choice(r,"current",model["action_models"],penalty,model["fresh_seconds"],False) for r in rows}
    bykey={r["item_id"]:r for r in rows}
    options=defaultdict(dict)
    for r in rows:
        for m in allowed:
            c=r["checks"][m]
            k=c["check"] if sharing else c["check"]+"|"+r["item_id"]
            gain=predict(model["value_models"][m],features(r,m,False))
            if m=="individual" and c["check"]==r["checks"]["current"]["check"]:
                # Two identical purchases may have different fitted estimates. The
                # canonical first arm represents them to avoid a free duplicate test.
                continue
            if k not in options or r["item_id"] not in options[k]:
                options[k][r["item_id"]]=(m,gain)
    remaining=set(base)
    decisions={i:dict(action=a,menu=None,charged=None) for i,a in base.items()}
    while options and remaining:
        offers=[]
        for key,group in options.items():
            live={i:(m,g) for i,(m,g) in group.items() if i in remaining and (g>0 or not choose_check)}
            if not live:
                continue
            fees=[model["check_fees"][m] for m,_ in live.values()]
            net=sum(g for _,g in live.values())-penalty*max(fees)
            offers.append((net,key,live))
        if not offers:
            break
        net,key,items=max(offers,key=lambda t:(t[0],t[1]))
        if choose_check and net<=0:
            break
        for i,(m,_) in items.items():
            a=choice(bykey[i],m,model["action_models"],penalty,model["fresh_seconds"],True)
            decisions[i]=dict(action=a,menu=m,charged=key)
        remaining.difference_update(items)
        options.pop(key)
    return decisions
