"""Score fixed developer ablations; expose model successes, regressions and sharing opportunities."""
import argparse
from collections import Counter,defaultdict
import os
from build_cases import jl
from score_cases import correct
from study import DEV,DESIGN,finished,protocol,read,sha,write


def main(panel,planner,reader):
    if os.environ.get("WITNESS_STAGE")!="slotscore_"+panel+"_"+planner+"_"+reader:raise PermissionError("CPU stage only")
    protocol();finished("slotactions_"+panel+"_"+planner+"_"+reader)
    root=DEV/panel;slot=root/("slot_"+planner)
    gold={r['item_id']:r for r in jl(DESIGN/"clark/dev_gold.jsonl")}
    base={r['item_id']:r for r in read(root/("score_"+reader)/"paired_rows.json")}
    plans={r['item_id']:r for r in read(slot/'mapping.json')};result=defaultdict(Counter);events=defaultdict(list);charge=defaultdict(set)
    output=[];class_counts=Counter()
    for item in read(slot/("actions_"+reader+".json"))['rows']:
        i=item['item_id']
        if i not in base:continue
        b=base[i];g=gold[i];fresh=b['fresh_correct'];stale=b['retained_stale']
        group=b['cluster'];sample={}
        class_counts[plans[i]['schema']['mode']]+=1
        for k,x in item['actions'].items():
            ok=correct(x['answer'],g['new'])
            result[k].update(dict(n=1,correct=int(ok),baseline_correct=int(fresh),rescued=int(ok and not fresh),
                                  broke=int(fresh and not ok),old_stale_fixed=int(stale and ok),retained_right_broken=int(b['retained_correct'] and not ok)))
            charge[k].update(x['calls']);events[k].append((group,int(ok)-int(fresh)))
            sample[k]=dict(answer=x["answer"],ok=ok)
        output.append(dict(item_id=i,component=group,question=b['question'],old_answer=b['old_answer'],base_new=b['fresh_answer'],
                           results=sample))
    import numpy as np
    rng=np.random.default_rng(527119)
    for k in result:
        grouped=defaultdict(list)
        for g,x in events[k]:grouped[g].append(x)
        delta=np.array([sum(v) for v in grouped.values()]);n=np.array([len(v) for v in grouped.values()])
        ix=rng.integers(len(n),size=(1000,len(n)))
        result[k]['paired_dev_accuracy_delta']=float(delta.sum()/n.sum())
        result[k]['paired_dev_cluster_interval']=np.quantile(delta[ix].sum(1)/n[ix].sum(1),[.025,.975]).tolist()
        result[k]['distinct_model_requests']=len(charge[k])
    dest=slot/("score_"+reader);dest.mkdir(exist_ok=True)
    write(dest/"rows.json",output,immutable=True)
    write(dest/"metrics.json",dict(development_only=True,controls=result,schema_modes=class_counts,
            ungraded= len(plans)-len(base),score_definition="same previously registered exact answer metric",decisions_sha256=sha(slot/("actions_"+reader+".json")),
            rows_sha256=sha(dest/"rows.json")),immutable=True)
    print({k:(v["correct"],v["baseline_correct"],v["rescued"],v["broke"]) for k,v in result.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--panel",default="pilot");p.add_argument("--planner",default="small");p.add_argument("--reader",default="small")
    a=p.parse_args();main(a.panel,a.planner,a.reader)
