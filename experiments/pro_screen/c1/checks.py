"""Check the gated MLX execution path and freeze byte-identical inputs offline."""

import argparse
import gzip
import json
from pathlib import Path
import time

import mlx.core as mx
import numpy as np
from mlx_lm.models.qwen3_5 import Model, ModelArgs
from mlx_lm.utils import load_model

from gates import MODEL_PATH, _gate_context, score
from pairs import Pairs
from run import OUT, TEST_SEED, file_hash, write_json


def pair_manifest():
    t = time.monotonic()
    builder = Pairs()
    path = OUT / "qwen35_input_pairs.jsonl.gz"
    rows = [builder.make(TEST_SEED, i,24,48) for i in range(128)]
    with path.open("wb") as handle:
        with gzip.GzipFile(fileobj=handle,mode="wb",mtime=0) as out:
            for row in rows:
                fields = {k:row[k] for k in ("index","seed","gold","key","sha256","text","n_records","n_filler")}
                for name in ("pre","post"):
                    d=row[name]
                    fields[name]={"ids":d["ids"],"fact":d["fact"],
                                  "split_positions":np.flatnonzero(d["split"]).tolist()}
                out.write((json.dumps(fields,separators=(",",":"))+"\n").encode())
    meta = {"n":len(rows),"distinct_texts":len({r["sha256"] for r in rows}),
            "tokenizer_sha256":file_hash(MODEL_PATH/"tokenizer.json"),
            "gzip_sha256":file_hash(path),"wall_seconds":time.monotonic()-t,
            "tokens_pre_post":sorted({len(r["pre"]["ids"]) for r in rows}),
            "extra_postwrite_tokens":sorted({r["pre"]["fact"]-r["post"]["fact"] for r in rows}),
            "gold_counts":np.bincount([r["gold"] for r in rows]).tolist(),
            "checks":"Each pair decodes independently to identical original UTF-8, has the same ID multiset and total length, and moves the same word splits across the target fact."}
    write_json(OUT/"qwen35_input_checks.json",meta)
    return meta


def random_model():
    mx.random.seed(717331)
    args=ModelArgs.from_dict({"model_type":"qwen3_5","text_config":{
        "model_type":"qwen3_5_text","hidden_size":128,"intermediate_size":192,
        "num_hidden_layers":4,"num_attention_heads":2,"num_key_value_heads":1,
        "head_dim":64,"vocab_size":512,"linear_num_value_heads":2,"linear_num_key_heads":2,
        "linear_key_head_dim":128,"linear_value_head_dim":128,"tie_word_embeddings":True,
        "full_attention_interval":4}})
    m=Model(args)
    m.set_dtype(mx.bfloat16)
    m.eval()
    return m


def gate_checks(checkpoint):
    start=time.monotonic()
    if checkpoint is None:
        model=random_model()
        tag="random_initialization_4_layers"
        source="Deterministic randomly initialized 4-layer Qwen3.5 graph; tests the pinned MLX code path only."
    else:
        assert list(checkpoint.glob("*.safetensors"))
        model,_=load_model(checkpoint)
        model.eval()
        tag="full_checkpoint"
        source=str(checkpoint)
    rng=np.random.default_rng(314201)
    paragraphs=["The map showed a stone bridge near the coast.","The ledger was filed on Tuesday.",
                "A watchmaker opened the workshop.","Market stalls lined the street.",
                "Different rows carry different colors.","The numbers had been copied twice.",
                "At night the harbor lights were visible.","Several trains stopped outside the city.",
                "By dawn only one letter remained.","A second table completed the directory."]
    tokenizer=Pairs(checkpoint).tok if checkpoint else None
    rows=[]
    for i,s in enumerate(paragraphs):
        vals=tokenizer.encode(s,add_special_tokens=False).ids if tokenizer else rng.integers(0,512,size=12+i).tolist()
        ids=mx.array([vals])
        native=model(ids)
        mx.eval(native)
        ones=mx.ones((*ids.shape,1),dtype=mx.float32)
        with _gate_context(ones,None,None,None,True) as records:
            hooked=model(ids)
            mx.eval(hooked)
            n_layers=len(records["totals"])
        d=float(mx.max(mx.abs(hooked.astype(mx.float32)-native.astype(mx.float32))).item())
        last, _ = score(model,[vals])
        readout=float(np.max(np.abs(last[0]-np.array(native[0,-1].astype(mx.float32)))))
        if not np.isfinite(d) or d!=0 or readout!=0:
            raise AssertionError({"max_abs_identity":d,"readout":readout})
        scales=(rng.random(len(vals))>.50)*.5+.5
        sc=[scales.tolist()]
        span=[(np.arange(len(vals))>=len(vals)//3).tolist()]
        aligned,diag=score(model,[vals],scales=sc,match_scope=span,capture=True)
        _,global_control=score(model,[vals],match_totals=diag["totals"],capture=True)
        _,span_control=score(model,[vals],match_totals=diag["scope_totals"],match_scope=span,capture=True)
        def match_error(x,y):
            return float(np.max(np.abs(x-y)/np.maximum(1,np.abs(y))))
        g=match_error(global_control["totals"],diag["totals"])
        w=match_error(span_control["scope_totals"],diag["scope_totals"])
        assert g<1e-5 and w<1e-5
        rows.append({"index":i,"tokens":len(vals),"gate_calls":n_layers,"identity_max_abs":d,
                     "last_projection_max_abs":readout,"nonidentity_max_abs":float(np.max(np.abs(aligned-last))),
                     "uniform_matched_max_relative_error":g,"span_matched_max_relative_error":w})
    meta={"source":source,"test":tag,"rows":rows,"wall_seconds":time.monotonic()-start,
          "logits_compared":"Every position and every vocabulary logit on ten inputs.",
          "dtype":"bfloat16 weights for random harness; native dtype for a full checkpoint."}
    write_json(OUT/f"gate_path_{tag}.json",meta)
    return meta


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("check",choices=("pairs","gates"))
    parser.add_argument("--checkpoint",type=Path)
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    print(json.dumps(pair_manifest() if args.check=="pairs" else gate_checks(args.checkpoint)),flush=True)
