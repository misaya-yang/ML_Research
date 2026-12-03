#!/usr/bin/env python3
"""Reference-free paired event lower bound on approximate-minus-Wald true TV."""
import argparse, gzip, hashlib, json, random, statistics
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


ABSTAIN="__ABSTAIN__"
INVALID="__INVALID__"


def old_rows(path):
    with ZipFile(path) as z:
        data=json.loads(z.read("context_rows.json"))
    for row in data:
        vals={}
        for arm,r in row["arms"].items():
            d=r["abstain_rate"]
            # R1 defines the head; signed tail retains enough information to reconstruct it.
            h=1-d-row["ref_tail_mass"]-r["signed_err_tail"]
            vals[arm]=(h,d)
        yield row["item_id"],vals


def new_rows(path):
    for f in sorted(path.glob("*.json.gz")):
        blob=f.read_bytes()
        if f.with_suffix(".sha256").read_text().strip()!=hashlib.sha256(blob).hexdigest():
            raise ValueError("bad context SHA: "+f.name)
        r=json.loads(gzip.decompress(blob))
        cc=r["reference_word_counts"][0]
        head=set(sorted((y for y in cc if y!=INVALID),key=lambda y:(-cc[y],y))[:5])
        if not head:raise ValueError("empty head")
        arm=Counter(z["arm"] for z in r["trials"])
        event=Counter(z["arm"] for z in r["trials"] if z["out"] in head)
        abstain=Counter(z["arm"] for z in r["trials"] if z["out"]==ABSTAIN)
        yield r["id"],{a:(event[a]/n,abstain[a]/n) for a,n in arm.items()}


def report(rows,wald,alpha,only=None):
    if len(rows)<2 or len(rows)!=len(set(x for x,_ in rows)):
        raise ValueError("need distinct independent context IDs")
    arms=set(rows[0][1])
    if any(set(v)!=arms for _,v in rows):raise ValueError("incomplete paired panel")
    if wald not in arms:raise ValueError("missing Wald arm")
    compare=sorted(arms-{wald}) if not only else only
    out={}
    for a in compare:
        data=[(i,v[wald][0]-v[a][0]-v[wald][1],
                  v[wald][0]-v[a][0],v[wald][1]) for i,v in rows]
        b=[x[1] for x in data]
        rng=random.Random(2057120318)
        bs=sorted(statistics.mean(rng.choices(b,k=len(b))) for _ in range(10000))
        out[a]={"contexts":len(b),"bound_mean":statistics.mean(b),
                "head_mass_gap":statistics.mean(x[2] for x in data),
                "wald_abstain":statistics.mean(x[3] for x in data),
                "cluster_bootstrap_one_sided_lower":bs[int(len(bs)*alpha)],
                "nominal_alpha":alpha,"per_context":data}
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--old-zip",type=Path);g.add_argument("--blocks",type=Path)
    p.add_argument("--arm",action="append"); p.add_argument("--alpha",type=float,default=.05)
    a=p.parse_args()
    if not 0<a.alpha<.5:raise ValueError("expect one-sided significance level")
    rows=list(old_rows(a.old_zip) if a.old_zip else new_rows(a.blocks))
    out=report(rows,"word_wald_r2" if a.old_zip else "wald_64",a.alpha,a.arm)
    print(json.dumps({"exploratory": bool(a.old_zip) or not a.arm,
      "definition":"mean true TV(approx,target) minus TV(Wald,target) bounded below by mean [Wald(in R1 top5)-approx(in R1 top5)-Wald(abstain)]; conditional on valid coupling; context bootstrap, no automatic multiplicity correction",
      "arms":out},indent=2))
