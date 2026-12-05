"""Pinned Qwen two-action provider. No method sees scores or probabilities.

This collector is not a GPU service speed test. It times model prefill
and an independently seeded token-sampling pool separately. Individual
method costs are paid rows they consult on common pool prefixes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

MODEL="Qwen/Qwen2.5-1.5B-Instruct"
REVISION="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
PANEL_SHA="55aab88a687ce55865d865d1cd4835587a68db5eeac1f1e1859d07138b682b60"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def seed(*parts):
    return int(sha(json.dumps(parts,separators=(",",":")).encode())[:15],16)


def load_panel(manifest,panel):
    raw=manifest.read_bytes()
    if sha(raw)!=PANEL_SHA:
        raise ValueError("unapproved two-action prompt manifest")
    pinned=json.loads(raw)["prompts"]
    ready=[json.loads(i) for i in panel.read_text().splitlines() if i.strip()]
    if len(ready)!=len(pinned):
        raise ValueError("truncated panel")
    for want,got in zip(pinned,ready):
        if set(got)!=set(want)|{"prompt"} or any(got[k]!=v for k,v in want.items()):
            raise ValueError("panel metadata differs from frozen source")
        if sha(got["prompt"].encode())!=want["prompt_sha256"]:
            raise ValueError("panel text differs from frozen source")
    return ready


def put(path,raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"refuse to overwrite frozen artifact: {path}")
        return
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)


def mask_ids(tokenizer):
    # Validate chosen label representation rather than assuming any HF token ID.
    vals=tuple(tokenizer.encode(label,add_special_tokens=False) for label in ("A","B"))
    if any(len(ids)!=1 for ids in vals) or vals[0]==vals[1]:
        raise ValueError("labels must use different single native token IDs")
    ids=tuple(i[0] for i in vals)
    if set(ids)&set(tokenizer.all_special_ids):
        raise ValueError("source labels must not include EOS or special tokens")
    if tuple(tokenizer.decode([i]) for i in ids)!=("A","B"):
        raise ValueError("fixed label IDs failed roundtrip")
    return ids


def provider(model,ids,torch,device):
    """Returns private-score evaluator and sample-only blinded bit methods."""
    def prepare(input_ids,attention_mask):
        with torch.inference_mode():
            # Keep lm_head and the two-action normalization in the provider.
            last=model(input_ids=input_ids,attention_mask=attention_mask,use_cache=False).logits[:,-1,:]
            ab=last.index_select(-1,torch.tensor(ids,device=device)).double()
            return ab
    def draw(scores,raw_n,stream_seed,temperature):
        g=torch.Generator(device=device);g.manual_seed(stream_seed)
        prob=(scores/temperature).softmax(dim=-1)
        return torch.multinomial(prob,raw_n,replacement=True,generator=g).to("cpu").tolist()
    return prepare,draw


def collect(a,items):
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    device="cuda"
    if not torch.cuda.is_available():
        raise RuntimeError("native runner requires an existing CUDA session; no fallback")
    if torch.cuda.mem_get_info()[0]<6*(2**30):
        raise RuntimeError("CUDA holdoff: less than 6 GiB free")
    tok=AutoTokenizer.from_pretrained(MODEL,revision=REVISION,
                                    local_files_only=True,padding_side="left")
    tok.pad_token=tok.eos_token
    ids=mask_ids(tok)
    model=AutoModelForCausalLM.from_pretrained(
        MODEL,revision=REVISION,local_files_only=True,torch_dtype=torch.bfloat16).cuda().eval()
    prepare,draw=provider(model,ids,torch,device)
    a.out.mkdir(parents=True,exist_ok=True)
    config={"backend":"Qwen CUDA cached-prefix masked-softmax","scope":"native token law, not wall latency benchmark",
            "model":MODEL,"revision":REVISION,"model_dtype":"bfloat16",
            "mask_token_ids":ids,"temperature_raw":1.,"temperature_privileged":2/3,
            "panel_sha":PANEL_SHA,"split":a.split,"raw":a.raw,"reps":a.reps,"kind":a.kind,
            "torch":torch.__version__,"gpu":torch.cuda.get_device_name(0)}
    put(a.out/"manifest.json",(json.dumps(config,sort_keys=True,indent=2)+"\n").encode())
    selected=[it for it in items if it["split"]==a.split]
    if a.kind=="smoke":
        selected=selected[:4]
    result=a.out/"sealed-progress.json"
    for it in selected:
        path=a.out/(it["id"]+".json")
        if path.exists():
            x=json.loads(path.read_bytes())
            if x["prompt_sha256"]!=it["prompt_sha256"] or x["seed_scope"]!="binary-native-v1":
                raise ValueError("mismatched sealed record")
            continue
        prefix=tok.apply_chat_template([{"role":"user","content":it["prompt"]}],
                                       tokenize=False,add_generation_prompt=True)
        x=tok([prefix],return_tensors="pt",padding=True,add_special_tokens=False).to(device)
        torch.cuda.synchronize(); before=time.monotonic()
        scores=prepare(x["input_ids"],x["attention_mask"])[0]
        torch.cuda.synchronize(); inference=time.monotonic()-before
        p=float(scores.softmax(dim=-1)[1].item())
        ptarget=float((scores*1.5).softmax(dim=-1)[1].item())
        raw=[]; privileged=[]
        before=time.monotonic()
        for j in range(a.reps):
            key=(PANEL_SHA,it["id"],j)
            raw.append(bytes(draw(scores,a.raw,seed(*key,"opaque-base"),1.)).hex())
            privileged.append(bytes(draw(scores,128,seed(*key,"oracle-direct-control"),2/3)).hex())
        torch.cuda.synchronize(); sample_clock=time.monotonic()-before
        rec={"id":it["id"],"prompt_sha256":it["prompt_sha256"],"choice_order":it["choice_order"],
             "prefix_sha256":sha(prefix.encode()),"seed_scope":"binary-native-v1",
             "prefill_seconds":inference,"pool_sample_seconds":sample_clock,
             "raw_tape_hex":raw,"privileged_oracle_hex":privileged,
             "evaluator_only":{"raw_B_prob":p,"direct_target_B_prob":ptarget}}
        put(path,(json.dumps(rec,sort_keys=True)+"\n").encode())
    receipts={it["id"]:sha((a.out/(it["id"]+".json")).read_bytes()) for it in selected}
    put(result,(json.dumps(receipts,sort_keys=True,indent=2)+"\n").encode())


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest",required=True,type=Path)
    ap.add_argument("--panel",required=True,type=Path)
    ap.add_argument("--validate-only",action="store_true")
    ap.add_argument("--split",choices=("dev","evaluation"),default="dev")
    ap.add_argument("--kind",choices=("smoke","sealed"),default="smoke")
    ap.add_argument("--out",type=Path)
    ap.add_argument("--raw",type=int,choices=(294,8192),default=294)
    ap.add_argument("--reps",type=int,choices=(2,8,16),default=8)
    a=ap.parse_args()
    items=load_panel(a.manifest,a.panel)
    if a.validate_only:
        print(json.dumps({"manifest":PANEL_SHA,"prompts":len(items),
                          "outcomes_used_for_selection":0}))
        return
    if a.out is None:
        ap.error("--out is required for collection")
    collect(a,items)


if __name__=="__main__":
    main()
