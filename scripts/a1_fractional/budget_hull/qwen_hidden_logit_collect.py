#!/usr/bin/env python3
"""Frozen natural-language next-token oracle on an existing, cached Qwen A100.

Evaluation gets logits; candidate samplers must receive only independently seeded
categorical draws. This is a fidelity/control experiment, not competitive GPU latency.
"""
import argparse,hashlib,json,math,os,time
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def stable(*args):return int(sha(json.dumps(args,separators=(",",":")).encode())[:16],16)%(2**63-1)
def atomic_json(p,x):
    b=p.with_suffix(".tmp");b.write_text(json.dumps(x,indent=2)+"\n");b.replace(p)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--panel",type=Path,required=True,help="JSONL rows {id,prompt,split}; split dev, holdout, or smoke")
    ap.add_argument("--model",default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--revision",default="989aa7980e4cf806f80c7fef2b1adb7bc71aa306",help="reuse the already cached model revision")
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--micro",type=int,default=4)
    ap.add_argument("--limit",type=int,default=0)
    ap.add_argument("--split",choices=("dev","holdout","smoke"))
    ap.add_argument("--logging-headroom",type=int,default=6144,help="min free memory before loading in MiB")
    args=ap.parse_args()
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    import torch, numpy as np
    from transformers import AutoModelForCausalLM,AutoTokenizer
    if not torch.cuda.is_available():raise RuntimeError("CUDA is required; no CPU generation fallback")
    if torch.cuda.mem_get_info()[0]<args.logging_headroom*(2**20):raise RuntimeError("GPU headroom check failed")
    panel=args.panel.read_bytes()
    parts=[json.loads(l) for l in panel.splitlines() if l.strip()]
    ids=set();seen=set()
    for x in parts:
        prompt=x["prompt"].strip()
        d=sha(prompt.encode())
        if not prompt or str(x["id"]) in ids or d in seen:
            raise ValueError("blank or duplicate panel row")
        if x["split"] not in ("smoke","dev","holdout"):raise ValueError("bad split")
        ids.add(str(x["id"]));seen.add(d)
    args.out.mkdir(parents=True,exist_ok=True)
    manifest=dict(protocol="sample-only-next-token-fidelity",model=args.model,revision=args.revision,panel_sha256=sha(panel),
        counts={k:sum(x["split"]==k for x in parts) for k in ("smoke","dev","holdout")},alphas=[1.5,2.25,2.75,3.25],
        setup="Cached model only, BF16 Qwen logits then float64 evaluation, full natural paragraph without template or prompt truncation, untruncated softmax",
        gpu=torch.cuda.get_device_name(0),torch=torch.__version__,seed="qwen-fidelity-20261204")
    m=args.out/"manifest.json"
    if m.exists():
        if json.loads(m.read_text())!=manifest:raise ValueError("frozen protocol changed")
    else:atomic_json(m,manifest)
    tok=AutoTokenizer.from_pretrained(args.model,revision=args.revision,local_files_only=True,padding_side="left")
    if tok.pad_token_id is None:tok.pad_token=tok.eos_token
    net=AutoModelForCausalLM.from_pretrained(args.model,revision=args.revision,local_files_only=True,torch_dtype=torch.bfloat16).cuda().eval()
    rows=[x for x in parts if (not args.split or x["split"]==args.split)]
    if args.limit:rows=rows[:args.limit]
    def outpath(x):return args.out/f"{sha(str(x['id']).encode())[:24]}.npz"
    rows=[x for x in rows if not outpath(x).exists()]
    for i in range(0,len(rows),args.micro):
        batch=rows[i:i+args.micro]
        t=time.monotonic()
        enc=tok([x["prompt"] for x in batch],return_tensors="pt",padding=True,truncation=False).to("cuda")
        with torch.inference_mode():
            hidden=net.model(**enc,use_cache=False).last_hidden_state[:,-1,:]
            last=net.lm_head(hidden).to(torch.float32)
            ev=torch.log_softmax(last.double(),dim=-1)
            for x,l in zip(batch,ev):
                g=torch.Generator(device="cuda");g.manual_seed(stable("qwen-fidelity-20261204",x["id"]))
                draw=torch.multinomial(l.exp(),32768,replacement=True,generator=g)
                f=outpath(x);tmp=f.with_suffix(".part")
                with tmp.open("wb") as sink:
                    np.savez_compressed(sink,context_id=str(x["id"]),split=x["split"],
                        prompt_sha256=sha(x["prompt"].encode()),logp=l.cpu().numpy(),sample=draw.cpu().numpy().astype(np.int32))
                tmp.replace(f)
        print(json.dumps({"completed":i+len(batch),"remaining":len(rows)-i-len(batch),
            "seconds":time.monotonic()-t,"mem_reserved_mib":torch.cuda.memory_reserved()/2**20}),flush=True)
if __name__=="__main__":main()
