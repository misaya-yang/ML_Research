#!/usr/bin/env python3
"""32 fresh BoolQ service contexts; both old holdouts irrevocably excluded."""
import argparse
import json
from pathlib import Path

from native_binary_boolq_panel import digest,construct,OFFSETS
from native_binary_wall_panel import make as timing

SOURCE="55aab88a687ce55865d865d1cd4835587a68db5eeac1f1e1859d07138b682b60"
WALL="2317ce85a21d74b0c24cb3eee47bf7e6f50aff6527626ce7770a3b969e2f1200"
PIN="6386e09cabee9964b9e407002355c579403b0d705a59195fe7233ef54631b1bc"
SEED="calm-service-matched-four-independent-v1"


def make(pages,old,wall):
    if digest(old.read_bytes())!=SOURCE or digest(wall.read_bytes())!=WALL:
        raise ValueError("changed earlier panel registries")
    oldmeta,oldd=construct(pages)
    wallmeta,walld=timing(pages,old)
    if (json.dumps(wallmeta,sort_keys=True,indent=2)+"\n").encode()!=wall.read_bytes():
        raise ValueError("cannot reconstruct original timing panel")
    used={r["id"] for r in oldd+walld}
    content={r["prompt_sha256"] for r in oldd+walld}
    extra={}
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
            if uid in used or sha in content:
                continue
            extra.setdefault(key,{"id":uid,"split":"service-heldout","prompt":t,"prompt_sha256":sha,
                                 "choice_order":"yes-no" if yes else "no-yes"})
    if len(extra)!=144:
        raise ValueError("panel remainder changed")
    dev=[{**x,"split":"service-unscored-dev"} for x in walld[:4]]
    held=[extra[j] for j in sorted(extra,key=lambda k:digest((SEED+k).encode()))[:32]]
    rows=dev+held
    m={"phase":"frozen_inputs_only_not_dispatch","earlier_manifests":[SOURCE,WALL],
       "seed":SEED,"scored":32,"unscored":4,"prompts":[{k:v for k,v in x.items() if k!="prompt"} for x in rows]}
    return (json.dumps(m,sort_keys=True,indent=2)+"\n").encode(),rows


def load(manifest,panel):
    raw=manifest.read_bytes()
    if digest(raw)!=PIN:
        raise ValueError("unapproved independent service panel")
    m=json.loads(raw)
    if m["earlier_manifests"]!=[SOURCE,WALL]:
        raise ValueError("provenance changed")
    rows=[json.loads(l) for l in panel.read_text().splitlines() if l]
    assert len(rows)==len(m["prompts"])==36 and len({r["id"] for r in rows})==36
    for a,b in zip(m["prompts"],rows):
        if {k:v for k,v in b.items() if k!="prompt"}!=a or digest(b["prompt"].encode())!=a["prompt_sha256"]:
            raise ValueError("unexpected prompt or manifest fields")
    assert sum(r["split"]=="service-unscored-dev" for r in rows)==4
    assert sum(r["split"]=="service-heldout" for r in rows)==32
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("pages","old","wall","manifest","panel"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    m,r=make(a.pages,a.old,a.wall)
    a.manifest.write_bytes(m)
    a.panel.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in r))
    print(digest(m))
