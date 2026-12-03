"""Rebuild exactly the 64 by 32 cached Qwen-draft/GPT-2-target candidates, using root tables only."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile

# extract_rows sets all numerical and tokenizer thread counts to one before importing numpy.
from extract_rows import DEFAULT, HERE, digest, margin, np


def encode(row):
    return (json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode()


def inputs(main, earlier):
    frozen=main/"results/pro_screen/a1_cross"
    source=main/"results/local_runs/duet-partial-identification-goal-20261202"
    archive=main/"results/local_runs/pro-a1-cross/distributions.npz"
    lock=json.loads((frozen/"frozen_inputs.json").read_bytes())
    paths=[archive, frozen/"frozen_inputs.json", frozen/"documents.csv", frozen/"vocabulary.tsv.gz",
           source/"measure.py", source/"panel.json", earlier]
    hashes={p.name:digest(p) for p in paths}
    assert hashes["distributions.npz"]==lock["archive_sha256"] and hashes["documents.csv"]==lock["documents_sha256"]
    assert hashes["vocabulary.tsv.gz"]==lock["vocabulary_tsv_gz_sha256"]
    assert hashes[earlier.name]=="b2a5820e3e0c8f52c3d6371f95c5115d66077c62d92e14e9a0c81de05112cddf"
    spec=importlib.util.spec_from_file_location("frozen_duet_measure",source/"measure.py")
    original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
    panel=json.loads((source/"panel.json").read_bytes())["panels"]["qwen_native"]["rows"]
    assert len(panel)==64 and {p["doc"] for p in panel}==set(range(64))
    assert all(len(p["margin_top32"])==len(set(t for t,_ in p["margin_top32"]))==32 for p in panel)
    assert all([w for _,w in p["margin_top32"]]==sorted((w for _,w in p["margin_top32"]),reverse=True) for p in panel)
    ceiling=max(p["margin_top32"][-1][1] for p in panel)
    ranked=sorted(((-w,p["doc"],u) for p in panel for u,w in p["margin_top32"]))
    certified=sum(-neg>ceiling for neg,_,_ in ranked)
    assert len(ranked)==2048 and certified==436
    with gzip.open(frozen/"vocabulary.tsv.gz","rt") as stream:
        vocab=[{"uid":int(r["union_id"]),"raw":bytes.fromhex(r["bytes_hex"]),
                "gpt2":r["gpt2_ids"],"qwen":r["qwen_ids"]}
               for r in csv.DictReader(stream,delimiter="\t") if r["label_kind"]=="bytes"]
    with (frozen/"documents.csv").open() as stream: docs=list(csv.DictReader(stream))
    assert [int(d["doc"]) for d in docs]==list(range(64))
    return archive,original,docs,vocab,ranked,ceiling,certified,lock,hashes


def build(archive, original, docs, vocab, ranked, lock):
    meta=lock["per_source"]["p"]
    tokenizer=original.cache_tokenizer("gpt2",meta)
    target,words,native,idx,parse,_=original.make_parser(vocab,"gpt2","native",tokenizer)
    native_index={n:i for i,n in enumerate(native)}
    queries=defaultdict(list)
    for rank,(neg,doc,u) in enumerate(ranked,1):
        queries[doc].append((rank,-neg,native_index[u]))
    source=[r for r in vocab if r["qwen"]]
    src_bytes=[r["raw"] for r in source]
    src_paths=[parse(word) for word in src_bytes]
    first_token=np.array([p[0] for p in src_paths])
    cols_d=np.array([r["uid"] for r in source])
    cols_t=np.array([r["uid"] for r in target])
    # Keep source-order indices for each parent to reproduce float64 additions within a child.
    relevant={u for entries in queries.values() for _,_,u in entries}
    extending=defaultdict(list)
    donors=[]
    for i,(word,path) in enumerate(zip(src_bytes,src_paths)):
        u=path[0]
        if len(path)>1:
            if u in relevant:extending[u].append((i,path[1]))
        elif len(word)>1:
            parents=[(idx[word[:k]],parse(word[k:])[0]) for k in range(len(word)-1,0,-1) if word[:k] in idx]
            if parents:donors.append((i,u,parents))
    donors.sort(key=lambda x:(-len(src_bytes[x[0]]),src_bytes[x[0]]))
    with np.load(archive,allow_pickle=False) as handle:
        target_roots,draft_roots=handle["p"],handle["q"]
    assert target_roots.shape==draft_roots.shape==(64,159937)
    hist_all=[]
    out=[]
    for doc,raw_doc in enumerate(docs):
        hist=tuple(tokenizer.encode(raw_doc["common_prefix"],add_special_tokens=False).ids)
        hist_hash=hashlib.sha256(np.asarray(hist,dtype="<i4").tobytes()).hexdigest()
        assert hist_hash==raw_doc["gpt2_input_ids_sha256"]
        hist_all.append(hist)
        p=target_roots[doc,cols_t];q=draft_roots[doc,cols_d]
        root=np.bincount(first_token,weights=q,minlength=len(words))
        accepted=np.minimum(root,p); need=np.maximum(0,p-root)
        selected={u for _,_,u in queries[doc]}
        inc=defaultdict(lambda:defaultdict(float))
        delta=defaultdict(float)
        for i,z,parents in donors:
            available=min(q[i],root[z]-p[z])
            if available<=0:continue
            for u,t in parents:
                mass=min(available,need[u])
                if mass>0:
                    if u in selected:
                        inc[u][t]+=mass
                        delta[u]+=mass
                    need[u]-=mass
                    available-=mass
                if available<=0:break
        for rank,expected,u in queries[doc]:
            old=defaultdict(float)
            for i,t in extending[u]:
                old[t]+=q[i]
            adds=inc[u]
            children=sorted((native[t],float(old.get(t,0.)),float(old.get(t,0.)+adds.get(t,0.)))
                            for t in old.keys() | adds.keys() if old.get(t,0.) or adds.get(t,0.))
            b=float(accepted[u]);A=float(b+delta[u])
            lo,hi=margin(children,b,A,delta[u]>0)
            assert abs(hi-lo-expected)<1e-12,(doc,native[u],hi-lo,expected)
            out.append({"A":A,"b":b,"delta":float(delta[u]),"baseline":"native","vocab_size":meta["output_head_rows"],
                        "old_path_mass":float(root[u]),"doc":doc,"u":native[u],"u_bytes_hex":words[u].hex(),
                        "children":children,"target":"gpt2","draft":"qwen","rank":rank,
                        "frozen_full_row_width":expected,"margin_min":lo,"margin_max":hi,
                        "root_native_ids_sha256":hist_hash,
                        "appended_native_ids_sha256":hashlib.sha256(np.asarray(hist+(native[u],),dtype="<i4").tobytes()).hexdigest()})
    assert len(set(hist_all))==64 and not (set(hist_all)&{x[:-1] for x in hist_all})
    return sorted(out,key=lambda r:r["rank"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=DEFAULT)
    p.add_argument("--earlier",type=Path,default=HERE/"rows.jsonl.gz")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    archive,original,docs,vocab,ranked,ceiling,certified,lock,hashes=inputs(args.source,args.earlier)
    rows=build(archive,original,docs,vocab,ranked,lock)
    assert len(rows)==2048 and len({(r["doc"],r["u"]) for r in rows})==2048
    assert {r["target"] for r in rows}=={"gpt2"} and {r["draft"] for r in rows}=={"qwen"}
    assert set(Counter(r["doc"] for r in rows).values())=={32}
    with gzip.open(args.earlier,"rb") as stream:
        # No forward-direction rows are parsed or reconstructed.
        old=[line for line in stream if b'"target":"gpt2"' in line]
    prefix=[encode(r) for r in rows[:192]]
    assert len(old)==192 and old==prefix, "reverse prefix is not byte-for-byte identical"
    args.out.mkdir(exist_ok=True,parents=True)
    dest=args.out/"reverse_top32_candidates.jsonl.gz"
    receipt=args.out/"reverse_top32_candidates.receipt.json"
    if dest.exists() or receipt.exists():raise FileExistsError("Use a fresh output directory")
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        body=Path(tmp)/"rows.gz"
        with body.open("xb") as raw, gzip.GzipFile(fileobj=raw,filename="",mtime=0,mode="wb") as z:
            for row in rows:z.write(encode(row))
        stats={"direction":"Qwen draft, GPT-2 target; native root retokenization","candidates":len(rows),
               "documents":64,"cached_rows_per_document":32,"real_successor_rows_observed":0,"model_calls":0,
               "worker_threads":1,"input_sha256":hashes,"output_bytes":body.stat().st_size,"output_sha256":digest(body),
               "prefix_reverse_192_all_fields_uncompressed_bytes_identical":True,
               "prefix_reverse_192_uncompressed_sha256":hashlib.sha256(b"".join(prefix)).hexdigest(),
               "rank_order":["descending frozen whole-row 5%-margin width","ascending doc","ascending GPT-2 native parent ID"],
               "certified_global_through_inclusive":certified,"rank_437_through_2048":"rank within the cached 64 by 32 candidate set",
               "max_any_unlisted_width_upper_bound":ceiling,"last_strictly_certified_width":-ranked[certified-1][0],
               "first_cached_only_width":-ranked[certified][0],"exposed_scalars":sum(len(r["children"]) for r in rows),
               "nonrecipient_rows":sum(r["delta"]==0 for r in rows),
               "max_frozen_whole_row_width_abs_difference":max(abs(r["margin_max"]-r["margin_min"]-r["frozen_full_row_width"]) for r in rows)}
        meta=Path(tmp)/"receipt.json";meta.write_text(json.dumps(stats,indent=2)+"\n")
        os.link(body,dest);os.link(meta,receipt)
    print(json.dumps({k:v for k,v in stats.items() if k!="input_sha256"}))

if __name__=="__main__":main()
