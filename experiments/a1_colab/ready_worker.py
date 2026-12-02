"""Work on an assigned GPU. A completed chunk is announced for immediate download."""
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import time
import uuid

import live
import pool
from boxed import last_boxed


def signature(folder, config, lane):
    smoke=lane=="smoke"
    identity={"model":config["model"],"revision":config["model_revision"],
              "samples":config["smoke_samples" if smoke else "samples"],
              "max_tokens":config["smoke_max_tokens" if smoke else "max_tokens"],
              "panel":pool.hexhash((folder/"panel.json").read_bytes()),
              "questions":pool.hexhash((folder/"questions.json").read_bytes()),
              "runner":pool.hexhash((folder/"pool.py").read_bytes()),
              "vllm":config["vllm"],"transformers":config["transformers"]}
    return pool.hexhash(json.dumps(identity,sort_keys=True).encode())


def physical_run(name, generate_many, extract, seed, width, cap, k=8):
    if width<1 or cap<width or cap%width:raise ValueError("Physical budget must consist of full batches")
    queue=deque();paid=[];batches=[]
    def next_row(logical_index):
        if not queue:
            if len(paid)>=cap:raise live.Cap
            first=len(paid); start=time.monotonic()
            rows=generate_many(range(first,first+width))
            if len(rows)!=width:raise ValueError("Incomplete generation batch")
            batches.append({"first_index":first,"width":width,"seconds":time.monotonic()-start})
            for row in rows:
                paid.append({"index":len(paid),"seed":row["seed"],"n_tokens":row["n_tokens"],
                             "finish_reason":row["finish_reason"],"prompt_len":row["prompt_len"],
                             "output_sha256":hashlib.sha256(row["raw_output"].encode()).hexdigest()})
                queue.append(row)
        return queue.popleft()
    rec=live.run_one(name,next_row,extract,k,cap,seed)
    consumed=rec["calls"]; consumed_tokens=rec["generated_tokens"]
    paid_tokens=sum(r["n_tokens"] for r in paid)
    rec.update(width=width,logical_draws=consumed,logical_output_tokens=consumed_tokens,
               calls=len(paid),generated_tokens=paid_tokens,unused_completions=len(queue),physical_calls=len(paid),
               physical_output_tokens=paid_tokens,physical_batches=batches,paid=paid)
    return rec


def publish_export(public_dir, nonce, kind, key, data):
    digest=pool.hexhash(data)
    path=public_dir/f"a1-{nonce}-{digest}.bin"
    with path.open("xb") as f:f.write(data)
    print(f"A1X {nonce} {kind} {key} {digest}",flush=True)


def run_job(job, store=None):
    config=json.loads((pool.HERE/"panel.json").read_text());questions=json.loads((pool.HERE/"questions.json").read_text())
    stage=job["stage"]; indices=job["ids"]; width=job["width"]; nonce=job["nonce"]
    public=Path(job["public_dir"]); drive=Path("/content/drive/MyDrive")
    if store is None:store=(drive if drive.is_dir() else Path("/content"))/"a1-colab-mistral-v1"
    print("A1 storage", "Drive with workstation mirror" if drive.is_dir() else "VM with workstation mirror",flush=True)
    generate=None
    if stage.startswith("live-"):
        info=pool.hardware(); started=time.monotonic();generate=pool.make_generator(config)
        short=stage=="live-smoke"; reps=1 if short else 3
        cap=((12 if short else 32)+width-1)//width*width
        trial=store/stage/nonce;trial.mkdir(parents=True,exist_ok=False)
        manifest={"stage":stage,"model":config["model"],"model_revision":config["model_revision"],"ids":indices,
                  "width":width,"metric":"one returned sample latency with fixed-width concurrent proposals",
                  "replicates":reps,"cap_per_method":cap,"hardware":info,"warmups":[],
                  "initialization_seconds":time.monotonic()-started,"maximum_physical_calls":3*len(indices)*reps*cap}
        records=[]
        for pi,pid in enumerate(indices):
            t=time.monotonic();warm=generate("warm/"+pid,questions[pid],range(width),1,"timing")
            manifest["warmups"].append({"pid":pid,"seeds":[r["seed"] for r in warm],"seconds":time.monotonic()-t})
            for rep in range(reps):
                names=list(live.METHODS);offset=(pi+rep)%3;names=names[offset:]+names[:offset]
                for pos,name in enumerate(names):
                    def many(ix):return generate(f"timing/{pid}/{rep}",questions[pid],ix,config["max_tokens"],"timing")
                    r=physical_run(name,many,last_boxed,20261202+100*pi+rep,width,cap)
                    r.update(pid=pid,replicate=rep,position=pos,order=names);records.append(r)
                    key=f"{pi}-{rep}-{pos}";data=json.dumps(r).encode()
                    (trial/(key+".json")).write_bytes(data)
                    publish_export(public,nonce,"trial",key,data)
        manifest["records"]=records
        data=json.dumps(manifest).encode();(trial/"complete.json").write_bytes(data)
        publish_export(public,nonce,"result","live",data)
    else:
        lane="smoke" if stage=="smoke" else "research"
        n=config["smoke_samples" if stage=="smoke" else "samples"]
        limit=config["smoke_max_tokens" if stage=="smoke" else "max_tokens"]
        sig=signature(pool.HERE,config,lane)
        for pi,pid in enumerate(indices):
            for start in range(0,n,pool.CHUNK):
                count=min(pool.CHUNK,n-start); key=f"{pi}-{start}"
                path=pool.chunk_file(store,lane,pid,start)
                rows=pool.read_chunk(path,pid,start,count,sig)
                if rows is None and key in job["mirrored"]:continue
                if rows is None:
                    if generate is None:generate=pool.make_generator(config)
                    rows=generate(pid,questions[pid],range(start,start+count),limit,stage)
                    for r in rows:r["run_signature"]=sig
                    data="".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in rows).encode()
                    pool.publish(path,data);pool.read_chunk(path,pid,start,count,sig)
                data="".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in rows).encode()
                if key in job["mirrored"]:
                    if pool.hexhash(data)!=job["mirrored"][key]:raise ValueError(f"Conflicting destination for {key}")
                else:publish_export(public,nonce,"chunk",key,data)
    print(f"A1DONE {nonce}",flush=True)


if __name__=="__main__":
    import sys
    run_job(json.loads(Path(sys.argv[1]).read_text()))
