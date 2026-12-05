#!/usr/bin/env python3
"""Freeze untouched BoolQ IDs outside the original 48+384, without results/gold."""
import argparse
import json
from pathlib import Path

from native_binary_boolq_panel import OFFSETS, construct, digest

SEED="native-calm-binary-wall-independent-v1"
K=24
ORIGINAL_SHA="55aab88a687ce55865d865d1cd4835587a68db5eeac1f1e1859d07138b682b60"


def make(pages, old):
    old_bytes=old.read_bytes()
    if digest(old_bytes)!=ORIGINAL_SHA:
        raise ValueError("wrong original CALM registry")
    a,original=construct(pages)
    if (json.dumps(a,sort_keys=True,indent=2)+"\n").encode()!=old_bytes:
        raise ValueError("source pages do not reconstruct the original")
    ids={x["id"] for x in original}
    hashes={x["prompt_sha256"] for x in original}
    extra={}
    for offset in OFFSETS:
        doc=json.loads((pages/f"{offset}.json").read_bytes())["rows"]
        for r in doc:
            row=r["row"]
            question=" ".join(row["question"].split()).rstrip("?")+"?"
            passage=" ".join(row["passage"].split())
            if not passage or not question or len((passage+question).encode())>4500:
                continue
            h=digest((passage+"\n"+question).encode())
            yes=int(h[0],16)%2==0
            mapping="A = yes; B = no." if yes else "A = no; B = yes."
            prompt=f"Read the passage and answer the question. {mapping} Reply with one letter.\n\nPassage: {passage}\nQuestion: {question}\nAnswer:"
            sha=digest(prompt.encode())
            pid=f"boolq-validation-{r['row_idx']}"
            if pid in ids or sha in hashes:
                continue
            extra.setdefault(h,{"id":pid,"split":"timing-heldout","prompt_sha256":sha,
                        "choice_order":"yes-no" if yes else "no-yes","prompt":prompt})
    if len(extra)!=168:
        raise ValueError("eligibility/dedup drift")
    chosen=[extra[h] for h in sorted(extra,key=lambda x:digest((SEED+x).encode()))[:K]]
    assert len({x["id"] for x in chosen})==K
    warm=[{**x,"split":"timing-unscored-dev"} for x in original[:4]]
    rows=warm+chosen
    return {"source_original_manifest_sha256":ORIGINAL_SHA,"seed":SEED,
            "phase":"frozen_inputs_only_no_authority_to_launch",
            "cold_start_rounds_per_arm":0,"unscored_dev":4,"unopened_late_timing":K,
            "approach":"unused public BoolQ IDs outside both older panels; gold and outputs excluded",
            "prompts":[{k:v for k,v in o.items() if k!="prompt"} for o in rows]},rows


def load(manifest,panel,pin):
    raw=manifest.read_bytes()
    if digest(raw)!=pin:
        raise ValueError("unapproved timing panel manifest")
    p=json.loads(raw)
    if (p["unscored_dev"],p["unopened_late_timing"],p["source_original_manifest_sha256"])!=(4,24,ORIGINAL_SHA):
        raise ValueError("changed timing split")
    want=p["prompts"]
    got=[json.loads(t) for t in panel.read_text().splitlines() if t.strip()]
    if len(got)!=len(want) or len({r["id"] for r in got})!=28:
        raise ValueError("unexpected timing prompt coverage")
    for a,b in zip(want,got):
        if set(b)!=set(a)|{"prompt"} or any(a[k]!=b[k] for k in a) or digest(b["prompt"].encode())!=a["prompt_sha256"]:
            raise ValueError("source prompt bytes did not match registry")
    return got


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pages",type=Path)
    p.add_argument("original",type=Path)
    p.add_argument("manifest",type=Path)
    p.add_argument("panel",type=Path)
    a=p.parse_args(); m,rows=make(a.pages,a.original)
    raw=(json.dumps(m,sort_keys=True,indent=2)+"\n").encode()
    a.manifest.write_bytes(raw)
    a.panel.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows))
    load(a.manifest,a.panel,digest(raw))
    print(json.dumps({"timing_manifest_sha256":digest(raw),"timing_panel_sha256":digest(a.panel.read_bytes()),
                      "source_manifests":[ORIGINAL_SHA],"ids":len(rows)},sort_keys=True))
