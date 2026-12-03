#!/usr/bin/env python3
"""Fixed CALM-L word-law frontier. Prepare and run from the existing A* worker tree."""
import argparse, collections, gzip, json, math, os, random, statistics as st, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"calm_quality"))
import dataset
from backend import Real, Mock
from protocol import atomic_bytes, canonical, sha, seed
from samplers import Oracle, Stop, weighted, suggest

ALPHA=2.75
CAP=8192
TAU=.75
BUDGETS=(256,384,448,512,576,640,768,1024)
ARMS=[("wald",64),("classic",64),("mode",256)]+[("empirical",n) for n in BUDGETS]+[("factorial",n) for n in BUDGETS]
# Factorial correction is a competitor, not an exact fractional power.
def choose(o,r,kind,n):
    if kind=="wald":return suggest(o,r,"stopped",64,None)
    if kind=="classic":return suggest(o,r,"classic",64,None)
    if kind=="factorial":
        c=collections.Counter(o.pool(n))
        z={x:v*(v-1)*(v-.5)**.75 for x,v in c.items() if v>=2}
        return weighted(r,z or c)
    return suggest(o,r,kind,n,ALPHA)

def make_panel(cache):
    original=dataset.load_public(cache)
    exclude={x["id"] for subset in original.values() for x in subset}
    saved_rule,saved_sizes=dataset.RULE,dataset.SIZES
    try:
        dataset.RULE="word-frontier-alpha275-dec03-frozen-v1";dataset.SIZES={"pool":600}
        fresh=[z for z in dataset.load_public(cache)["pool"] if z["id"] not in exclude]
    finally:
        dataset.RULE,dataset.SIZES=saved_rule,saved_sizes
    assert len(fresh)>=64
    return {"dev":fresh[:16],"holdout":fresh[16:64]}

def lock(path,data):
    blob=canonical(data)
    if path.exists() and path.read_bytes()!=blob:raise ValueError("lock mismatch: "+str(path))
    if not path.exists():atomic_bytes(path,blob)

def store(path,item):
    blob=gzip.compress(canonical(item),mtime=0)
    atomic_bytes(path,blob)
    atomic_bytes(path.with_suffix(".sha256"),(sha(blob)+"\n").encode())

def read(path):
    b=path.read_bytes()
    if sha(b)!=path.with_suffix(".sha256").read_text().strip():raise ValueError("receipt hash mismatch")
    return json.loads(gzip.decompress(b))

def context_run(back,item,nref,nreps,arms):
    refs=[]
    meta=back.context(item["prompt"])
    for side in ("R1","R2"):
        back.reset(seed("word-frontier-ref",side,item["id"]))
        counts=collections.Counter()
        for _ in range(nref//64):
            d=back.batch(64)
            counts.update(w if w is not None else "__INVALID__" for w in back.words(d))
        refs.append(dict(counts))
    rows=[]
    for rep in range(nreps):
        order=list(arms);random.Random(seed("word-frontier-order",item["id"],rep)).shuffle(order)
        for kind,n in order:
            src=seed("word-frontier-source",item["id"],rep)
            alg=seed("word-frontier-alg",item["id"],rep,kind,n)
            back.reset(src)
            t=back.clock()
            back.context(item["prompt"])
            o=Oracle(back,"word",64,t,cap=CAP,stop=TAU)
            y=None
            try:y=choose(o,random.Random(alg),kind,n)
            except Stop:pass
            back.sync();elapsed=back.clock()-t
            done=y is not None and elapsed<=TAU
            rows.append({"arm":f"{kind}_{n}","rep":rep,"src":src,"alg":alg,
                         "out":y if done else "__ABSTAIN__","returned_patch":o.marks.get(y) if done else None,
                         "physical":o.physical,"consumed_raw":o.raw,"valid":o.valid,
                         "status":"complete" if done else "censored","elapsed":elapsed,
                         "rmst":elapsed if done else TAU})
    assert len(rows)==nreps*len(arms)
    return {"id":item["id"],"context":meta,"reference_word_counts":refs,"trials":rows}

def power(c):
    d={x:n**ALPHA for x,n in c.items() if x!="__INVALID__"}
    if not d:raise ValueError("empty reference")
    z=sum(d.values());return {x:w/z for x,w in d.items()}

def mean_boot(a,tag):
    rr=random.Random(seed("word-frontier-ci",tag))
    bs=sorted(st.mean(rr.choices(a,k=len(a))) for _ in range(4000))
    return {"mean":st.mean(a),"ci95":[bs[100],bs[3899]]}

def summarize(payload):
    by=collections.defaultdict(dict)
    for c in payload:
        q1=power(c["reference_word_counts"][0]);q=power(c["reference_word_counts"][1])
        head=set(sorted(q1,key=lambda x:(-q1[x],x))[:5])
        arms=collections.defaultdict(list)
        for x in c["trials"]:arms[x["arm"]].append(x)
        for a,rs in arms.items():
            p={x:n/len(rs) for x,n in collections.Counter(r["out"] for r in rs).items()}
            by[a][c["id"]]=dict(
              delivery=1-p.get("__ABSTAIN__",0),rmst=st.mean(r["rmst"] for r in rs),
              p95=sorted(r["rmst"] for r in rs)[math.ceil(.95*len(rs))-1],
              physical=st.mean(r["physical"] for r in rs),
              signed_top5=sum(p.get(k,0)-q.get(k,0) for k in head),
              abs_top5=abs(sum(p.get(k,0)-q.get(k,0) for k in head)),
              uncond_plugin_tv=.5*sum(abs(p.get(k,0)-q.get(k,0)) for k in p.keys()|q.keys()))
    ans={}
    for a,rows in sorted(by.items()):
        ans[a]={m:mean_boot([v[m] for v in rows.values()],(a,m)) for m in next(iter(rows.values()))}
        ans[a]["vs_wald"]={m:mean_boot([rows[i][m]-by["wald_64"][i][m] for i in rows],(a,"wald",m)) for m in next(iter(rows.values()))}
    return {"contexts":len(payload),"arms":ans,
      "p95_definition":"mean of per-context nearest-rank p95 including deadline",
      "tv_definition":"unconditional empirical trial law (abstention included) vs independent R2 empirical powered law; not population TV"}

def main(a):
    a.out.mkdir(parents=True,exist_ok=True)
    if a.mock:
        panel={"dev":dataset.mock_public()["dev"][:2]}
    else:
        if a.stage=="holdout":
            dev=a.out/"dev"/"manifest.json"
            if not (a.out/"dev_summary.json").is_file() or not dev.is_file() or json.loads(dev.read_text()).get("mock") is not False:
                raise ValueError("run real development in this output root before holdout")
        panel=make_panel(a.out/"input/lambada.jsonl")
    back=Mock("L") if a.mock else Real(a.out/"calm_meta","L")
    root=a.out/a.stage;root.mkdir(exist_ok=True)
    if a.mock:nref,reps,arms=256,6,[("wald",64),("mode",256),("empirical",512),("factorial",512)]
    else:nref,reps,arms=(8192,24,ARMS) if a.stage=="dev" else (32768,96,ARMS)
    seen=set()
    config={"protocol":"word-frontier-a275-v1","mock":a.mock,"hardware":back.hardware,"runtime_id":back.runtime_id,
            "stage":a.stage,"reps":reps,"per_reference_half_raw":nref,"arms":arms,"deadline":TAU,"cap":CAP,
            "items":[(x["id"],sha(x["prompt"].encode())) for x in panel[a.stage]],
            "source_sha":sha(Path(__file__).read_bytes())}
    lock(root/"manifest.json",config)
    back.context(panel[a.stage][0]["prompt"]);back.batch(64);back.sync()
    rows=[]
    for item in panel[a.stage]:
        f=root/(item["id"]+".json.gz")
        if f.exists():
            if not f.with_suffix(".sha256").is_file():raise ValueError(f"unverified partial {f}")
            result=read(f)
            if result["id"]!=item["id"]:raise ValueError("bad receipt identity")
            print("SKIP_VERIFIED",item["id"],flush=True)
        else:
            result=context_run(back,item,nref,reps,arms);store(f,result)
            print("READY_TO_MIRROR",f.name,flush=True)
        if item["id"] in seen:raise ValueError("duplicate")
        seen.add(item["id"]);rows.append(result)
    atomic_bytes(a.out/(a.stage+"_summary.json"),canonical(summarize(rows)))
    print("SUMMARY_READY",a.stage,len(rows),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--stage",choices=("dev","holdout"),default="dev")
    p.add_argument("--mock",action="store_true")
    main(p.parse_args())
