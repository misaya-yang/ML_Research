"""Offline, staged C1 screen. Paths are local and never resolved through a Hub."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import time

import mlx.core as mx
import numpy as np
from mlx_lm.utils import load_model

from gates import MODEL_PATH, MODEL_REVISION, score
from pairs import COLORS, Pairs, masks


BASE = Path(__file__).resolve().parents[3]
OUT = BASE / "results/pro_screen/c1"
CONTROL = BASE / "results/local_runs/ancestry-budget-20261125/models/qwen3-1.7b-4bit"
CONTROL_REV = "3b1b1768f8f8cf8351c712464f906e86c2b8269e"
DEV_SEED = 473921
LAMBDA_SEED = 628207
TEST_SEED = 960227


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def rows_to_jsonl(path, rows):
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def summarize(rows):
    names = list(rows[0]["scores"])
    out = {}
    for name in names:
        scores = [r["scores"][name] for r in rows]
        out[name] = {
            "hits": sum(x["correct"] for x in scores),
            "accuracy": float(np.mean([x["correct"] for x in scores])),
            "unrestricted_accuracy": float(np.mean([x["greedy_correct"] for x in scores])),
            "mean_gold_margin": float(np.mean([x["margin"] for x in scores])),
            "mean_gold_logprob": float(np.mean([x["logprob"] for x in scores])),
        }
    return out


def paired(rows, first, second, key="correct"):
    d = np.array([float(r["scores"][first][key])-float(r["scores"][second][key]) for r in rows])
    rng = np.random.default_rng(811039)
    ci = np.quantile(rng.choice(d, size=(10000, len(d))).mean(axis=1), [.025,.975]).tolist()
    return {"mean": float(d.mean()), "ci95_row_bootstrap": ci,
            "first_higher": int((d>0).sum()), "second_higher": int((d<0).sum())}


def describe(model_path, tag):
    return {"name": tag, "checkpoint": str(model_path), "revision":
            CONTROL_REV if tag == "attention_control" else MODEL_REVISION,
            "weight_sha256": {p.name:file_hash(p) for p in sorted(model_path.glob("*.safetensors"))},
            "tokenizer_sha256": file_hash(model_path / "tokenizer.json"),
            "hardware": mx.device_info(), "platform": platform.platform(),
            "packages": {x:importlib.metadata.version(x) for x in ("mlx", "mlx-lm", "tokenizers","numpy")},
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "batch": "equal-length, unpadded, max 4 items; no reused prefix or KV cache",
            "candidate_labels": COLORS, "code_sha256": {p.name:file_hash(p) for p in
            (Path(__file__), Path(__file__).with_name("gates.py"), Path(__file__).with_name("pairs.py"))}}


def evaluate(model, pairs, seed, records, filler, n, stage, lam=None):
    start = time.monotonic()
    examples = [pairs.make(seed, i, records, filler) for i in range(n)]
    rows = []
    for e in examples:
        row = {k:e[k] for k in ("index","seed","n_records","n_filler","key","gold","sha256")}
        row["length"] = len(e["pre"]["ids"])
        row["pre_fact"] = e["pre"]["fact"]
        row["post_fact"] = e["post"]["fact"]
        row["scores"] = {}
        rows.append(row)
    conditions = [("native","native","stock"),("blank","blank","stock")]
    if stage != "difficulty":
        conditions.extend((v,v,"stock") for v in ("pre","post"))
    if stage == "lambda":
        conditions.extend((f"post_aligned_{l}", "post", l) for l in (0.5,1.0))
    elif stage == "gate_test":
        conditions.extend((f"{v}_{mode}",v,mode) for v in ("pre","post")
                          for mode in ("aligned","uniform","shuffled","span_uniform"))
    reference = {}
    timing = {}
    for name, variant, mode in conditions:
        t = time.monotonic()
        groups = defaultdict(list)
        for i,e in enumerate(examples):
            groups[len(e[variant]["ids"])].append(i)
        for indices in groups.values():
            for lo in range(0,len(indices),4):
                ix = indices[lo:lo+4]
                batch = [examples[i] for i in ix]
                data = [b[variant] for b in batch]
                kwargs = {"readout":True}
                if stage == "gate_test" and variant in ("pre","post"):
                    kwargs.update(capture=True, age_mask=[d["age"] for d in data])
                if mode in ("aligned","shuffled") or isinstance(mode,float):
                    l = mode if isinstance(mode,float) else lam
                    kwargs["scales"] = [masks(b, variant, l, mode=="shuffled") for b in batch]
                if mode in ("aligned","span_uniform"):
                    kwargs["match_scope"] = [d["span"] for d in data]
                rkey = (variant, tuple(ix))
                if mode in ("uniform","span_uniform"):
                    field = "totals" if mode == "uniform" else "scope_totals"
                    kwargs["match_totals"] = reference[rkey][field]
                logits, diag = score(model,[d["ids"] for d in data],pairs.colors,**kwargs)
                if mode == "aligned":
                    reference[rkey] = {k:diag[k] for k in ("totals","scope_totals")}
                for j,i in enumerate(ix):
                    gold = rows[i]["gold"]
                    ls = logits[j]
                    best = int(ls.argmax())
                    alternatives = np.delete(ls, gold)
                    result = {"logits": ls.tolist(), "answer": best, "correct": int(best == gold),
                              "margin": float(ls[gold] - alternatives.max()),
                              "greedy_token": int(diag["greedy_ids"][j]),
                              "greedy_correct": int(diag["greedy_ids"][j] == pairs.colors[gold]),
                              "logprob": float(ls[gold]-diag["log_partition"][j])}
                    if "age_totals" in diag:
                        result["mean_postwrite_logretention"] = float(diag["age_totals"][:,j].mean())
                    if mode in ("uniform","span_uniform"):
                        target = reference[rkey][field][:,j]
                        diff = np.abs(diag[field][:,j]-target) / np.maximum(1,np.abs(target))
                        result["max_matched_relative_error"] = float(diff.max())
                    rows[i]["scores"][name] = result
        timing[name] = time.monotonic()-t
    return rows, {"wall_seconds":time.monotonic()-start, "condition_seconds":timing}


def prepare(model, pairs, name):
    results = []
    # Only native and missing-evidence accuracy influence the choice of task difficulty.
    for records,filler in ((8,24),(24,48),(64,64),(120,96)):
        rows,timing = evaluate(model,pairs,DEV_SEED,records,filler,16,"difficulty")
        scores = summarize(rows)
        path = OUT/f"{name}_dev_{records}.jsonl"
        rows_to_jsonl(path,rows)
        results.append({"records":records,"filler":filler,"scores":scores,**timing})
        print("dev",name,records,json.dumps(scores),flush=True)
    eligible = [x for x in results if .25 <= x["scores"]["native"]["accuracy"] <= .9375
                and x["scores"]["native"]["accuracy"]-x["scores"]["blank"]["accuracy"]>=.1875]
    choice = min(eligible,key=lambda x:(abs(x["scores"]["native"]["accuracy"]-.70), x["records"])) if eligible else None
    write_json(OUT/f"{name}_dev.json",{"seed":DEV_SEED,"results":results,"selected":choice})
    return choice


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=("attention_control","qwen35"))
    parser.add_argument("phase", choices=("dev","test"))
    parser.add_argument("--model-dir",type=Path)
    args=parser.parse_args()
    p = args.model_dir or (CONTROL if args.name=="attention_control" else MODEL_PATH)
    if not list(p.glob("*.safetensors")):
        raise SystemExit(f"Complete local weights required at {p}")
    OUT.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    model,_=load_model(p)
    model.eval()
    pairs=Pairs(p)
    name=args.name
    if args.phase=="dev":
        selection=prepare(model,pairs,name)
        if selection is None:
            print("No eligible native readout. Stop.",flush=True)
            return
        n = 64 if name=="attention_control" else 128
        lock={**describe(p,name),"test_seed":TEST_SEED,"records":selection["records"],
              "filler":selection["filler"],"n":n,"lambda":None,
              "readout":"Unmodified next-token logits, main accuracy among eight colors; unrestricted accuracy and gold margin secondary.",
              "primary":"Accuracy(pre split) - accuracy(post split), paired by generated document.",
              "target_gates":"Advance only with initial gap >= .05 and aligned recovery >= 50%, including a gain on the damaged arm. Gap < .02 stops. An effect reproduced by uniform matching does not identify word alignment.",
              "control_role":"Attention control tests competing tokenization and positional mechanisms, independent of the hybrid checkpoint.",
              "development_wall_seconds":time.monotonic()-start}
        if name=="qwen35":
            dev,t = evaluate(model,pairs,LAMBDA_SEED,lock["records"],lock["filler"],24,"lambda")
            rows_to_jsonl(OUT/"qwen35_dev_lambda.jsonl",dev)
            summaries=summarize(dev)
            choices={0.0:"post",0.5:"post_aligned_0.5",1.0:"post_aligned_1.0"}
            lock["lambda"]=max(choices,key=lambda l:(summaries[choices[l]]["mean_gold_margin"],-l))
            lock["lambda_choice"]={"seed":LAMBDA_SEED,"scores":summaries,**t}
        write_json(OUT/f"{name}_lock.json",lock)
    else:
        lock=json.loads((OUT/f"{name}_lock.json").read_text())
        assert lock["tokenizer_sha256"]==file_hash(p/"tokenizer.json")
        mode="control_test" if name=="attention_control" else "gate_test"
        rows,t=evaluate(model,pairs,lock["test_seed"],lock["records"],lock["filler"],lock["n"],mode,lock["lambda"])
        rows_to_jsonl(OUT/f"{name}_test.jsonl",rows)
        out={"n":len(rows),"scores":summarize(rows),"paired":{},"lock_sha256":file_hash(OUT/f"{name}_lock.json"),
             "total_wall_seconds_including_load":time.monotonic()-start,"peak_mlx_bytes":mx.get_peak_memory(),**t}
        for cname,a,b in (("pre_minus_post","pre","post"),("native_minus_blank","native","blank")):
            out["paired"][cname]={key:paired(rows,a,b,key) for key in ("correct","margin","greedy_correct")}
        if name=="qwen35":
            for mode in ("aligned","uniform","shuffled","span_uniform"):
                out["paired"][f"{mode}_gap"]=paired(rows,"pre_"+mode,"post_"+mode)
                out["paired"][f"{mode}_post_gain"]=paired(rows,"post_"+mode,"post")
        write_json(OUT/f"{name}_test.json",out)
        print(json.dumps(out),flush=True)


if __name__=="__main__":
    main()
