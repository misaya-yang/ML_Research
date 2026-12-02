"""Score identical pairs of measured 8-wide A100 batches under a 16-call raw budget."""

from collections import Counter,defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import mean
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"parallel-nonagent-a1-theory-20261202"))
from power_prefix import next_masses


@lru_cache(maxsize=None)
def step(counts):
    return next_masses(counts,8)


def prefix(sequence,grades):
    alive=F(1)
    correct=F(0)
    counts=Counter()
    for i,label in enumerate(sequence,1):
        counts[label]+=1
        if i<8 or not alive:
            continue
        masses=step(tuple(counts.values()))
        assert masses is not None
        correct+=alive*sum(prob*grades[x] for prob,x in zip(masses,counts))
        alive*=1-sum(masses)
    return 1-alive,correct


def decisions(rows):
    first=[r["extracted_answer"] for r in rows[:8]]
    first_unanimous=bool(first[0]) and all(x==first[0] for x in first)
    used=rows[:8] if first_unanimous else rows
    vals=[r["extracted_answer"] for r in used if r["extracted_answer"]]
    grades={r["extracted_answer"]:r["correct"] for r in used}
    zero=(F(0),F(0))
    if not vals:
        return 2,{m:zero for m in ("prefix","dyadic","early","collision","vote")}
    power=prefix(vals,grades)
    def verify(label):
        return (F(1),F(grades[label])) if label is not None else zero
    # The first minimal attempt ends at the first mismatch and consumes it.
    def attempt(start):
        if start>=len(vals):
            return len(vals),None
        for j in range(start+1,min(start+8,len(vals))):
            if vals[j]!=vals[start]:
                return j+1,None
        return min(len(vals),start+8),vals[start] if start+8<=len(vals) else None
    cursor,chosen=attempt(0)
    dyadic=verify(chosen) if chosen is not None else prefix(vals[cursor:],grades)
    while chosen is None and cursor<len(vals):
        cursor,chosen=attempt(cursor)
    early=verify(chosen)
    # A nonconstant first CFTP block needs >=9 valid draws and an older one >=8.
    collision=verify(vals[0] if len(vals)>=8 and len(set(vals[:8]))==1 else None)
    h=Counter(vals); peak=max(h.values())
    top=[x for x in h if h[x]==peak]
    vote=(F(1),F(sum(grades[x] for x in top),len(top)))
    return (1 if first_unanimous else 2),{"prefix":power,"dyadic":dyadic,"early":early,"collision":collision,"vote":vote}


def main():
    run,out=map(Path,sys.argv[1:])
    grades=defaultdict(dict)
    for line in (run/"pilot.raw.scored.jsonl").open():
        r=json.loads(line);pid=r["pid"];ij=r["sample_idx"]
        if ij in grades[pid]:
            raise ValueError("Duplicate scored sample")
        grades[pid][ij]=r
    logs={}
    known_hash={sha256(pid.encode()).hexdigest():pid for pid in grades}
    for logfile in sorted(run.glob("pilot-shard-*.log")):
        for line in logfile.open():
            if not line.startswith('{"saved":'):
                continue
            r=json.loads(line);path=Path(r["saved"]);pid=known_hash[path.parent.name]
            start=int(path.stem)
            rows=[grades[pid][j] for j in range(start,start+8)]
            assert r["rows"]==8 and r["new_tokens"]==sum(row["n_tokens"] for row in rows)
            if (pid,start) in logs:
                raise ValueError("Repeated measured chunk")
            logs[pid,start]=r
    assert len(grades)==24 and len(logs)==192 and all(set(g)==set(range(64)) for g in grades.values())
    results={}
    for layout in ("chronological_disjoint","all_ordered_pairs"):
        records=[]
        for pid,g in grades.items():
            orders=[(j,j+8) for j in (0,16,32,48)] if layout=="chronological_disjoint" else permutations(range(0,64,8),2)
            for first,second in orders:
                all_rows=[g[i] for j in (first,second) for i in range(j,j+8)]
                blocks,scores=decisions(all_rows)
                selected=(first,second)[:blocks]
                records.append({"pid":pid,"chunks":selected,"shared_seconds":sum(logs[pid,j]["seconds"] for j in selected),
                                "shared_tokens":sum(logs[pid,j]["new_tokens"] for j in selected),
                                "dynamic":scores})
        methods={key:[float(sum(r["dynamic"][key][v] for r in records)/len(records)) for v in range(2)]
                 for key in records[0]["dynamic"]}
        results[layout]={"paired_windows":len(records),"independent_task_units":len(grades),
                         "stopped_after_one_batch":sum(len(r["chunks"])==1 for r in records),
                         "mean_identical_physical_calls":mean(8*len(r["chunks"]) for r in records),
                         "mean_identical_recorded_tokens":mean(r["shared_tokens"] for r in records),
                         "mean_identical_recorded_chunk_seconds":mean(r["shared_seconds"] for r in records),
                         "method_return_and_correct":methods}
    with out.open("x") as f:
        json.dump(results,f,indent=2);f.write("\n")
    print(json.dumps(results))


if __name__=="__main__":
    main()
