#!/usr/bin/env python3
"""Width feasibility on a deterministic random split of archived count tables."""
from pathlib import Path
import argparse,random,json,statistics
from collections import Counter
from reference_bounds import event_bounds

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("pop",type=Path)
    z=a.parse_args()
    result={}
    for mode in ("chunk","first_token"):
        rows=[]
        for f in sorted(z.pop.glob("*.json")):
            obj=json.loads(f.read_text())
            pool=[x if mode=="chunk" else x.split(",")[0]
                  for x,n in obj["counts"].items() for _ in range(n)]
            random.Random(6899+obj["context"]).shuffle(pool)
            a,b=pool[:len(pool)//2],pool[len(pool)//2:]
            heads={x for x,_ in Counter(a).most_common(8)}
            lo,hi,tail=event_bounds(a,b,heads.__contains__,delta=.05)
            rows.append({"context":obj["context"],"lo":lo,"hi":hi,"width":hi-lo,"tail":tail})
        if not rows:raise RuntimeError("no source rows")
        result[mode]={"contexts":len(rows),"width_median":statistics.median(x["width"] for x in rows),
                      "width_le_05":sum(x["width"]<=.05 for x in rows),"rows":rows}
    print(json.dumps(result,indent=2))
