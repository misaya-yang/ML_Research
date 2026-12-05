#!/usr/bin/env python3
"""Frozen BoolQ A/B provider for CALM-L; no allocation, warmup, or download.

Apply an action mask to each independent latent's first decoder position
BEFORE argmax, not to an existing emitted patch. This is a newly specified
binary provider, not conditioning the ordinary CALM patch law. Collection
is developer-only; evaluation is not open through this smoke entry point.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from random import Random
import re
import subprocess
import sys
from time import perf_counter

from native_binary_provider import PANEL_SHA, load_panel, mask_ids, put, seed, sha

SCHEMA = "calm-l-binary-preargmax-v1"
MOCK_SCHEMA = "calm-l-binary-preargmax-mock-v1"
MICRO = 64
HERE = Path(__file__).resolve().parent
QUALITY = HERE.parents[2] / "Claude_worksapce" / "A_STAR_Long" / "calm_quality"


def from_backend():
    # Backend module itself imports neither torch nor transformers.
    if str(QUALITY) not in sys.path:
        sys.path.insert(0, str(QUALITY))
    import backend
    if Path(backend.__file__).resolve() != QUALITY / "backend.py":
        raise RuntimeError("CALM backend import did not resolve to the pinned worktree")
    return backend


def cache_root():
    return Path(os.environ.get("HF_HUB_CACHE",
                str(Path(os.environ.get("HF_HOME",str(Path.home()/".cache/huggingface")))/"hub")))


def validate_cache(hub, vendor, b):
    """Require complete existing snapshots and all pinned source bytes."""
    source = vendor / b.CODE_REV
    for f,digest in b.SOURCES.items():
        p = source / "models" / f
        if not p.is_file() or sha(p.read_bytes()) != digest:
            raise RuntimeError(f"offline pinned CALM source unavailable or differs: {f}")
    if not (source/"models"/"__init__.py").is_file():
        raise RuntimeError("offline pinned CALM models package initializer is absent")
    revisions = {b.MODEL_NAMES["L"]:b.REVS["L"],b.AE:b.REVS["AE"]}
    snapshots = {}
    for name,rev in revisions.items():
        snap = hub / ("models--"+name.replace("/","--")) / "snapshots" / rev
        config = snap/"config.json"
        names = [p for p in (snap/"model.safetensors.index.json",
                              snap/"pytorch_model.bin.index.json") if p.is_file()]
        weights = [snap/x for x in ("model.safetensors","pytorch_model.bin") if (snap/x).is_file()]
        for path in names:
            idx = json.loads(path.read_text())
            shards = set(idx.get("weight_map",{}).values())
            if not shards or any(not isinstance(z,str) or Path(z).name!=z for z in shards):
                raise RuntimeError(f"invalid cached sharded model index: {name}")
            weights.extend(snap/z for z in shards)
        if not config.is_file() or not weights or any(not p.is_file() or p.stat().st_size<=0 for p in weights):
            raise RuntimeError(f"missing complete offline pinned checkpoint: {name}@{rev}")
        snapshots[name] = snap
    return source,snapshots,revisions


def ruleset(row,ids):
    """Scalar reference for pre-argmax selection. A wins ties by declaration."""
    a,b = (row[i] for i in ids)
    from math import isfinite
    if not isfinite(a) or not isfinite(b):
        raise ValueError("non-finite selected action score")
    return int(b > a), int(a == b)


def native_masked(torch, logits, patch_size, ids):
    if logits.ndim!=3 or tuple(logits.shape[:2])!=(1,MICRO*patch_size):
        raise RuntimeError("unexpected CALM decoder shape")
    pair = logits[0,::patch_size].index_select(-1,ids)
    if not torch.isfinite(pair).all().item():
        raise RuntimeError("non-finite CALM action scores")
    # This is the fixed two-action decoder, not a post-argmax filter.
    bits = pair.argmax(-1).cpu().tolist()
    ties = int((pair[:,0]==pair[:,1]).sum().item())
    return bits,ties


def draw_epoch(burst, n, g):
    """Logical FIFO prefix of full microbatches, keeping paid-padding digest."""
    if type(n) is not int or n<1:
        raise ValueError("epoch requested no bits")
    tape = []
    ties = 0
    for _ in range((n+MICRO-1)//MICRO):
        z,t = burst(g)
        if (len(z)!=MICRO or any(type(b) is not int or b not in (0,1) for b in z)
                or type(t) is not int or not 0<=t<=MICRO):
            raise RuntimeError("invalid opaque batch; refuse to drop or replace rows")
        tape.extend(z)
        ties += t
    full = bytes(tape)
    return {"tape_hex":full[:n].hex(),"physical_hex":full.hex(),"paid_sha256":sha(full),
            "logical_rows":n,"physical_rows":len(full),
            "unused_rows":len(full)-n,"valid_physical":len(full),"ties_physical":ties}


def epoch_seed(schema, prompt_id, stream, rep):
    # Independently keyed prefix/rep stream; no observed model score enters it.
    if stream not in ("opaque-base","unpaired-eval"):
        raise ValueError("unregistered stream")
    return seed(schema,PANEL_SHA,prompt_id,stream,rep)


def document(parent, metadata, prepare, generator, synchronize):
    synchronize()
    before=perf_counter()
    burst,prefix_digest=prepare(parent["prompt"])
    synchronize()
    prefill=perf_counter()-before
    schema=metadata.get("seed_scope",metadata["schema"])
    totals=Counter()
    opaque,paid=[],[]
    for j in range(metadata["reps"]):
        synchronize()
        before=perf_counter()
        x=draw_epoch(burst,metadata["logical_cap"],
                     generator(epoch_seed(schema,parent["id"],"opaque-base",j)))
        synchronize()
        x["pool_seconds"]=perf_counter()-before
        paid.append(x.pop("physical_hex"))
        x.pop("tape_hex")  # scorer sees the whole paid FIFO tape, not only the desired prefix
        opaque.append(x)
        for k in ("physical_rows","unused_rows","valid_physical","ties_physical"):
            totals[k]+=x[k]
    reference=None
    if metadata["reference_rows"]:
        synchronize()
        before=perf_counter()
        ev=draw_epoch(burst,metadata["reference_rows"],
                      generator(epoch_seed(schema,parent["id"],"unpaired-eval",0)))
        synchronize()
        reference={"raw_B_count":bytes.fromhex(ev["tape_hex"]).count(1),
                   "pool_seconds":perf_counter()-before,
                   **{k:v for k,v in ev.items() if k not in ("tape_hex","physical_hex")}}
    return {"id":parent["id"],"prompt_sha256":parent["prompt_sha256"],
            "choice_order":parent["choice_order"],"tokenized_prefix_sha256":prefix_digest,
            "seed_scope":schema,"prefill_seconds":prefill,"epochs":opaque,
            "raw_tape_hex":paid,
            "pool_physical_rows":totals["physical_rows"],
            "pool_unused_rows":totals["unused_rows"],
            "pool_valid_physical":totals["valid_physical"],
            "pool_ties_physical":totals["ties_physical"],
            "evaluator_only_reference":reference,
            "evaluator_only":None if reference is None or reference["logical_rows"]<4096 else {
                "calibration_successes":reference["raw_B_count"],
                "calibration_n":reference["logical_rows"]}}


def native_prepare(net,tok,ids,t):
    selected=t.tensor(ids,device="cuda",dtype=t.long)
    g=net.generative_head
    patch_size=net.patch_size
    def prepare(prompt):
        # CALM-L is the causal base model; it has no Qwen chat template.
        with t.inference_mode():
            i=tok(prompt,return_tensors="pt").input_ids.to("cuda")
            ni=i.shape[1]
            if ni%patch_size:
                i=t.cat([i,t.full((1,-ni%patch_size),net.padding_idx,dtype=i.dtype,device=i.device)],dim=1)
            i_sha=sha(json.dumps(i[0].tolist(),separators=(",",":")).encode())
            emb=net.embed_proj(net.transformer.embed_tokens(i).reshape(1,i.shape[1]//patch_size,-1))
            h=net.transformer(inputs_embeds=emb,use_cache=False)[0][:,-1,:].unsqueeze(1).contiguous()
        def burst(rng):
            # Explicit implementation of pinned modeling_energy.py sample(),
            # to avoid global RNG sharing. All physical forwards are shape 64.
            with t.inference_mode():
                x=h.expand(1,MICRO,-1)
                noise=t.rand((1,MICRO,g.noise_size),device=x.device,dtype=x.dtype,generator=rng)-.5
                z,y=g.norm_noise(g.noise_embd(noise)),g.norm_hidden(g.hidden_embd(x))
                for block in g.mlp_blocks:
                    z=block(z,y)
                return native_masked(t,net.ae_model.decoder(g.final_layer(z)),patch_size,selected)
        return burst,i_sha
    def generator(key):
        rng=t.Generator(device="cuda")
        rng.manual_seed(key)
        return rng
    return prepare,generator


def mock_prepare(prompt):
    digest=sha(prompt.encode())
    offset=int(digest[:2],16)%7-3
    def burst(rng):
        vals=[ruleset((rng.randrange(12),rng.randrange(12)+offset,99),(0,1)) for _ in range(MICRO)]
        return [x[0] for x in vals],sum(x[1] for x in vals)
    return burst,digest


def save_rows(a, items, schema, source, prepare, generator, synchronize, runtime):
    chosen=items[:4] if a.kind=="smoke" else items
    a.out.mkdir(parents=True,exist_ok=True)
    metadata={"schema":schema,"panel_sha256":PANEL_SHA,"split":"dev",
              "kind":a.kind,"seed_scope":schema+"|sealed-dev-v1" if a.kind=="sealed-dev" else schema,
              "prompt_ids":[x["id"] for x in chosen],
              "logical_cap":a.raw,"reps":a.reps,"reference_rows":a.reference_rows,
              "physical_microbatch":MICRO,"physical_quantum":MICRO,
              "raw":MICRO*((a.raw+MICRO-1)//MICRO),"source":source,
              "backend":"CALM-L CUDA latent hard mask" if schema==SCHEMA else "CALM-width6 CPU mock",
              "action":"A/B at first decoder slot, ties to A",
              "interpretation":"new native binary law; no latency or operational dominance claim",
              "privileged_control":"no closed-form CALM marginal; use independent numeric reference",
              "script_sha256":sha(Path(__file__).read_bytes())}
    manifest=a.out/"manifest.json"
    expected_manifest=(json.dumps(metadata,sort_keys=True,indent=2)+"\n").encode()
    if manifest.exists() and manifest.read_bytes()!=expected_manifest:
        raise ValueError("existing manifest differs; use a fresh output directory")
    put(manifest,expected_manifest)
    checksums={}
    for it in chosen:
        if not re.fullmatch(r"boolq-validation-\d+",it["id"]):
            raise ValueError("unrecognized frozen prompt ID")
        f=a.out/(it["id"]+".json")
        if f.exists():
            stored=f.read_bytes()
            obj=json.loads(stored)
            if obj.get("prompt_sha256")!=it["prompt_sha256"] or obj.get("seed_scope")!=metadata["seed_scope"] or obj.get("runtime_id")!=runtime:
                raise ValueError("conflicting saved prompt record")
            ev=obj.get("evaluator_only_reference")
            if (ev or {}).get("logical_rows",0)!=a.reference_rows:
                raise ValueError("conflicting saved evaluator denominator")
            if len(obj.get("epochs",()))!=a.reps or any(
                x["logical_rows"]!=a.raw or x["valid_physical"]!=x["physical_rows"]
                or x["physical_rows"]!=MICRO*((a.raw+MICRO-1)//MICRO)
                for x in obj["epochs"]):
                raise ValueError("conflicting saved epoch denominators")
        else:
            x=document(it,metadata,prepare,generator,synchronize)
            x["runtime_id"]=runtime
            stored=(json.dumps(x,sort_keys=True)+"\n").encode()
            put(f,stored)
        checksums[it["id"]]=sha(stored)
    put(a.out/"sealed-progress.json",(json.dumps(checksums,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps({"schema":schema,"contexts":len(checksums),"out":str(a.out)},sort_keys=True))


def run_native(a,items):
    b=from_backend()
    source,snapshots,revisions=validate_cache(a.hub_cache,a.vendor_cache,b)
    if not a.owner_root:
        raise ValueError("native mode requires existing CALM assignment owner root")
    # This lock is shared with the actual existing Air dispatcher.
    from simple_joint_gate.oral_gpu_capacity import lease
    with lease(a.owner_root) as check_busy:
        os.environ["HF_HUB_OFFLINE"]="1"
        os.environ["TRANSFORMERS_OFFLINE"]="1"
        import torch
        import transformers
        import huggingface_hub.constants as hub_constants
        if not hub_constants.HF_HUB_OFFLINE:
            raise RuntimeError("Hugging Face was imported online before CALM load")
        if transformers.__version__!="4.43.0" or not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
            raise RuntimeError("existing CUDA/BF16 and Transformers 4.43.0 required; no install or fallback")
        check_busy()
        if torch.cuda.mem_get_info()[0]<6*2**30:
            raise RuntimeError("less than 6 GiB CUDA free: no model loaded")
        sys.path.insert(0,str(source))
        from models.configuration_calm import CALMConfig
        from models.modeling_energy import EnergyTransformer
        base=str(snapshots[b.MODEL_NAMES["L"]])
        tok=transformers.AutoTokenizer.from_pretrained(base,local_files_only=True)
        if tok.pad_token is None:
            tok.add_special_tokens({"pad_token":"<|pad|>"})
        ids=mask_ids(tok)
        cfg=CALMConfig.from_pretrained(base,local_files_only=True)
        cfg.ae_path=str(snapshots[b.AE])
        cfg.vocab_size=len(tok)
        cfg._attn_implementation="sdpa"
        net=EnergyTransformer.from_pretrained(base,config=cfg,local_files_only=True,
                                             torch_dtype=torch.bfloat16).to("cuda").eval()
        net.ae_model.to(device="cuda",dtype=torch.bfloat16).eval()
        # Scope receipts to the decoder/model/kernel geometry and actual hardware.
        driver,uuid=subprocess.check_output(["nvidia-smi","--query-gpu=driver_version,uuid",
                "--format=csv,noheader","-i","0"],text=True,timeout=10).strip().split(", ")
        boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        runtime=sha((boot+"|"+uuid).encode())
        prepare,generator=native_prepare(net,tok,ids,torch)
        torch.cuda.synchronize()
        check_busy()
        meta={"weights":revisions,"vendor_rev":b.CODE_REV,"vendor_hashes":b.SOURCES,
              "action_ids":list(ids),"gpu_model":torch.cuda.get_device_name(0),
              "torch":str(torch.__version__),"transformers":transformers.__version__,
              "driver":driver,"dtype":"bfloat16","attention":"sdpa"}
        save_rows(a,items,SCHEMA,meta,prepare,generator,torch.cuda.synchronize,runtime)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest",type=Path,required=True)
    ap.add_argument("--panel",type=Path,required=True)
    ap.add_argument("--kind",choices=("smoke","sealed-dev"),default="smoke")
    ap.add_argument("--raw",type=int,choices=(294,320,8192),default=294)
    ap.add_argument("--reps",type=int,choices=(2,8,16),default=2)
    ap.add_argument("--reference-rows",type=int,choices=(0,1024,4096,16384),default=1024)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--owner-root",type=Path)
    ap.add_argument("--hub-cache",type=Path,default=cache_root())
    ap.add_argument("--vendor-cache",type=Path,
                    default=Path(os.environ.get("A2_CALM_SOURCE_CACHE","/content/a2-pinned-calm")))
    ap.add_argument("--cache-check",action="store_true",help="with validate-only, hash and validate cached files on disk")
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--validate-only",action="store_true")
    mode.add_argument("--mock",action="store_true")
    mode.add_argument("--native",action="store_true")
    a=ap.parse_args()
    bound=load_panel(a.manifest,a.panel)
    items=[x for x in bound if x["split"]=="dev"]
    if len(items)!=48:
        raise ValueError("frozen BoolQ development panel cardinality changed")
    if a.validate_only:
        info={"panel_sha256":PANEL_SHA,"dev_prompts":len(items),"model_loaded":False,
              "evaluation_run":False,"raw":a.raw,"charged_per_epoch":MICRO*((a.raw+MICRO-1)//MICRO)}
        if a.cache_check:
            _,_,info["verified_cached_weights"]=validate_cache(a.hub_cache,a.vendor_cache,from_backend())
        print(json.dumps(info,sort_keys=True))
    elif a.cache_check:
        ap.error("--cache-check is only supported in --validate-only mode")
    elif not a.out:
        ap.error("--out is required to run mock or native")
    elif a.mock:
        save_rows(a,items,MOCK_SCHEMA,{"kind":"seeded CPU mock","action_ids":[0,1]},
                  mock_prepare,Random,lambda:None,"no-gpu")
    else:
        run_native(a,items)


if __name__=="__main__":
    main()
