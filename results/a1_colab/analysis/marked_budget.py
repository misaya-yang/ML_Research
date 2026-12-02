"""Enumerate bilateral source quotas under a marked, universally interruptible proposal."""

from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import product
import json
from math import prod
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
from power_prefix import next_masses


def marked(p,q,lam,horizon=5):
    atoms=[(source,i,w*prob) for source,w,law in ((0,lam,p),(1,1-lam,q))
           for i,prob in enumerate(law) if prob]
    target=[x*y for x,y in zip(p,q)]
    target=[v/sum(target) for v in target]
    result=defaultdict(lambda:[F(0)]*len(p))
    for tape in product(atoms,repeat=horizon):
        tape_mass=prod(row[2] for row in tape)
        survival=F(1)
        counts=Counter()
        witnesses=defaultdict(list)
        np=0
        for n,(source,label,_) in enumerate(tape,1):
            np+=source==0
            counts[label]+=1
            witnesses[label].append(source)
            if n<2 or not survival:
                continue
            labels=list(counts)
            probabilities=next_masses([counts[x] for x in labels],2)
            assert probabilities is not None
            for i,mass in zip(labels,probabilities):
                if mass and sorted(witnesses[i][:2])==[0,1]:
                    result[np,n-np][i]+=tape_mass*survival*mass
            survival*=1-sum(probabilities)
    positive={}
    for quota,v in sorted(result.items()):
        z=sum(v)
        if z:
            assert v==[z*t for t in target]
            positive[str(quota)]=[str(x) for x in v]
    return {"target":[str(x) for x in target],"ordered_tapes":len(atoms)**horizon,"mass_by_source_counts":positive}


def main():
    trials=[marked((F(3,4),F(1,4)),(F(1,2),F(1,2)),F(1,3)),
            marked((F(1,2),F(1,3),F(1,6)),(F(1,5),F(3,5),F(1,5)),F(1,2))]
    # The separate counterexample chooses the fourth source after observing whether
    # a third p draw reproduces the agreed first-pair answer.
    p=(F(3,4),F(1,4));q=(F(1,2),F(1,2))
    any_time=[x*y for x,y in zip(p,q)]
    by_quota=[x*x*y for x,y in zip(p,q)]
    target=[x/sum(any_time) for x in any_time]
    conditional=[x/sum(by_quota) for x in by_quota]
    assert conditional==[F(9,10),F(1,10)] and target==[F(3,4),F(1,4)]
    obj={"marked_trials":trials,"adaptive_source_counterexample":
         {"target":list(map(str,target)),"under_2_plus_2":list(map(str,conditional)),"tv":"3/20"}}
    with Path(sys.argv[1]).open("x") as f:
        json.dump(obj,f,indent=2);f.write("\n")
    print([(b["ordered_tapes"],len(b["mass_by_source_counts"])) for b in trials])


if __name__=="__main__":
    main()
