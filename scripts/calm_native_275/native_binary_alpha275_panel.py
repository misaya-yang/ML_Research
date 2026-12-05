#!/usr/bin/env python3
"""Freeze a physically distinct alpha-11/4 native panel, without new model data."""
import argparse
import json
from pathlib import Path

from native_binary_boolq_panel import OFFSETS,construct,digest
from native_binary_service_panel import make as service
from native_binary_wall_panel import make as clock_panel

SOURCE="55aab88a687ce55865d865d1cd4835587a68db5eeac1f1e1859d07138b682b60"
WALL="2317ce85a21d74b0c24cb3eee47bf7e6f50aff6527626ce7770a3b969e2f1200"
SERVICE="6386e09cabee9964b9e407002355c579403b0d705a59195fe7233ef54631b1bc"
REFERENCE="8b80357ed6b8bfd4ded2d218f20c72404e73951886f8499f922ad21f65c538fa"
SEED="new32-alpha275-timing-predictive-bands-v1"
PIN="e8bd4e5dbcb8cb5aa1d41a592163bf69db174fd7ee92999b85b7370184bc7187"


def pack(x):
    return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()


def require(flag, text):
    if not flag:
        raise ValueError(text)


def make(pages,old,wall,svc,calibration):
    args=(old,wall,svc,calibration)
    require(tuple(digest(a.read_bytes()) for a in args)==(SOURCE,WALL,SERVICE,REFERENCE),
            "one of the prior immutable panels changed")
    _, oldd=construct(pages)
    wallm,walld=clock_panel(pages,old)
    svcm,svcd=service(pages,old,wall)
    require(pack(wallm)==wall.read_bytes() and svcm==svc.read_bytes(),
            "earlier frozen panels cannot be reconstructed")
    combined=oldd+walld+svcd
    used={r["id"] for r in combined}
    known={r["prompt_sha256"] for r in combined}
    old_lookup={r["id"]:r for r in oldd if r["split"]=="dev"}
    fresh={}
    for j in OFFSETS:
        for z in json.loads((pages/f"{j}.json").read_bytes())["rows"]:
            r=z["row"]
            q=" ".join(r["question"].split()).rstrip("?")+"?"
            p=" ".join(r["passage"].split())
            if not p or not q or len((p+q).encode())>4500:
                continue
            key=digest((p+"\n"+q).encode())
            yes=int(key[0],16)%2==0
            t=f'Read the passage and answer the question. {"A = yes; B = no." if yes else "A = no; B = yes."} Reply with one letter.\n\nPassage: {p}\nQuestion: {q}\nAnswer:'
            uid=f'boolq-validation-{z["row_idx"]}'
            sha=digest(t.encode())
            if uid in used or sha in known:
                continue
            fresh.setdefault(key,{"id":uid,"split":"alpha275-fresh-holdout","prompt":t,
                                  "prompt_sha256":sha,"choice_order":"yes-no" if yes else "no-yes"})
    require(len(fresh)==112,"independent holdout source unexpectedly changed")
    raw=json.loads(calibration.read_bytes())["contexts"]
    dev=[v for v in raw if v["interval"][0]>=.43 and v["interval"][1]<=.57]
    require(len(dev)==21 and set(v["id"] for v in dev)<=set(old_lookup),
            "known engineering calibration selection changed")
    ranks=sorted(dev,key=lambda v:(abs(v["count_b"]*2-v["n"]),v["id"]))[:4]
    pre=[{**old_lookup[x["id"]],"split":"alpha275-unscored-dev"} for x in ranks]
    test=[fresh[k] for k in sorted(fresh,key=lambda k:digest((SEED+k).encode()))[:32]]
    rows=pre+test
    manifest={"stage":"input_freeze_only_no_dispatch","source_panels":[SOURCE,WALL,SERVICE],
              "preflight_source":REFERENCE,"seed_scope":SEED,"dev":4,"holdout":32,
              "prompts":[{k:v for k,v in row.items() if k!="prompt"} for row in rows]}
    return pack(manifest),rows


def load(manifest,panel):
    raw=manifest.read_bytes()
    require(digest(raw)==PIN,"invalid alpha275 input registration")
    a=json.loads(raw)
    rows=[json.loads(x) for x in panel.read_text().splitlines() if x]
    require(len(rows)==len(a["prompts"])==len({r["id"] for r in rows})==36,"wrong panel size or duplicates")
    for x,r in zip(a["prompts"],rows):
        require(x=={k:v for k,v in r.items() if k!="prompt"} and digest(r["prompt"].encode())==x["prompt_sha256"],
                "panel record differs from frozen registration")
    require(sum(x["split"]=="alpha275-unscored-dev" for x in rows)==4 and
            sum(x["split"]=="alpha275-fresh-holdout" for x in rows)==32,"wrong panel splits")
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("pages","old","wall","service","calibration","manifest","panel"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    m,r=make(a.pages,a.old,a.wall,a.service,a.calibration)
    a.manifest.write_bytes(m)
    a.panel.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in r))
    print(digest(m))
