"""Plan, run or collect fixed public MATH-500 shards. The plan/collect commands are CPU-only."""
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
from pathlib import Path
import shutil
import tempfile
import time
import uuid


HERE=Path(__file__).resolve().parent
SHARD_PROBLEMS=4
CHUNK=8


def hexhash(data):
    return hashlib.sha256(data).hexdigest()


def seed_for(revision, stage, pid, idx):
    lane="smoke" if stage=="smoke" else "research"
    return int(hexhash(f"a1-mistral-v1/{revision}/{lane}/{pid}/{idx}".encode())[:15],16)


def publish(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Each publisher owns its UUID path; no shared chunk filename is replaced.
    final=path.with_name(f"{path.stem}.{hexhash(data)}.{uuid.uuid4().hex}.jsonl")
    with tempfile.NamedTemporaryFile(dir=path.parent,suffix=".part",delete=False) as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.rename(handle.name,final)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def chunk_file(root,lane,pid,start):
    return root/lane/hexhash(pid.encode())/f"{start:03d}.jsonl"


def read_chunk(path,pid,start,size,signature):
    files=sorted(path.parent.glob(f"{path.stem}.*.jsonl"))
    if not files:
        return None
    hashes=set()
    for candidate in files:
        data=candidate.read_bytes()
        digest=hexhash(data)
        if digest!=candidate.name.split(".")[1]:
            raise ValueError(f"Checksum mismatch at {candidate}")
        hashes.add(digest)
    if len(hashes)!=1:
        raise ValueError(f"Conflicting committed chunks for {pid}/{start}; retain both and resolve before scoring.")
    rows=[json.loads(line) for line in data.splitlines()]
    if [(r["pid"],r["sample_idx"],r["run_signature"]) for r in rows] != [
        (pid,i,signature) for i in range(start,start+size)]:
        raise ValueError(f"Incomplete or incompatible shard at {path}")
    if any(not isinstance(r["raw_output"],str) or r["finish_reason"] not in ("stop","length")
           or r["n_tokens"] < 0 or r["prompt_len"] < 1 for r in rows):
        raise ValueError(f"Invalid generation record in {path}")
    return rows


def hardware():
    if platform.system()!="Linux":
        raise SystemExit("CUDA generation runs on the rented Linux VM.")
    import torch
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise SystemExit("The worker needs an available BF16-capable CUDA device.")
    free,total=torch.cuda.mem_get_info()
    info={"gpu":torch.cuda.get_device_name(),"free_gib":free/2**30,"total_gib":total/2**30,
          "cuda":torch.version.cuda,"torch":torch.__version__,"disk_free_gib":shutil.disk_usage(".").free/2**30,
          "vllm":importlib.metadata.version("vllm"),"transformers":importlib.metadata.version("transformers")}
    print(json.dumps(info),flush=True)
    return info


def make_generator(config):
    info=hardware()
    if info["vllm"]!=config["vllm"] or info["transformers"]!=config["transformers"]:
        raise SystemExit("Install the pinned wheel versions from requirements.txt.")
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams
    name,rev=config["model"],config["model_revision"]
    tok=AutoTokenizer.from_pretrained(name,revision=rev,trust_remote_code=False)
    llm=LLM(model=name,revision=rev,tokenizer_revision=rev,trust_remote_code=False,
            dtype="bfloat16",generation_config="vllm",enable_prefix_caching=True,
            max_model_len=8192,max_num_seqs=CHUNK,gpu_memory_utilization=.90,enforce_eager=True)
    def generate(pid,text,indices,limit,stage):
        ids=tok.apply_chat_template([{"role":"user","content":text+config["answer_suffix"]}],
                                    add_generation_prompt=True,tokenize=True)
        if len(ids)+limit>8192:
            raise ValueError(f"Context too long for {pid}")
        seeds=[seed_for(rev,stage,pid,i) for i in indices]
        params=[SamplingParams(n=1,temperature=1.,top_p=1.,top_k=-1,repetition_penalty=1.,
                               presence_penalty=0.,frequency_penalty=0.,seed=s,max_tokens=limit)
                for s in seeds]
        outputs=llm.generate([{"prompt_token_ids":ids} for _ in params],params,use_tqdm=False)
        batch=[]
        for i,s,response in zip(indices,seeds,outputs,strict=True):
            finish=response.outputs[0]; body=list(finish.token_ids)
            if finish.finish_reason=="stop" and body and body[-1]==tok.eos_token_id:
                body.pop()
            if finish.finish_reason not in ("stop","length"):
                raise ValueError(f"Unfinished generation for {pid}/{i}")
            batch.append({"pid":pid,"sample_idx":i,"raw_output":tok.decode(body,skip_special_tokens=True),
                          "n_tokens":len(body),"prompt_len":len(ids),"finish_reason":finish.finish_reason,
                          "seed":s,"prompt_ids_sha256":hexhash(json.dumps(ids,separators=(",",":")).encode())})
        return batch
    return generate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["plan","hardware","run","collect"])
    parser.add_argument("--stage",choices=["smoke","pilot","development","reserve"],default="smoke")
    parser.add_argument("--shard",type=int,default=0)
    parser.add_argument("--count",type=int,default=1,help="Number of adjacent four-problem shards")
    parser.add_argument("--store",type=Path,required=True,help="Persistent run directory (mounted Drive on Colab)")
    parser.add_argument("--output",type=Path,help="New raw JSONL for collect")
    args=parser.parse_args()
    if args.command=="hardware":
        hardware()
        return
    config=json.loads((HERE/"panel.json").read_text())
    q_path=HERE/"questions.json"
    questions=json.loads(q_path.read_text())
    ids=config[args.stage]
    total=(len(ids)+SHARD_PROBLEMS-1)//SHARD_PROBLEMS
    if not (0 <= args.shard < total and 1 <= args.count <= total-args.shard):
        parser.error(f"Invalid range for {args.stage}, which has {total} shards")
    ids=ids[SHARD_PROBLEMS*args.shard:SHARD_PROBLEMS*(args.shard+args.count)]
    smoke=args.stage=="smoke"
    n=config["smoke_samples"] if smoke else config["samples"]
    limit=config["smoke_max_tokens"] if smoke else config["max_tokens"]
    lane="smoke" if smoke else "research"
    identity={"model":config["model"],"revision":config["model_revision"],"samples":n,"max_tokens":limit,
              "panel":hexhash((HERE/"panel.json").read_bytes()),"questions":hexhash(q_path.read_bytes()),
              "runner":hexhash(Path(__file__).read_bytes()),"vllm":config["vllm"],"transformers":config["transformers"]}
    signature=hexhash(json.dumps(identity,sort_keys=True).encode())
    todo=[]; gathered=[]; existing=0
    for pid in ids:
        for start in range(0,n,CHUNK):
            size=min(CHUNK,n-start)
            path=chunk_file(args.store,lane,pid,start)
            rows=read_chunk(path,pid,start,size,signature)
            if rows is None:
                todo.append((pid,start,size,path))
            else:
                existing+=len(rows)
                if args.command=="collect": gathered.extend(rows)
    print(json.dumps({"stage":args.stage,"ids":ids,"first_shard":args.shard,"shards":args.count,
                      "samples_per_id":n,"expected":len(ids)*n,"existing":existing,
                      "pending":len(ids)*n-existing,"generation_limit":limit,"run_signature":signature}),flush=True)
    if args.command=="plan": return
    if args.command=="collect":
        if todo or args.output is None:
            raise SystemExit("Collect needs a complete requested ID range and --output.")
        with args.output.open("x") as f:
            for r in gathered:f.write(json.dumps(r,ensure_ascii=False)+"\n")
        return
    if not todo:return
    generate=make_generator(config)
    for pid,start,size,path in todo:
        began=time.monotonic()
        rows=generate(pid,questions[pid],range(start,start+size),limit,args.stage)
        for r in rows:r["run_signature"]=signature
        publish(path,"".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in rows).encode())
        read_chunk(path,pid,start,size,signature)
        print(json.dumps({"saved":str(path),"rows":size,"new_tokens":sum(r["n_tokens"] for r in rows),
                          "seconds":time.monotonic()-began}),flush=True)


if __name__=="__main__":
    main()
