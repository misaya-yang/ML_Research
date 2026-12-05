#!/usr/bin/env python3
"""Freeze another untouched CALM binary panel before any three-stage samples."""
import argparse
import json
from pathlib import Path

from native_binary_boolq_panel import OFFSETS,construct,digest
from native_binary_wall_panel import make as timed
from native_binary_service_panel import make as service
from native_binary_alpha275_panel import make as alpha275,pack,require

PIN="c43528ebb0b5ef2dd45437e0803a5342fb713dcbd54ebdbb4433aee413ac95fd"
PRIOR="e8bd4e5dbcb8cb5aa1d41a592163bf69db174fd7ee92999b85b7370184bc7187"
SEED="distinct-alpha275-three-stage-wide-v1"


def make(pages,old,wall,svc,earlier,calibration):
    am,ar=alpha275(pages,old,wall,svc,calibration)
    require(digest(earlier.read_bytes())==PRIOR and earlier.read_bytes()==am,
            "previous alpha275 input freeze changed")
    _,t=timed(pages,old)
    _,v=service(pages,old,wall)
    _,first=construct(pages)
    cohort=first+t+v+ar
    ids={r["id"] for r in cohort}
    digests={r["prompt_sha256"] for r in cohort}
    pre_ids={r["id"] for r in ar+v+t if "dev" in r["split"]}
    first_by_id={r["id"]:r for r in first if r["split"]=="dev"}
    unused={}
    for k in OFFSETS:
        for z in json.loads((pages/f"{k}.json").read_bytes())["rows"]:
            r=z["row"]
            passage=" ".join(r["passage"].split())
            q=" ".join(r["question"].split()).rstrip("?")+"?"
            if not passage or not q or len((passage+q).encode())>4500:
                continue
            f=digest((passage+"\n"+q).encode())
            yes=int(f[0],16)%2==0
            prompt=f'Read the passage and answer the question. {"A = yes; B = no." if yes else "A = no; B = yes."} Reply with one letter.\n\nPassage: {passage}\nQuestion: {q}\nAnswer:'
            u=f'boolq-validation-{z["row_idx"]}'
            d=digest(prompt.encode())
            if u in ids or d in digests:
                continue
            unused.setdefault(f,{"id":u,"split":"alpha275-three-heldout",
                                 "prompt":prompt,"prompt_sha256":d,
                                 "choice_order":"yes-no" if yes else "no-yes"})
    require(len(unused)==80,"unexpected change to the untouched source remainder")
    src=[x for x in json.loads(calibration.read_bytes())["contexts"]
         if x["id"] not in pre_ids and x["id"] in first_by_id]
    def rank(rows,target):
        return sorted(rows,key=lambda r:(abs(r["count_b"]/r["n"]-target),r["id"]))[:2]
    x=rank([r for r in src if .34<=r["interval"][0] and r["interval"][1]<=.415],.375)
    y=rank([r for r in src if .43<=r["interval"][0] and r["interval"][1]<=.57],.5)
    require(len(x)==len(y)==2,"four independent engineering source contexts unavailable")
    rows=[{**first_by_id[r["id"]],"split":"alpha275-three-dev"} for r in x+y]
    rows += [unused[k] for k in sorted(unused,key=lambda k:digest((SEED+k).encode()))[:32]]
    manifest={"stage":"prompt-freeze-only","holdout":32,"dev":4,
              "seed_scope":SEED,
              "earlier_panels":[digest(f.read_bytes()) for f in (old,wall,svc,earlier)],
              "preflight_source":digest(calibration.read_bytes()),
              "prompts":[{k:v for k,v in r.items() if k!="prompt"} for r in rows]}
    return pack(manifest),rows


def load(manifest,panel):
    raw=manifest.read_bytes()
    require(digest(raw)==PIN,"unrecognized three-stage alpha275 manifest")
    a=json.loads(raw)
    rows=[json.loads(x) for x in panel.read_text().splitlines() if x]
    require(len(rows)==len(a["prompts"])==len({r["id"] for r in rows})==36,"unexpected panel membership")
    for x,r in zip(a["prompts"],rows):
        require(x=={k:v for k,v in r.items() if k!="prompt"} and
                digest(r["prompt"].encode())==x["prompt_sha256"],"registered prompt bytes differ")
    require(sum(r["split"]=="alpha275-three-dev" for r in rows)==4 and
            sum(r["split"]=="alpha275-three-heldout" for r in rows)==32,"wrong study split")
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("pages","old","wall","service","earlier","calibration","manifest","panel"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    m,x=make(a.pages,a.old,a.wall,a.service,a.earlier,a.calibration)
    a.manifest.write_bytes(m)
    a.panel.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in x))
    print(digest(m))
