"""Reconstruct selected depth-two proposal coefficients from the frozen root arrays. CPU, no network/model."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
from statistics import median

import numpy as np


HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parent / "ICML_2027"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def margin(terms, b, A, received):
    gamma = .05
    old_sum = sum(c for _, c, _ in terms)
    if not received:
        return -gamma*min(b, old_sum), 0.
    lower = upper = 0.
    for _, c, cp in terms:
        def h(x):
            return min(cp,A*x) - (1+gamma)*min(c,b*x)
        lower += min(0., h(c/b)) if b else 0.
        upper += max(0., h(cp/A))
    return lower, upper


def extract(model_source, model_target, vocab, arrays, docs, requested, lock, original):
    src, dst = model_source, model_target
    meta = lock["per_source"]["p" if dst=="gpt2" else "q"]
    tok = original.cache_tokenizer(dst, meta)
    target, words, native, byte_index, parse, _ = original.make_parser(vocab,dst,"native",tok)
    out_size = meta["output_head_rows"]
    roots = []
    for row in docs:
        ids = tuple(tok.encode(row["common_prefix"],add_special_tokens=False).ids)
        expected = row[dst+"_input_ids_sha256"]
        if hashlib.sha256(np.asarray(ids,dtype="<i4").tobytes()).hexdigest() != expected:
            raise ValueError("Wrong native root history")
        roots.append(ids)
    if len(set(roots))!=len(roots) or set(roots)&{x[:-1] for x in roots}:
        raise ValueError("Duplicate root history or root/child alias")
    pc = np.array([r["uid"] for r in target])
    source = [r for r in vocab if r[src]]
    source_bytes = [r["raw"] for r in source]
    qc = np.array([r["uid"] for r in source])
    paths = [parse(s) for s in source_bytes]
    initial = np.array([path[0] for path in paths])
    extending = [i for i,path in enumerate(paths) if len(path)>1]
    pair_keys = sorted({paths[i][:2] for i in extending})
    pair_position = {pair:j for j,pair in enumerate(pair_keys)}
    old_pair = np.array([pair_position[paths[i][:2]] for i in extending],dtype=np.int64)
    old_by_parent = defaultdict(list)
    for j,(u,t) in enumerate(pair_keys):
        old_by_parent[u].append((t,j))
    donors = []
    for i,(s,path) in enumerate(zip(source_bytes,paths)):
        if len(path)==1 and len(s)>1:
            parents=[(byte_index[s[:k]],parse(s[k:])[0]) for k in range(len(s)-1,0,-1) if s[:k] in byte_index]
            if parents:
                donors.append((i,path[0],parents))
    donors.sort(key=lambda item:(-len(source_bytes[item[0]]),source_bytes[item[0]]))
    internal_id = {nid:i for i,nid in enumerate(native)}
    tasks = defaultdict(list)
    for query in requested:
        tasks[int(query["doc"])].append(query)
    result=[]
    for doc, queries in sorted(tasks.items()):
        p = arrays[dst][doc,pc]
        q = arrays[src][doc,qc]
        root = np.bincount(initial,weights=q,minlength=len(words))
        b = np.minimum(root,p)
        need = np.maximum(0,p-root)
        additions=defaultdict(lambda:defaultdict(float))
        delta=defaultdict(float)
        for i,z,parents in donors:
            available=min(q[i],root[z]-p[z])
            if available<=0:
                continue
            for u,t in parents:
                amount=min(available,need[u])
                if amount>0:
                    additions[u][t]+=amount
                    delta[u]+=amount
                    need[u]-=amount
                    available-=amount
                if available<=0:
                    break
        # Same order, arrays, and numpy accumulation as measure.py.
        old = np.bincount(old_pair,weights=q[extending],minlength=len(pair_keys))
        for query in queries:
            parent=int(query["target_native_id"])
            u=internal_id[parent]
            if words[u].hex()!=query["bytes_hex"]: raise ValueError("Parent/native byte mismatch")
            props={t:float(old[j]) for t,j in old_by_parent[u]}
            added=additions[u]
            children=sorted((native[t], props.get(t,0.), props.get(t,0.)+float(added.get(t,0.)))
                            for t in (props.keys() | added.keys()) if props.get(t,0.) or added.get(t,0.))
            A=float(b[u]+delta[u])
            lo,hi=margin(children,float(b[u]),A,delta[u]>0)
            expected=float(query["five_percent_margin_width"])
            if abs(hi-lo-expected)>1e-12: raise ValueError(("Frozen row width mismatch",dst,parent,doc,lo,hi,expected))
            hist=roots[doc]+(parent,)
            row={"target":dst,"draft":src,"baseline":"native","doc":doc,"rank":int(query["global_rank"]),
                 "u":parent,"u_bytes_hex":words[u].hex(),"b":float(b[u]),"A":A,"delta":float(delta[u]),
                 "vocab_size":out_size,"children":children,
                 "old_path_mass":float(root[u]),"frozen_full_row_width":expected,
                 "margin_min":lo,"margin_max":hi,
                 "root_native_ids_sha256":docs[doc][dst+"_input_ids_sha256"],
                 "appended_native_ids_sha256":hashlib.sha256(np.asarray(hist,dtype="<i4").tobytes()).hexdigest()}
            result.append(row)
    result.sort(key=lambda r:r["rank"])
    expected_ranks = sorted(int(query["global_rank"]) for query in requested)
    assert len(set(expected_ranks)) == len(expected_ranks)
    assert [r["rank"] for r in result] == expected_ranks
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=DEFAULT);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root=a.source
    evidence=root/"results/local_runs/duet-partial-identification-goal-20261202"
    frozen=root/"results/pro_screen/a1_cross"
    archive=root/"results/local_runs/pro-a1-cross/distributions.npz"
    inputs={x.name:digest(x) for x in (archive,frozen/"vocabulary.tsv.gz",frozen/"documents.csv",
                        evidence/"measure.py",evidence/"next_queries.tsv",evidence/"query_rows.tsv.gz",frozen/"frozen_inputs.json")}
    lock=json.loads((frozen/"frozen_inputs.json").read_bytes())
    assert inputs["distributions.npz"]==lock["archive_sha256"] and inputs["vocabulary.tsv.gz"]==lock["vocabulary_tsv_gz_sha256"]
    assert inputs["documents.csv"]==lock["documents_sha256"]
    original_spec=importlib.util.spec_from_file_location("frozen_duet_measure",evidence/"measure.py")
    original=importlib.util.module_from_spec(original_spec);original_spec.loader.exec_module(original)
    with gzip.open(frozen/"vocabulary.tsv.gz","rt") as f:
        vocab=[{"uid":int(r["union_id"]),"raw":bytes.fromhex(r["bytes_hex"]),"gpt2":r["gpt2_ids"],"qwen":r["qwen_ids"]}
               for r in csv.DictReader(f,delimiter="\t") if r["label_kind"]=="bytes"]
    with (frozen/"documents.csv").open() as f: docs=list(csv.DictReader(f))
    with (evidence/"next_queries.tsv").open() as f: planned=list(csv.DictReader(f,delimiter="\t"))
    with np.load(archive,allow_pickle=False) as f:
        arrays={"gpt2":f["p"],"qwen":f["q"]}
        assert arrays["gpt2"].shape==arrays["qwen"].shape==(64,159937)
        shapes={key:list(f[key].shape) for key in f.files}
    rows=[]
    for src,dst in (("gpt2","qwen"),("qwen","gpt2")):
        rows.extend(extract(src,dst,vocab,arrays,docs,[r for r in planned if r["target"]==dst],lock,original))
    a.out.mkdir(parents=True,exist_ok=True)
    output=a.out/"rows.jsonl.gz"
    with output.open("xb") as raw, gzip.GzipFile(fileobj=raw,filename="",mtime=0,mode="wb") as stream:
        for r in rows: stream.write((json.dumps(r,separators=(",",":"),sort_keys=True)+"\n").encode())
    report={"inputs_sha256":inputs,"root_array_shapes":shapes,"output_sha256":digest(output),
            "rows":len(rows),"float_encoding":"JSON numeric values round trip to the source-derived Python float64",
            "native_children_columns":["t","c","cprime"],"chunks":{},"real_successor_rows_observed":0}
    for target,nm in (("qwen",17),("gpt2",148)):
        for n in (1,nm,192):
            chosen=[r for r in rows if r["target"]==target and r["rank"]<=n]
            sizes=[len(r["children"]) for r in chosen]
            report["chunks"][f"{target}/{n}"]={"rows":n,"distinct_docs":len({r["doc"] for r in chosen}),
                   "exposed_scalars":sum(sizes),"full_output_coordinates":n*chosen[0]["vocab_size"],
                   "range_exposed_per_row":[min(sizes),max(sizes)],"median_exposed":median(sizes),
                   "nonrecipient_rows":sum(r["delta"]==0 for r in chosen),
                   "max_frozen_width_difference":max(abs(r["margin_max"]-r["margin_min"]-r["frozen_full_row_width"]) for r in chosen)}
    with (a.out/"receipt.json").open("x") as f: json.dump(report,f,indent=2);f.write("\n")
    print(json.dumps(report["chunks"]))


if __name__=="__main__":
    main()
