"""Cross-fitted developer comparison. Each saved decision scores only subsequently.

The labels used to train a fold are unavailable to all decisions in that fold.
One-step event diagnostics and scheduled request batches have different meanings.
"""
import argparse
from collections import Counter, defaultdict
import os
import numpy as np
from build_cases import jl
from patch_policy import MENU, allocate, choice, fit, fold
from score_cases import correct
from study import DESIGN, DEV, WS, finished, protocol, read, sha, write


def transition_diagnostics(grade,mode,size,base_size):
    prefix=f"learn_patch_events_{grade}_{mode}_{size}_{base_size}"
    if os.environ.get("WITNESS_STAGE")!=prefix:
        raise PermissionError("Use the budgeted development worker")
    protocol()
    finished(f"patch_actions_events_{grade}_{mode}_{size}_{base_size}")
    folder=DEV/grade/("change_"+mode)
    source=folder/f"actions_{size}_{base_size}.json"
    raw=read(source)["rows"]
    gold={x['item_id']:x for x in jl(DESIGN/"clark/dev_gold.jsonl")}
    lineage={x["item_id"]:x["component_id"] for x in read(DESIGN/"clark/dev.manifest.json")["episodes"]}
    for r in raw:
        r["cluster"]=lineage[r["item_id"]]
    # The estimand in this diagnostic is uniquely scored, two-time cases. An
    # outcome-independent full service flow (and its unresolved gold) is separate.
    records=[r for r in raw if all(gold[r["item_id"]][t]["status"]=="unique" for t in ("old","new"))]
    outcome={}
    for r in records:
        gt=gold[r["item_id"]]["new"]
        def score(answer):
            return int(bool(correct(answer,gt))) if answer is not None else 0
        outcome[r["item_id"]]={"keep":score(r["old"]),"fresh":score(r["fresh"]),
                               **{c:score(r["checks"][c]["grounded"]) for c in MENU}}
    reqs={r["item_id"]:r for r in records}
    decisions=defaultdict(dict)
    for r in records:
        i=r["item_id"]
        for a in ("keep","fresh"):
            decisions[a][i]=dict(action=a,menu=None,charged=None)
        for menu in MENU:
            card=r["checks"][menu]
            for kind in ("grounded","conservative","naive"):
                for fallback in ("keep","fresh"):
                    use=card[kind] is not None
                    decisions[f"{menu}_{kind}_{fallback}"][i]=dict(action="patch" if use else fallback,
                        menu=menu,charged=card["check"],projection=kind)
    fold_ids={r["item_id"]:fold(r["cluster"],"developer-outer-action-v1") for r in records}
    for f in sorted(set(fold_ids.values())):
        tr=[r for r in records if fold_ids[r["item_id"]]!=f]
        te=[r for r in records if fold_ids[r["item_id"]]==f]
        # No future requests presumed for the streaming arm. Only simultaneous
        # known requests on identical dated evidence may be shared in the batch arm.
        by_time=defaultdict(list)
        for r in te:
            by_time[r["date"]].append(r)
        for price in (0.,.08,.20,.45):
            model=fit(tr,{r["item_id"]:outcome[r["item_id"]] for r in tr},price)
            label=str(price)
            for x in te:
                i=x["item_id"]
                decisions["no_check_"+label][i]=dict(action=choice(x,"current",model["action_models"],price,
                    model["fresh_seconds"],False),menu=None,charged=None)
                decisions["individual_arrival_"+label].update(allocate([x],model,sharing=False))
            for pack in by_time.values():
                decisions["shared_"+label].update(allocate(pack,model,sharing=True))
                decisions["unshared_"+label].update(allocate(pack,model,sharing=False))
                decisions["always_update_paid_"+label].update(allocate(pack,model,sharing=True,choose_check=False,allowed=("update",)))
    metrics={}
    for method,actions in decisions.items():
        counts=Counter()
        sharing=set()
        detail=[]
        for key,act in actions.items():
            r=reqs[key]
            pred=(r["checks"][act["menu"]][act.get("projection","grounded")] if act["action"]=="patch" else
                  r["old"] if act["action"]=="keep" else r["fresh"])
            ok=bool(correct(pred,gold[key]["new"]))
            raw_y=outcome[key]
            counts["graded"]+=1
            counts["correct"]+=ok
            counts["rescued_fresh"]+=ok and not raw_y["fresh"]
            counts["broke_fresh"]+=not ok and raw_y["fresh"]
            counts["retained_right_broken"]+=not ok and raw_y["keep"]
            counts["retained_wrong_fixed"]+=ok and not raw_y["keep"]
            counts["fresh_generations"]+=act["action"]=="fresh"
            if act["action"]=="fresh":
                counts["fresh_batch_s"]+=r["fresh_s"]
            if act["menu"] is not None:
                counts["check_requests"]+=1
                # Event dates can be shared within a fold, never across independent
                # fits. Unshared policies intentionally charge every request.
                k=(fold_ids[key],r["date"],act["charged"])
                if k not in sharing:
                    sharing.add(k)
                    counts["check_calls"]+=1
                    counts["check_batch_s"]+=r["checks"][act["menu"]]["read_s"]
            detail.append(dict(item_id=key,correct=ok,answer=pred,component=r["cluster"],date=r["date"],**act))
        counts["dev_metered_reader_s"]=counts["fresh_batch_s"]+counts["check_batch_s"]
        metrics[method]=dict(counts)
        decisions[method]=detail
    target=folder/f"cv_{size}_{base_size}"
    write(target/"decisions.json",dict(decisions),immutable=True)
    write(target/"metrics.json",dict(methods=metrics,usable=len(records),total=len(raw),components=len(set(lineage[r["item_id"]] for r in records)),
        sources=dict(action_bank=sha(source),dev_gold=sha(DESIGN/"clark/dev_gold.jsonl"),policy=sha(WS/"src/patch_policy.py"),
        scored_decisions=sha(target/"decisions.json")),scope="Developer component cross-fit over paired, change-enriched known episodes. Closed references remain inaccessible. Price grid is exploratory. Measured batched reader components exclude retrieval, administration and live service time."),immutable=True)
    print({k:(int(v['correct']),round(v['dev_metered_reader_s'],2)) for k,v in metrics.items()
           if k=="fresh" or k.startswith(("shared_","no_check_","current_conservative_fresh","always_update_paid"))})


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--grade",choices=("pilot","all"),default="pilot")
    ap.add_argument("--mode",choices=("schema","small","large"),default="schema")
    ap.add_argument("--size",choices=("small","large"),default="small")
    ap.add_argument("--base-size",choices=("small","large"),default="small")
    a=ap.parse_args()
    transition_diagnostics(a.grade,a.mode,a.size,a.base_size)
