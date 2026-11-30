"""One-sided cost comparisons for the original exact baselines, using integer bounds.

All final bounds are rounded outwards in millionths of a query. No expensive
CFTP or rare-collision trajectory is simulated.
"""

import csv
from fractions import Fraction as F
import hashlib
import json
import math
import os
from pathlib import Path
import time

for env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[env] = "1"
import numpy as np

from evaluate import OUT, OLD, CACHE, file_hash, vocabulary, write_csv

SCALE = 1 << 30
SURVIVAL = 1 << 56
MICRO = 1000000


def h_upper(x, t):
    """Upper bound on P(one or more hits in t draws)/x for a lower bound x."""
    if x == 0:
        return F(t)
    bound = min(F(t), 1/x)
    if x*t > 4:
        return bound
    term = F(t)
    partial = term
    for k in range(2, min(5, t)+1):
        term = term * (t-k+1) * x / k
        partial += term if k % 2 else -term
        if k % 2:
            bound = min(bound, partial)
    return bound


def growing_lower(zhi, atoms, balanced):
    """Both schedules use t,t fresh labels on every reached trial."""
    live_joint = live_generic = SURVIVAL
    bill_joint = bill_generic = 0
    for j in range(60):
        t = 1 << j
        bill_joint += 2*t*live_joint
        bill_generic += 2*t*live_generic
        if t <= 2:
            upper = zhi if t == 1 else zhi*(2-zhi)
        else:
            upper = min(F(1), *(zhi*h_upper(x,t)*h_upper(y,t) for x,y in atoms))
        upper = min(F(1),upper)
        generic = min(upper, t*t*zhi/(2*t-1))
        live_joint = live_joint*(upper.denominator-upper.numerator)//upper.denominator
        live_generic = live_generic*(generic.denominator-generic.numerator)//generic.denominator
        if live_joint == live_generic == 0:
            break
    return max(balanced,F(bill_joint,SURVIVAL)), max(balanced,F(bill_generic,SURVIVAL))


def certificates(p, q):
    # Multiplication by a power of two is exact on these nonnegative binary64 weights.
    a = np.floor(p*SCALE).astype(np.int64)
    b = np.floor(q*SCALE).astype(np.int64)
    ah, bh = a+(p>0), b+(q>0)
    ap,bq,ap_hi,bq_hi = (int(v.sum()) for v in (a,b,ah,bh))
    assert (ap_hi+bq_hi)**2 < 2**63 and ap>0 and bq>0
    dot = lambda x,y: int(x@y)
    zlo = F(dot(a,b), ap_hi*bq_hi)
    zhi = min(F(1),F(dot(ah,bh), ap*bq))
    if zlo == 0:
        raise ValueError("Quantization too coarse for a positive overlap bound")
    pl, ql = F(dot(a,a),ap_hi**2), F(dot(b,b),bq_hi**2)
    ph, qh = min(F(1),F(dot(ah,ah),ap**2)), min(F(1),F(dot(bh,bh),bq**2))
    shared = p*q
    chosen = sorted({int(v.argmax()) for v in (p, q, shared)})
    atoms = [(F(int(a[i]),ap_hi),F(int(b[i]),bq_hi)) for i in chosen]
    h_low = sum(x*x*y for x,y in atoms)
    k_low = sum(x*y*y for x,y in atoms)
    g_low = sum((x*y)**2 for x,y in atoms)
    h_high = min(F(1), F(int(ah.max()),ap))*zhi
    k_high = min(F(1), F(int(bh.max()),bq))*zhi
    g_high = zhi**2
    survive = (1-zlo)**2
    u_low = max(F(0), ql-2*k_high-ph*qh+2*g_low)
    v_low = max(F(0), pl-2*h_high-ph*qh+2*g_low)
    u_high = min(survive, qh-2*k_low-pl*ql+2*g_high)
    v_high = min(survive, ph-2*h_low-pl*ql+2*g_high)
    assert 0 <= u_low <= u_high and 0 <= v_low <= v_high
    # s/Z >= 1 for each 5-draw rectangle, since the envelope is at most six.
    delta_p = 5/max(F(1), 3-ph-3*zhi+2*h_low)-2
    delta_q = 5/max(F(1), 3-qh-3*zhi+2*k_low)-2
    routed_upper = (2 + delta_p*(u_high if delta_p >= 0 else u_low)
                      + delta_q*(v_high if delta_q >= 0 else v_low))/zlo
    balanced = 2*max(F(int(a.max()),ap_hi),F(int(b.max()),bq_hi))/zhi
    rlo, rhi = a+b, ah+bh
    s_low = F(dot(rlo,rlo),4*max(ap_hi,bq_hi)**2)
    s_high = min(F(1),F(dot(rhi,rhi),4*min(ap,bq)**2))
    # S(2-S) increases and the first-collision length bound decreases over [0,1].
    mean_block = 3-s_high+max(F(0),(1-s_high)*(1-2*s_high))
    marked = max(balanced, 2*s_low*(2-s_low)*mean_block/zhi)
    grow, generic = growing_lower(zhi, atoms, balanced)
    lower = lambda v: (v.numerator*MICRO)//v.denominator
    upper = lambda v: -((-v.numerator*MICRO)//v.denominator)
    return {"routed_upper_micro": upper(routed_upper), "balanced_lower_micro": lower(balanced),
            "marked_lower_micro": lower(marked), "growing_joint_lower_micro": lower(grow),
            "growing_generic_lower_micro": lower(generic)}


def aggregate(rows):
    den = len(rows)*MICRO
    sums = {key:sum(r[key] for r in rows) for key in rows[0] if key.endswith("_micro")}
    upper = sums["routed_upper_micro"]
    comparisons = {}
    for key, lower in sums.items():
        if "lower" in key:
            comparisons[key.removesuffix("_lower_micro")] = {
                "mean_lower":lower/den, "positive_aggregate_certificate":lower>upper,
                "savings_at_least":1-upper/lower,
                "individual_certificates":sum(r[key]>r["routed_upper_micro"] for r in rows)}
    return {"documents":len(rows),"mean_routed_upper":upper/den,"comparisons":comparisons}


def main():
    start,cpu = time.monotonic(),time.process_time()
    old = json.loads((OLD/"frozen_inputs.json").read_text())
    maps,labels,_,_ = vocabulary(old)
    docs = [json.loads(x) for x in (OUT/"documents.jsonl").read_text().splitlines()]
    with (OUT/"expected_costs.csv").open() as stream:
        nominal = {int(r["doc"]):float(r["routed"]) for r in csv.DictReader(stream) if r["resolution"]=="native"}
    digests = [hashlib.sha256(), hashlib.sha256()]
    rows = []
    for i,doc in enumerate(docs):
        pair = []
        for s, mapping, h in zip(("p","q"),maps,digests):
            weights = np.load(CACHE/s/f"{i:04d}.npy",allow_pickle=False)
            h.update(weights.tobytes())
            # Both frozen maps are injective within their own output heads.
            if i==0:
                assert len(set(map(int,mapping))) == len(mapping)
            v = np.zeros(len(labels),dtype=np.float64)
            v[mapping] = weights
            pair.append(v)
        record = certificates(*pair)
        assert record["routed_upper_micro"]/MICRO + 1e-10 >= nominal[i]
        rows.append(dict(panel=doc["panel"], doc=i, title=doc["title"], routed_nominal=nominal[i], **record))
        if i%4==3:
            delay = (time.process_time()-cpu)/.12-(time.monotonic()-start)
            if delay>0:
                time.sleep(delay)
    for s,h in zip(("p","q"),digests):
        assert h.hexdigest()==json.loads((OUT/f"gpu_{s}.json").read_text())["native_weights_sha256"]
    write_csv(OUT/"baseline_bounds.csv", rows)
    panels={name:aggregate([r for r in rows if r["panel"]==name or (name=="pooled_unseen" and r["panel"]!="bridge")])
            for name in ("bridge","unseen_validation","unseen_train256","pooled_unseen")}
    result={"panels":panels,"scale":SCALE,"survival_grid":SURVIVAL,"microqueries_per_query":MICRO,
            "scope":"Post-result comparison to the recorded implementations. A nonpositive savings lower bound is inconclusive.",
            "source_sha256":file_hash(Path(__file__)),"wall_seconds":time.monotonic()-start,
            "cpu_seconds":time.process_time()-cpu}
    (OUT/"baseline_bounds.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(panels["pooled_unseen"]))


if __name__=="__main__":
    main()
