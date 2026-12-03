#!/usr/bin/env python3
"""New A100 raw CALM tape collector. No legacy queue, no adaptive selection or release."""
import argparse,gzip,hashlib,json,os,re,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"calm_quality"))
from backend import Real,Mock
from protocol import MICRO


def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()


def sha(data):return hashlib.sha256(data).hexdigest()


def atomic(p,data):
    tmp=p.with_name(p.name+".partial")
    with tmp.open("wb") as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    tmp.replace(p)


def load_panel(path):
    p=json.loads(path.read_text())
    ids=set(); refs=set()
    if not isinstance(p,list) or not p:raise ValueError("expect nonempty list")
    for x in p:
        i,s=x["id"],x["prompt"]
        if not isinstance(s,str) or not s.strip() or not re.fullmatch(r"[A-Za-z0-9_.-]{1,90}",i) or i in ids or sha(s.encode()) in refs:
            raise ValueError("invalid or duplicate context")
        ids.add(i);refs.add(sha(s.encode()))
    return p


def locked(p,x):
    raw=canonical(x)
    if p.exists() and p.read_bytes()!=raw:raise RuntimeError("manifest mismatch: "+p.name)
    if not p.exists():atomic(p,raw)


def run(a):
    a.out.mkdir(parents=True,exist_ok=True)
    if a.stream not in {"tape","reference"} or a.n<=0 or a.b<=0 or a.n%a.b or a.b%MICRO:
        raise ValueError(f"need n multiple of block and block multiple of MICRO={MICRO}")
    model=Mock("L") if a.mock else Real(a.out,"L")
    if not a.mock and "A100" not in model.hardware["gpu"].upper():
        raise RuntimeError("expected A100, not running on another GPU")
    panel=load_panel(a.panel)
    mode="mock" if a.mock else "gpu"
    manifest={"protocol":"A2-CAP-TAPE-1","mode":mode,"panel_sha256":sha(canonical(panel)),
              "gpu":model.hardware,"runtime_id":model.runtime_id,"stream":a.stream,
              "block":a.b,"master_seed":a.seed,"collector_sha256":sha(Path(__file__).read_bytes())}
    locked(a.out/"manifest.json",manifest)
    for i,p in enumerate(panel):
        ctx=model.context(f"mock scenario {1+i%5}" if a.mock else p["prompt"])
        for start in range(0,a.n,a.b):
            prefix=f'{p["id"]}.{a.stream}.{start:08d}'
            f=a.out/(prefix+".json.gz")
            h=a.out/(prefix+".sha256")
            if f.exists():
                raw=f.read_bytes()
                receipt=json.loads(gzip.decompress(raw))
                if receipt["context_id"]!=p["id"] or receipt["start"]!=start or len(receipt["rows"])!=a.b:
                    raise RuntimeError("block mismatch "+prefix)
                if h.exists() and h.read_text().strip()!=sha(raw):raise RuntimeError("SHA mismatch "+prefix)
                if not h.exists():atomic(h,(sha(raw)+"\n").encode())
                print("SKIP_VERIFIED",prefix,flush=True);continue
            if h.exists():raise RuntimeError("orphan SHA "+prefix)
            seed=int(sha(canonical([a.seed,a.stream,p["id"],start]))[:15],16)
            model.reset(seed)
            model.sync();t=time.perf_counter()
            patches=model.batch(a.b)
            model.sync();draw_s=time.perf_counter()-t
            words=model.words(patches)
            if len(patches)!=a.b or len(words)!=a.b:raise RuntimeError("incomplete raw GPU batch")
            rows=[[start+j,list(c),w] for j,(c,w) in enumerate(zip(patches,words))]
            info={"context_id":p["id"],"prompt_sha256":sha(p["prompt"].encode()),"stream":a.stream,
                  "start":start,"seed":seed,"runtime_id":model.runtime_id,"prefill":ctx,
                  "synchronized_generation_s":draw_s,"rows":rows,
                  "n_invalid_word":sum(w is None for w in words),"physical_draws":a.b}
            raw=gzip.compress(canonical(info),mtime=0)
            atomic(f,raw);atomic(h,(sha(raw)+"\n").encode())
            print("READY_TO_MIRROR",prefix,len(rows),round(draw_s,6),sha(raw),flush=True)


if __name__=="__main__":
    x=argparse.ArgumentParser()
    x.add_argument("--panel",type=Path,required=True)
    x.add_argument("--out",type=Path,required=True)
    x.add_argument("--stream",choices=["tape","reference"],required=True)
    x.add_argument("--seed",type=int,required=True)
    x.add_argument("--n",type=int,default=256)
    x.add_argument("--b",type=int,default=64)
    x.add_argument("--mock",action="store_true")
    run(x.parse_args())
