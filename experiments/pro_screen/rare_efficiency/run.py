"""Single-process, low-duty-cycle test of the frozen rare-overlap allocation."""

import os
if os.getpriority(os.PRIO_PROCESS, 0) < 15:
    os.nice(15 - os.getpriority(os.PRIO_PROCESS, 0))

from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import random
import resource
import statistics
import sys
import time

from adaptive import sample_rare_product, sample_from_counts, removed_envelope, left_width

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "results/pro_screen/rare_efficiency"
DESIGN = json.loads((HERE / "design.json").read_text())
P_SHARED = (0, 0, 0, 1, 1, 2)
Q_SHARED = (0, 1, 1, 2, 2, 2)


def peak_mib():
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value / (1024**2 if sys.platform == "darwin" else 1024)


class Budget:
    def __init__(self, guard_mib=80):
        self.guard_mib=guard_mib
        self.start_wall = time.monotonic()
        self.start_cpu = time.process_time()
        self.last_cpu = self.start_cpu

    def tick(self, force=False):
        now = time.process_time()
        if not force and now - self.last_cpu < 0.004:
            return
        self.last_cpu = now
        if peak_mib() >= self.guard_mib:
            raise MemoryError(f"{self.guard_mib} MiB resource guard reached")
        elapsed = time.monotonic() - self.start_wall
        wait = (now - self.start_cpu) / 0.08 - elapsed
        if wait > 0:
            time.sleep(wait)


def child_rng(case, rep, stream):
    key = f"{DESIGN['master_seed']}|{case}|{rep}|{stream}".encode("ascii")
    seed = int.from_bytes(hashlib.sha256(key).digest()[:16], "big")
    return random.Random(seed)


def eight_uniform_counts(n, offset, rng):
    # Three independent n-bit planes supply one uniform three-bit label per slot.
    if n == 0:
        return Counter()
    mask = (1 << n) - 1
    x, y, z = (rng.getrandbits(n) for _ in range(3))
    counters = Counter()
    for base, subset in enumerate((mask & ~x & ~y, x & ~y, ~x & y, x & y)):
        low = (subset & ~z).bit_count()
        high = (subset & z).bit_count()
        if low:
            counters[offset + base] = low
        if high:
            counters[offset + base + 4] = high
    return counters


def count_oracle(side, d, rng):
    if d is None:
        return lambda n: eight_uniform_counts(n, 0, rng)
    j = d.bit_length() - 1
    assert 2**j == d
    tickets = P_SHARED if side == "p" else Q_SHARED

    def draw(n):
        # A slot is shared if all j independent Bernoulli(1/2) bits equal one.
        shared_mask = (1 << n) - 1
        for _ in range(j):
            shared_mask &= rng.getrandbits(n)
            if not shared_mask:
                break
        shared = shared_mask.bit_count()
        private = n - shared
        if side == "p":
            counts = eight_uniform_counts(private, 10, rng)
        else:
            counts = Counter({20: private}) if private else Counter()
        for _ in range(shared):
            counts[tickets[rng.randrange(6)]] += 1
        return counts
    return draw


def scalar_oracle(side, d, rng):
    if d is None:
        return lambda: rng.randrange(8)
    j = d.bit_length() - 1
    tickets = P_SHARED if side == "p" else Q_SHARED
    def draw():
        if rng.getrandbits(j) == 0:
            return tickets[rng.randrange(6)]
        return 10+rng.randrange(8) if side == "p" else 20
    return draw


def block_mass(left, right):
    c = sum(a*right[i] for i, a in left.items())
    return [F(left[i]*right[i], removed_envelope(left,right,c,i))
            if left[i]*right[i] else F(0) for i in (0, 1)]


def finite_check(budget):
    p, q = (F(2,3), F(1,3)), (F(1,4), F(3,4))
    expected_target = [p[i]*q[i] / sum(p[j]*q[j] for j in (0,1)) for i in (0,1)]
    results = []
    def sequences(n, law):
        for tape in itertools.product((0,1), repeat=n):
            yield Counter(tape), math.prod(law[i] for i in tape)
    def binomial(n, law):
        for x in range(n+1):
            counts = Counter({i:c for i,c in ((0,x),(1,n-x)) if c})
            yield counts, math.comb(n,x) * law[0]**x * law[1]**(n-x)
    for n, m in itertools.product(range(1,4), repeat=2):
        probabilities = []
        for enumerator in (sequences, binomial):
            weights = [F(0),F(0)]
            for left, wl in enumerator(n,p):
                for right, wr in enumerator(m,q):
                    mass = block_mass(left,right)
                    assert sum(mass) <= 1
                    for i in (0,1):
                        weights[i] += wl*wr*mass[i]
            probabilities.append(weights)
        ordered, counted = probabilities
        assert ordered == counted
        assert [x/sum(ordered) for x in ordered] == expected_target
        results.append(dict(p_n=n,q_n=m,accepted_mass=[str(v) for v in ordered]))
        budget.tick()
    assert left_width(3,1,1) == 2 and left_width(4,1,1) == 2
    return {"inputs": {"p": [str(v) for v in p], "q": [str(v) for v in q]},
            "target": [str(x) for x in expected_target], "rectangles": results,
            "ordered_and_counted_laws_identical": True,
            "round_half_to_more_p": True}


def describe(d, swap):
    if d is None:
        return F(1,8), F(1,8), F(1,8)
    e = F(1,d)
    z = F(5,18)*e*e
    a, b = (1-e)/8, 1-e
    return (b,a,z) if swap else (a,b,z)


def summarize(case, rows, d, swap):
    a,b,z = describe(d,swap)
    n = len(rows)
    summary = dict(case=case, representation=rows[0]["representation"], outputs=n,
                   censored=0, a=str(a), b=str(b), z=str(z), exact_pair_mean_p=float(1/z),
                   exact_pair_mean_q=float(1/z), exact_pair_mean_total=float(2/z),
                   lower_p=float(b/z), lower_q=float(a/z), lower_total=float((a+b)/z))
    critical = 1.998341 if n == 64 else 2.068658
    for key, floor in (("p",b/z), ("q",a/z), ("total",(a+b)/z)):
        calls = [x[key+"_calls"] for x in rows]
        avg = statistics.mean(calls)
        se = statistics.stdev(calls)/n**0.5
        summary.update({
            f"sum_{key}_calls":sum(calls), f"mean_{key}":avg, f"se_{key}":se,
            f"ci95_low_{key}":avg-critical*se, f"ci95_high_{key}":avg+critical*se,
            f"ratio_{key}":avg/float(floor), f"ratio_se_{key}":se/float(floor),
            f"ratio_low_{key}":(avg-critical*se)/float(floor),
            f"ratio_high_{key}":(avg+critical*se)/float(floor),
        })
    for field in ("p_pilot","q_pilot","p_batch","q_batch","rounds"):
        summary["mean_"+field] = statistics.mean(x[field] for x in rows)
    summary["p95_total"] = sorted(x["total_calls"] for x in rows)[math.ceil(.95*n)-1]
    summary["max_total"] = max(x["total_calls"] for x in rows)
    summary["pair_mean_over_observed_total"] = float(2/z)/summary["mean_total"]
    return summary


def write_csv(name, rows):
    with (OUT/name).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    budget = Budget()
    OUT.mkdir(parents=True,exist_ok=True)
    exact = finite_check(budget)
    (OUT/"finite_check.json").write_text(json.dumps(exact,indent=2)+"\n")
    reps = DESIGN["primary_replicates_per_cell"]
    cases = [(f"eps_1over{d}",d,False,"counts",reps) for d in DESIGN["epsilon_denominators"]]
    cases.extend([("swapped_eps_1over128",128,True,"counts",reps),
                  ("balanced_uniform8",None,False,"counts",reps),
                  ("scalar_eps_1over8",8,False,"scalar",DESIGN["scalar_reference_replicates"])])
    raw, results, frequencies = [], [], {}
    for case,d,swap,kind,n in cases:
        rows=[]
        for rep in range(n):
            rng_p, rng_q, aux = (child_rng(case,rep,s) for s in ("p","q","aux"))
            fp,fq = ("q","p") if swap else ("p","q")
            if kind == "counts":
                out = sample_from_counts(count_oracle(fp,d,rng_p), count_oracle(fq,d,rng_q),
                                         aux,resource_tick=budget.tick)
            else:
                out = sample_rare_product(scalar_oracle(fp,d,rng_p), scalar_oracle(fq,d,rng_q),
                                          aux,resource_tick=budget.tick)
            row = {"case":case,"representation":kind,"replicate":rep,**out._asdict()}
            row["p_calls"] = out.p_pilot+out.p_batch
            row["q_calls"] = out.q_pilot+out.q_batch
            row["total_calls"] = row["p_calls"]+row["q_calls"]
            assert out.p_batch+out.q_batch==out.rounds*(out.rounds+1)//2+2*out.rounds
            rows.append(row)
        raw.extend(rows)
        s = summarize(case,rows,d,swap)
        results.append(s)
        frequencies[case] = dict(sorted(Counter(x["label"] for x in rows).items()))
        print(case,n,"p_ratio",round(s["ratio_p"],3),"q_ratio",round(s["ratio_q"],3),
              "mean_total",round(s["mean_total"],1), flush=True)
        budget.tick()
    write_csv("trials.csv",raw); write_csv("summary.csv",results)
    (OUT/"histograms.json").write_text(json.dumps(frequencies,indent=2)+"\n")
    budget.tick(force=True)
    cpu=time.process_time()-budget.start_cpu
    wall=time.monotonic()-budget.start_wall
    receipt = {"wall_seconds":wall,"cpu_seconds":cpu,"cpu_percent_one_core":100*cpu/wall,
               "peak_rss_mib":peak_mib(),"nice":os.getpriority(os.PRIO_PROCESS,0),
               "platform":sys.platform,"python":platform.python_version(),
               "cpu_limit_percent":8,"rss_limit_mib":80,
               "counted_outputs":sum(x["representation"]=="counts" for x in raw),
               "scalar_outputs":sum(x["representation"]=="scalar" for x in raw),
               "queries_by_representation":{kind:sum(x["total_calls"] for x in raw if x["representation"]==kind)
                                             for kind in ("counts","scalar")},
               "design_sha256":hashlib.sha256((HERE/"design.json").read_bytes()).hexdigest()}
    (OUT/"resources.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt,indent=2),flush=True)


if __name__=="__main__":
    main()
