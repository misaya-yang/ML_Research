"""Rational finite-oracle verification and small live label-only runs, without ML dependencies."""

import csv
from fractions import Fraction as F
import gzip
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import time

from adaptive_fallback import sample_with_fallback
from asymmetric import sample_point_family, sample_three_by_two, three_by_two_costs
from check_exact import enumerate_block
from query_floor import safe_to_continue


OUT = Path(__file__).resolve().parents[3] / "results/pro_screen/asymmetric"


class AuxRandom(random.Random):
    def integers(self, limit):
        return self.randrange(limit)

    def bytes(self, count):
        return self.randbytes(count)


class Oracle:
    def __init__(self, tickets, seed):
        self.tickets = tickets
        self.rng = random.Random(seed)
        self.calls = 0

    def __call__(self, n):
        self.calls += n
        return [
            self.tickets[self.rng.randrange(len(self.tickets))] for _ in range(n)
        ]


def formulas(p, q):
    powers = lambda a, b: sum(x**a*y**b for x, y in zip(p, q))
    return three_by_two_costs(*(powers(a,b) for a,b in ((1,1),(2,0),(0,2),(2,1),(1,2),(2,2))))


def exact(p_tickets, q_tickets):
    n = max(max(p_tickets), max(q_tickets)) + 1
    p = [F(p_tickets.count(i), len(p_tickets)) for i in range(n)]
    q = [F(q_tickets.count(i), len(q_tickets)) for i in range(n)]
    z = sum(x*y for x,y in zip(p,q))
    analytic = formulas(p,q)
    branches = {}
    for a,b in ((3,2),(2,3)):
        data = enumerate_block(p,q,a,b)["methods"]["joint"]
        branches[a,b] = F(data["one_block_success"]), list(map(F,data["conditional_law"]))
    target = [x*y/z for x,y in zip(p,q)]
    branches[1,1] = z, target
    outcome = [F(0)]*n
    counts = [F(0),F(0)]
    # Sum over four pre-generated pilot tape positions. Early stopping charges only queried positions.
    for x,y,v,w in itertools.product(range(n), repeat=4):
        mass = p[x]*q[y]*p[v]*q[w]
        if not mass:
            continue
        cost = 1 if x == y else 2
        for i in (0,1):
            counts[i] += mass*cost
        if x == y or v == w:
            outcome[x if x == y else v] += mass
            continue
        if (x == v) == (y == w):
            shape = (1,1)
        else:
            shape = (3,2) if y == w else (2,3)
        success, conditional = branches[shape]
        for i in (0,1):
            counts[i] += mass * shape[i] / success
        for i, value in enumerate(conditional):
            outcome[i] += mass * value
    assert outcome == target
    assert counts == [analytic["routed_p"],analytic["routed_q"]]
    assert branches[3,2][0] == analytic["success_3p2q"] and branches[2,3][0] == analytic["success_2p3q"]
    u, v = analytic["route_3p2q_mass"], analytic["route_2p3q_mass"]
    s, t = analytic["success_3p2q"], analytic["success_2p3q"]
    assert s - t == z*(u-v)
    assert analytic["random_direction"] - analytic["routed"] == 5*z*(u-v)**2/(2*s*t)
    return {"p_tickets":p_tickets,"q_tickets":q_tickets,"target":list(map(str,target)),
            "exact_p_calls":str(counts[0]),"exact_q_calls":str(counts[1]),"tv":"0"}


def transfer():
    parent = OUT.parent / "a1_answers"
    source = parent / "drafts"
    with (parent / "documents.csv").open() as first:
        original_ids = {row["title"] for row in csv.DictReader(first)}
    with (source / "documents.csv").open() as current:
        expected_ids = [row["title"] for row in csv.DictReader(current)]
    assert len(expected_ids) == 64 and not original_ids.intersection(expected_ids)
    rows = []
    with gzip.open(source/"direct_laws_p.jsonl.gz","rt") as direct, gzip.open(source/"draft_laws_p.jsonl.gz","rt") as draft:
        for identifier, left, right in zip(expected_ids, direct, draft, strict=True):
            a, b = json.loads(left), json.loads(right)
            assert a["unique_id"] == b["unique_id"] == identifier
            p, q = a["complete_answer_weights"], b["complete_answer_weights"]
            sp, sq = math.fsum(p), math.fsum(q)
            costs = formulas([x/sp for x in p], [y/sq for y in q])
            rows.append(dict(question=identifier, **costs))
    with (OUT/"transfer_questions.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return {"questions":len(rows), "means":{key:statistics.fmean(row[key] for row in rows)
            for key in ("paired","routed","random_direction","reverse_direction")},
            "wins_vs_pairs":sum(row["routed"] < row["paired"] for row in rows)}


def main():
    started, cpu = time.monotonic(),time.process_time()
    def yield_cpu():
        safe_to_continue()
        due=(time.process_time()-cpu)/.08-(time.monotonic()-started)
        if due>0:
            time.sleep(due)
    cases=[([0],[0]),([0,1,1,2],[1,1,1,2,3]),([0,0,0,1,2],[1,2,2,2]),
           ([0,1,2,3],[2]),([0,0,1,2],[0,0,1,2]),([0,1,2],[0,1,2])]
    records=[exact(p,q) for p,q in cases]
    yield_cpu()
    rows=[]
    for k, (p,q) in enumerate(cases):
        left,right,aux=Oracle(p,1201+k),Oracle(q,4201+k),AuxRandom(8201+k)
        for rep in range(256):
            left_start,right_start=left.calls,right.calls
            label,a,b=sample_three_by_two(left,right,aux)
            assert (a,b)==(left.calls-left_start,right.calls-right_start) and label in p and label in q
            rows.append(dict(family="finite",size=k,policy="3x2",rep=rep,label=label,p_calls=a,q_calls=b))
        yield_cpu()
    for size in (32,128,512):
        for k, policy in enumerate(("auto","one","unknown_orientation")):
            left=Oracle(range(size),221+k+size)
            right=Oracle([0],451+k+size)
            aux=AuxRandom(781+k+size)
            for rep in range(24):
                a0,b0=left.calls,right.calls
                if policy=="unknown_orientation":
                    label,a,b=sample_with_fallback(left,right,aux)
                else:
                    label,a,b=sample_point_family(left,right,aux,1 if policy=="one" else None)
                assert label==0 and (a,b)==(left.calls-a0,right.calls-b0)
                rows.append(dict(family="point",size=size,policy=policy,rep=rep,
                                 label=label,p_calls=a,q_calls=b))
                if rep%4==3:
                    yield_cpu()
    groups=[]
    for group, seq in itertools.groupby(rows,key=lambda r:(r["family"],r["size"],r["policy"])):
        dataset=list(seq)
        values=[r["p_calls"]+r["q_calls"] for r in dataset]
        entry=dict(family=group[0],size=group[1],policy=group[2],outputs=len(dataset),
                   mean_p=statistics.fmean(r["p_calls"] for r in dataset),
                   mean_q=statistics.fmean(r["q_calls"] for r in dataset),mc_se_total=statistics.stdev(values)/math.sqrt(len(values)))
        groups.append(entry)
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/"small_oracles.csv").open("w",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    heldout = transfer()
    yield_cpu()
    (OUT/"validation.json").write_text(json.dumps({"exact_finite_inputs":records,"actual_draw_runs":groups,
        "transfer_math_questions":heldout,"wall_seconds":time.monotonic()-started,"process_cpu_seconds":time.process_time()-cpu},indent=2)+"\n")
    print(f"{len(cases)} rational checks; {len(rows)} completed label-only outputs")


if __name__=="__main__":
    main()
