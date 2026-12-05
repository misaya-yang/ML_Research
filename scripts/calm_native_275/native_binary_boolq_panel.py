"""Freeze six nonoverlapping public BoolQ validation windows.

Gold answers are discarded. This is a native two-action source panel, not
a benchmark of question-answer accuracy. Only prompt hashes are publishable
in the experiment manifest; the model caller receives a separate JSONL.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = "https://datasets-server.huggingface.co/rows?dataset=google%2Fboolq&config=default&split=validation"
OFFSETS = (0,600,1200,1800,2400,3000)
DEV = 48
EVAL = 384
SEED = "icml-oral-boolq-two-token-v1"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def construct(pages):
    source={}
    by_hash={}
    for offset in OFFSETS:
        data=(pages/f"{offset}.json").read_bytes()
        rows=json.loads(data)["rows"]
        if len(rows)!=100 or [row["row_idx"] for row in rows]!=list(range(offset,offset+100)):
            raise ValueError("source must preserve canonical validation row IDs")
        for x in rows:
            row=x["row"]
            question=" ".join(row["question"].split()).rstrip("?")+"?"
            passage=" ".join(row["passage"].split())
            if not passage or not question or len((passage+question).encode())>4500:
                continue
            identity=digest((passage+"\n"+question).encode())
            if identity not in by_hash:
                by_hash[identity]=len(source)
                source[identity]=(x["row_idx"],question,passage)
    order=sorted(source,key=lambda h:digest((SEED+h).encode()))
    if len(order)<DEV+EVAL:
        raise ValueError("not enough unique bounded records")
    prompts=[]; table=[]
    for j,h in enumerate(order[:DEV+EVAL]):
        idx,question,passage=source[h]
        yes_first=int(h[0],16)%2==0
        mapping="A = yes; B = no." if yes_first else "A = no; B = yes."
        prompt=f"Read the passage and answer the question. {mapping} Reply with one letter.\n\nPassage: {passage}\nQuestion: {question}\nAnswer:"
        item=dict(id=f"boolq-validation-{idx}",split="dev" if j<DEV else "evaluation",
                  prompt_sha256=digest(prompt.encode()),choice_order="yes-no" if yes_first else "no-yes")
        table.append(item)
        prompts.append({**item,"prompt":prompt})
    out={"dataset":"google/boolq","split":"validation","urls":[f"{ROOT}&offset={i}&length=100" for i in OFFSETS],
         "selection":"content-hash order, dedup, <=4500 bytes before prompt; no gold label or model output used",
         "seed":SEED,"n_unique_eligible":len(source),"dev":DEV,"evaluation":EVAL,"prompts":table}
    return out,prompts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pages",type=Path)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--panel",type=Path,required=True)
    p.add_argument("--freeze",action="store_true")
    a=p.parse_args()
    out,prompts=construct(a.pages)
    text=json.dumps(out,sort_keys=True,indent=2)+"\n"
    if a.freeze:
        a.manifest.write_text(text)
    elif a.manifest.read_text()!=text:
        raise ValueError("reconstructed panel disagrees with pinned manifest")
    a.panel.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in prompts))
    print(json.dumps({"dev":DEV,"evaluation":EVAL,"manifest_sha256":digest(text.encode())},sort_keys=True))


if __name__=="__main__":
    main()
