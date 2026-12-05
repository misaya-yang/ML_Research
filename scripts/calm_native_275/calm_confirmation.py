"""Two frozen candidate profiles. Real GPU use begins only after explicit stage selection."""
from collections import Counter, deque
from hashlib import sha256
import argparse
import json
from math import comb
from pathlib import Path
import random
from statistics import mean, quantiles
import subprocess
import sys
from zipfile import ZipFile

ALPHA="2.75"
WORD_CAP=640
WORD_SLA=0.75
WORD_RESERVE=0.020
PATCH_SLA=2.0
SHORT_DEADLINES=(.050,.075,.100)
SHORT_POOLS=(256,384,512,640)
LENGTHS={"smoke":2,"dev":16,"holdout":48}
PATCH_STAGES={"smoke":"canary","dev":"dev","holdout":"holdout"}
PATCH_LENGTHS={"smoke":2,"dev":4,"holdout":24}
REPS={"word640":{"smoke":2,"dev":32},
      "patch1024":{"smoke":1,"dev":2,"holdout":8}}
STAGE2A_SHA="8c92505d35061dc986fd250048a8be3d82f4d7459b3553fb615f030cb0e0c5e0"

class Stop(Exception):
    pass

def canonical(d):
    return (json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()

def digest(b):
    return sha256(b).hexdigest()

def fixed_seed(*parts):
    return int(digest(canonical(parts))[:16],16) % (2**63-1)

def locked(p, data):
    b=canonical(data)
    if p.exists():
        if p.read_bytes()!=b:
            raise RuntimeError(f"protocol conflict at {p.name}")
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        t=p.with_suffix(".part")
        t.write_bytes(b)
        t.replace(p)

def weighted(rng,d):
    if not d:
        return None
    value=rng.random()*sum(d.values())
    for k,w in d.items():
        value-=w
        if value<0:return k
    return next(reversed(d))

def factorial(counts,beta):
    return {k:v*(v-1)*(v-.5)**beta for k,v in counts.items() if v>=2} or counts

def mix23(counts):
    def exact(k):
        w={x:comb(v,k) for x,v in counts.items() if v>=k}
        if w:return w
        return exact(k-1) if k>1 else {}
    result=Counter()
    for k,co in ((2,.25),(3,.75)):
        w=exact(k)
        z=sum(w.values())
        if z:result.update({x:co*v/z for x,v in w.items()})
    return result

class Pool:
    """Track physical prefetched rows and chronological consumption separately."""

    def __init__(self,backend,origin,deadline,profile,prefetch):
        self.back=backend
        self.origin=origin
        self.deadline=deadline
        self.word=profile=="word640"
        self.cap=WORD_CAP if self.word else None
        self.prefetch=prefetch
        self.physical=self.consumed=self.valid_consumed=0
        self.rows=deque()
        self.valid=Counter()
        self.first_raw_sha=None
        self.cutoff=None

    def tick(self):
        if self.back.clock()-self.origin>=self.deadline:
            self.cutoff="wall"
            raise Stop(self.cutoff)

    def fill(self,n):
        self.tick()
        if self.cap is not None and self.physical+n>self.cap:
            self.cutoff="raw_cap"
            raise Stop(self.cutoff)
        patches=self.back.batch(n)
        self.physical+=len(patches)
        if len(patches)!=n or any(len(patch)!=4 for patch in patches):
            raise RuntimeError("unexpected CALM patch shape")
        if self.first_raw_sha is None:
            self.first_raw_sha=digest(canonical(patches[:64 if self.word else 128]))
        values=self.back.words(patches) if self.word else patches
        if len(values)!=n:raise RuntimeError("short word readout")
        for name in values:
            if name is not None:self.valid[name]+=1
        self.rows.extend(values)
        self.tick()

    def draw_one(self):
        while True:
            self.tick()
            if not self.rows:self.fill(self.prefetch)
            label=self.rows.popleft()
            self.consumed+=1
            if label is not None:
                self.valid_consumed+=1
                return label

    def draw_batch(self,n):
        return [self.draw_one() for _ in range(n)]

def reference(back,prompt,identity,profile,side,n):
    back.reset(fixed_seed("20261204-independent-reference",identity,profile,side))
    back.context(prompt)
    counts=Counter()
    for _ in range(n//128):
        patches=back.batch(128)
        labels=back.words(patches) if profile=="word640" else [",".join(map(str,x)) for x in patches]
        counts.update(x if x is not None else "__INVALID__" for x in labels)
    if sum(counts.values())!=n:
        raise RuntimeError("short reference")
    return dict(counts)

def exact_trial(back,item,stage,rep,arm,profile,mode,wall,beta=None,target_raw=WORD_CAP):
    from collision_power import sample_collision
    from fractional_power import sample_old
    ident=item["id"]
    source=fixed_seed("20261204-paired-trial",profile,stage,ident,rep)
    rng=random.Random(fixed_seed("20261204-algorithm",profile,stage,ident,rep,arm,beta))
    back.reset(source)
    start=back.clock()
    prefill=back.context(item["prompt"])
    prefill_elapsed=back.clock()-start
    pool=Pool(back,start,wall,profile,64 if profile=="word640" else 1024)
    output=None
    used_fallback=False
    if profile=="word640" and (mode=="short" or arm=="wald_same640"):
        pool.deadline=wall-min(WORD_RESERVE,.1*wall)
    try:
        if profile=="patch1024":
            sampler=sample_old if arm=="cftp_mendo1024" else sample_collision
            output=sampler(pool,rng,ALPHA)
        elif arm=="wald_same640":
            try:
                output=sample_collision(pool,rng,ALPHA,r=2)
            except Stop:
                used_fallback=True
                output=weighted(rng,factorial(pool.valid,.75))
        else:
            try:
                for _ in range(target_raw//64):pool.fill(64)
            except Stop:
                if mode!="short":
                    raise
                used_fallback=True
            output=weighted(rng,mix23(pool.valid) if arm=="mix23" else factorial(pool.valid,beta))
    except Stop:
        pass
    back.sync()
    elapsed=back.clock()-start
    ok=output is not None and elapsed<=wall
    used_counts=used_fallback or (profile=="word640" and arm!="wald_same640" and pool.cutoff is None)
    valid_physical=sum(pool.valid.values())
    logical=pool.physical if used_counts else pool.consumed
    key=(",".join(map(str,output)) if isinstance(output,tuple) else output) if ok else "__ABSTAIN__"
    return dict(stage=stage,id=ident,rep=rep,arm=arm,beta=beta,source_seed=source,
                mode=mode,deadline_s=wall,target_raw=target_raw if profile=="word640" else None,
                out=key,delivered=ok,elapsed_s=elapsed,rmst=min(elapsed,wall) if ok else wall,
                prefill_s=prefill_elapsed,physical=pool.physical,logical=logical,
                valid_physical=valid_physical,valid_consumed=valid_physical if used_counts else pool.valid_consumed,
                unused_physical=pool.physical-logical,first_raw_sha=pool.first_raw_sha,
                cutoff=pool.cutoff,fallback=used_fallback,prompt_token_sha=prefill["token_sha"])

def history_lock(history):
    raw=history.read_bytes()
    data=json.loads(raw)
    groups=("word_frontier_dev","word_frontier_holdout","stage3_calm_quality")
    if not all(g in data and data[g]["ids"] for g in groups):
        raise RuntimeError("archive-derived deduplication requires all three historical ID lists")
    ids={x for v in data.values() for x in v["ids"]}
    hashes={x for v in data.values() for x in v.get("prompt_sha256",[])}
    return ids,hashes,digest(raw)

def check_panel(panel,history,out):
    ids,hashes,tag=history_lock(history)
    prompts=[row for rows in panel.values() for row in rows]
    if {k:len(v) for k,v in panel.items()}!=LENGTHS:
        raise ValueError("panel size changed")
    if len({p["id"] for p in prompts})!=len(prompts) or len({p["prompt_sha256"] for p in prompts})!=len(prompts):
        raise ValueError("duplicate candidate prompt")
    for p in prompts:
        if digest(p["prompt"].encode())!=p["prompt_sha256"] or p["id"] in ids or p["prompt_sha256"] in hashes:
            raise ValueError("historical prompt overlap or content hash change")
    locked(out/"panel_dedup.json",{"archive_lists_sha256":tag,"excluded_ids":len(ids),
           "excluded_prompt_hashes":len(hashes),"actual_overlap":0,
           "fresh_panel_sha256":digest(canonical(panel))})

def prepare_panel(source,out,history):
    sys.path.insert(0,str(source/"Claude_worksapce/A_STAR_Long/NextCard"))
    sys.path.insert(0,str(source/"Claude_worksapce/A_STAR_Long/calm_quality"))
    from guarded_deadline import panel
    d=panel(out/"dataset_cache")
    ids,hashes,_=history_lock(history)
    eligible=[x for x in d["dev"]+d["holdout"] if x["id"] not in ids and digest(x["prompt"].encode()) not in hashes]
    selected={"smoke":eligible[:2],"dev":eligible[2:18],"holdout":eligible[18:66]}
    data={k:[{"id":x["id"],"prompt":x["prompt"],"prompt_sha256":digest(x["prompt"].encode())}
             for x in items] for k,items in selected.items()}
    check_panel(data,history,out)
    locked(out/"fresh_panel.json",data)
    print(digest((out/"fresh_panel.json").read_bytes()),flush=True)

def prepare_patch_panel(out,contexts,archive):
    archive_sha=digest(archive.read_bytes())
    if archive_sha!=STAGE2A_SHA:
        raise RuntimeError("the frozen Stage2a archive has a different SHA-256")
    originals=json.loads(contexts.read_bytes())
    expected={}
    with ZipFile(archive) as z:
        for name in z.namelist():
            if not name.startswith("cells/") or not name.endswith(".json"):
                continue
            row=json.loads(z.read(name))
            expected.setdefault((row["stage"],row["idx"]),set()).add(row["prompt_token_sha"])
    panel={}
    for stage,original in PATCH_STAGES.items():
        panel[stage]=[]
        if len(originals[original])!=PATCH_LENGTHS[stage]:
            raise RuntimeError("Stage2a context count changed")
        for idx,prompt in enumerate(originals[original]):
            token_sha,=expected[original,idx]
            panel[stage].append({"id":f"stage2a-{original}-{idx:02d}","prompt":prompt,
                                 "prompt_token_sha":token_sha})
    locked(out/"patch_panel.json",{"contexts_sha256":digest(contexts.read_bytes()),
                                   "archive_sha256":archive_sha,"panel":panel})

def check_patch_tokenization(back,items):
    for item in items:
        # The legacy stopwatch excludes prefill and hashes plain json.dumps.
        ids=back.tk(item["prompt"]).input_ids
        if digest(json.dumps(ids).encode())!=item["prompt_token_sha"]:
            raise RuntimeError(f"Stage2a prompt token SHA changed for {item['id']}")

def native_preflight(source,out,profile):
    import torch
    import transformers
    import backend
    if transformers.__version__!="4.43.0" or not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("requires an existing CUDA BF16 Transformers 4.43.0 environment")
    present=subprocess.check_output(["nvidia-smi","--query-compute-apps=pid",
                                     "--format=csv,noheader,nounits"],text=True).strip()
    if present:raise RuntimeError("the GPU already has a compute process")
    src=Path(__import__("os").environ.get("A2_CALM_SOURCE_CACHE","/content/a2-pinned-calm"))/backend.CODE_REV/"models"
    if any(not (src/name).is_file() or digest((src/name).read_bytes())!=tag for name,tag in backend.SOURCES.items()):
        raise RuntimeError("existing pinned vendor source is missing or differs")
    __import__("os").environ["HF_HUB_OFFLINE"]="1"
    backend.MICRO=64 if profile=="word640" else 128
    return backend.Real(out/"calm_meta","L")

def read_rows(out,stage,mode):
    return [json.loads(z.read_bytes()) for z in sorted((out/"cells"/stage/mode).glob("*.json"))]

def tv_head(rows,ref,head):
    from collections import Counter
    q={k:v**2.75 for k,v in ref.items() if k!="__INVALID__"}
    z=sum(q.values())
    counts=Counter(row["out"] for row in rows)
    qh=[q.get(k,0.)/z for k in head]
    ph=[counts.get(k,0)/len(rows) for k in head]
    a=counts.get("__ABSTAIN__",0)/len(rows)
    return .5*(sum(abs(x-y) for x,y in zip(qh,ph))+a+abs((1-sum(ph)-a)-(1-sum(qh))))

def tv_full(rows,ref):
    q={k:v**2.75 for k,v in ref.items() if k!="__INVALID__"}
    z=sum(q.values())
    count=Counter(row["out"] for row in rows)
    return .5*sum(abs(count.get(k,0)/len(rows)-q.get(k,0.)/z) for k in count.keys()|q.keys())

def confidence(values,tag):
    rng=random.Random(fixed_seed("paired-context-ci",tag))
    b=sorted(mean(rng.choices(values,k=len(values))) for _ in range(4096))
    return [mean(values),b[102],b[3993]]

def p95(values):
    if len(values)==1:return values[0]
    return quantiles(values,n=100,method="inclusive")[94]

def metrics(rows):
    selected={}
    for arm,beta,count in sorted({(r["arm"],str(r["beta"]),r["target_raw"]) for r in rows}):
        current=[r for r in rows if r["arm"]==arm and str(r["beta"])==beta and r["target_raw"]==count]
        ids=sorted({r["id"] for r in current})
        key=f"{arm}-{beta}-{count}"
        selected[key]={"elapsed_p95_pooled":p95([r["elapsed_s"] for r in current]),
                       "elapsed_mean_context_p95":mean(p95([r["elapsed_s"] for r in current if r["id"]==k]) for k in ids),
                       "delivery":mean(r["delivered"] for r in current),
                       "fallback_delivery":mean(r["fallback"] and r["delivered"] for r in current),
                       "rmst":mean(r["rmst"] for r in current),
                       "physical_mean":mean(r["physical"] for r in current),
                       "logical_mean":mean(r["logical"] for r in current),
                       "physical_p95_pooled":p95([r["physical"] for r in current]),
                       "raw_prefetch_mean":mean(r["unused_physical"] for r in current),
                       "prefill_p95_pooled":p95([r["prefill_s"] for r in current])}
    return selected

def paired_timings(rows,primary):
    by_arm={}
    for row in rows:
        key=f"{row['arm']}-{row['beta']}-{row['target_raw']}"
        by_arm.setdefault(key,{})[(row["id"],row["rep"])]=row
    first=next((k for k in by_arm if k.startswith(primary+"-")),None)
    result={}
    if first is None:
        return result
    baseline=by_arm[first]
    for key,values in by_arm.items():
        if key==first:
            continue
        if values.keys()!=baseline.keys():
            raise RuntimeError("timing pair missing")
        by_context={}
        for group,one in baseline.items():
            other=values[group]
            by_context.setdefault(group[0],[]).append(
                (int(one["delivered"])-int(other["delivered"]),one["rmst"]-other["rmst"]))
        result[key]={"wald_minus_delivery":confidence([mean(x[0] for x in v) for v in by_context.values()],key+"delivery"),
                     "wald_minus_rmst_s":confidence([mean(x[1] for x in v) for v in by_context.values()],key+"rmst")}
    return result

def freeze_word(out,panel,reps):
    rows=read_rows(out,"dev","wide")
    ids=[x["id"] for x in panel["dev"]]
    scores={}
    for beta in (.5,.75,1.):
        values=[]
        for ident in ids:
            chosen=[r for r in rows if r["id"]==ident and r["arm"]=="factorial" and r["beta"]==beta]
            if len(chosen)!=reps:raise RuntimeError("development cells incomplete")
            p,q=json.loads((out/"refs"/"dev"/f"{ident}.json").read_text())["halves"]
            for a,b in ((p,q),(q,p)):
                head=sorted((k for k in a if k!="__INVALID__"),key=lambda k:(-a[k],k))[:16]
                values.append(tv_head(chosen,b,head))
        scores[str(beta)]=sum(values)/len(values)
    best=min(scores,key=lambda k:(scores[k],k))
    cheap_p95=max(p95([r["elapsed_s"] for r in rows if r["arm"]==m and (m=="mix23" or r["beta"]==float(best))])
                  for m in ("mix23","factorial"))
    short=next((d for d in SHORT_DEADLINES if d>=cheap_p95),SHORT_DEADLINES[-1])
    ret={"beta":float(best),"scores":scores,"wide_dev_slowest_cheap_pooled_p95":cheap_p95,
         "short_deadline_s":short,"short_candidates_s":SHORT_DEADLINES,
         "grid_reaches_cheap_p95":short>=cheap_p95,"dev_sha":digest(canonical(rows)),
         "criterion":"factorial by dev TV; first grid deadline at or above slower cheap dev pooled p95, otherwise grid maximum"}
    locked(out/"factorial_frozen.json",ret)
    return ret

def freeze_short(out,panel,reps,beta,deadline):
    rows=read_rows(out,"dev","short")
    ids=[x["id"] for x in panel["dev"]]
    scores={}
    picks={}
    for arm in ("factorial","mix23"):
        one={}
        for raw in SHORT_POOLS:
            values=[]
            for ident in ids:
                r=[r for r in rows if r["id"]==ident and r["arm"]==arm and r["target_raw"]==raw]
                if len(r)!=reps:raise RuntimeError("short development cells incomplete")
                p,q=json.loads((out/"refs"/"dev"/f"{ident}.json").read_text())["halves"]
                for a,b in ((p,q),(q,p)):
                    head=sorted((k for k in a if k!="__INVALID__"),key=lambda k:(-a[k],k))[:16]
                    values.append(tv_head(r,b,head))
            one[raw]=mean(values)
        picks[arm]=min(one,key=lambda raw:(one[raw],raw))
        scores[arm]=one
    locked(out/"short_frozen.json",{"deadline_s":deadline,"factorial_beta":beta,
           "raw_caps":picks,"scores":scores,"dev_sha":digest(canonical(rows))})

def word_preservation(out,stage,rows):
    summaries={}
    paired={}
    ids=sorted({r["id"] for r in rows})
    for arm,beta,count in sorted({(r["arm"],str(r["beta"]),r["target_raw"]) for r in rows}):
        key=f"{arm}-{beta}-{count}"
        head_values,full_values=[],[]
        for ident in ids:
            group=[r for r in rows if r["arm"]==arm and str(r["beta"])==beta and
                   r["target_raw"]==count and r["id"]==ident]
            p,q=json.loads((out/"refs"/stage/f"{ident}.json").read_text())["halves"]
            head_values.append(mean(tv_head(group,b,sorted((k for k in a if k!="__INVALID__"),
                                    key=lambda k:(-a[k],k))[:16]) for a,b in ((p,q),(q,p))))
            full_values.append(mean(tv_full(group,b) for b in (p,q)))
        summaries[key]={"tv_top16_tail_and_abstain":confidence(head_values,key+"head"),
                        "tv_full":confidence(full_values,key+"full")}
        paired[key]=(head_values,full_values)
    selected={}
    for h,(top,full) in paired.items():
        if not h.startswith("wald_same640-"):continue
        for k,(other,other_full) in paired.items():
            if h==k:continue
            selected[k]={"wald_minus_tv_top16":confidence([a-b for a,b in zip(top,other)],k+"delta_head"),
                         "wald_minus_tv_full":confidence([a-b for a,b in zip(full,other_full)],k+"delta_full")}
    return {"arms":summaries,"paired_to_wald":selected}

def stage_cells(out,panel,config,back,n,schedule):
    for item in panel[config.stage]:
        if config.profile=="word640" and config.stage!="smoke":
            dest=out/"refs"/config.stage/f"{item['id']}.json"
            if not dest.is_file():
                locked(dest,{"id":item["id"],"halves":[reference(back,item["prompt"],item["id"],config.profile,x,config.ref_draws) for x in (0,1)]})
        for rep in range(n):
            order=[(mode,wall,arm,beta,raw) for mode,wall,arms in schedule for arm,beta,raw in arms]
            random.Random(fixed_seed("interleave",config.profile,config.stage,item["id"],rep)).shuffle(order)
            token_shas=set()
            raw_shas=set()
            for mode,wall,arm,beta,raw in order:
                label=f"{item['id']}-{rep:03d}-{arm}-{beta}-{raw}.json"
                path=out/"cells"/config.stage/mode/label
                if not path.exists():
                    row=exact_trial(back,item,config.stage,rep,arm,config.profile,mode,wall,beta,raw)
                    locked(path,row)
                else:
                    row=json.loads(path.read_bytes())
                token_shas.add(row["prompt_token_sha"])
                if row["first_raw_sha"] is not None:
                    raw_shas.add(row["first_raw_sha"])
            if len(token_shas)!=1 or len(raw_shas)>1:
                raise RuntimeError(f"prompt or shared raw prefix changed for {item['id']} rep {rep}")
    for mode,wall,arms in schedule:
        rows=read_rows(out,config.stage,mode)
        if len(rows)!=len(panel[config.stage])*n*len(arms):raise RuntimeError("incomplete phase")
        primary="wald_same640" if config.profile=="word640" else "wald1024"
        summary={"deadline_s":wall,"rows":len(rows),"metrics":metrics(rows),
                 "paired_timings":paired_timings(rows,primary),"sha256":digest(canonical(rows))}
        if config.profile=="word640" and config.stage!="smoke":
            summary["preservation"]=word_preservation(out,config.stage,rows)
        locked(out/f"{config.stage}.{mode}.summary.json",summary)
        print(config.stage,mode,len(rows),sum(z["delivered"] for z in rows),flush=True)

def run(config):
    source,out=config.source.resolve(),config.out.resolve()
    qual=source/"Claude_worksapce/A_STAR_Long/calm_quality"
    sys.path.insert(0,str(qual))
    word=config.profile=="word640"
    panel_file=out/("fresh_panel.json" if word else "patch_panel.json")
    if config.stage=="panel":
        if word:
            prepare_panel(source,out,config.history)
        else:
            prepare_patch_panel(out,config.patch_contexts,config.patch_archive)
        return
    panel=json.loads(panel_file.read_bytes())
    if word:
        check_panel(panel,config.history,out)
    else:
        if panel["archive_sha256"]!=STAGE2A_SHA:
            raise RuntimeError("expected the original Stage2a panel")
        panel=panel["panel"]
        if {k:len(v) for k,v in panel.items()}!=PATCH_LENGTHS:
            raise RuntimeError("Stage2a panel dimensions changed")
    frozen=short=None
    if config.stage=="holdout":
        if not (out/"dev.done.json").is_file():raise RuntimeError("preflight and dev are required")
        if config.profile=="word640":
            frozen=json.loads((out/"factorial_frozen.json").read_bytes())
            short=json.loads((out/"short_frozen.json").read_bytes())
    if config.stage=="dev" and not (out/"smoke.done.json").is_file():
        raise RuntimeError("smoke receipt required")
    back=native_preflight(source,out,config.profile)
    if not word:
        check_patch_tokenization(back,[item for items in panel.values() for item in items])
    locked(out/"hardware_protocol.json",{"profile":config.profile,"alpha":ALPHA,
           "panel_sha256":digest(panel_file.read_bytes()),"hardware":back.hardware,
           "runtime_id":back.runtime_id,
           "configured_reps":REPS[config.profile],
           "word_cap":WORD_CAP,"word_sla":WORD_SLA,"word_margin":WORD_RESERVE,
           "patch_sla":PATCH_SLA,"short_deadline_grid":SHORT_DEADLINES,"short_pool_grid":SHORT_POOLS,
           "history_sha256":digest(config.history.read_bytes()) if word else None,
           "script_sha256":digest(Path(__file__).read_bytes())})
    n=config.confirm_reps if word and config.stage=="holdout" else REPS[config.profile][config.stage]
    locked(out/f"{config.stage}.design.json",{"reps_per_context":n,
           "reference_draws_per_half":config.ref_draws if word and config.stage!="smoke" else 0})
    back.context(panel[config.stage][0]["prompt"])
    back.batch(64 if config.profile=="word640" else 128)
    back.sync()
    if config.profile=="patch1024":
        schedule=[("patch",PATCH_SLA,[("cftp_mendo1024",None,0),("wald1024",None,0)])]
    else:
        betas=(.5,.75,1.) if config.stage=="dev" else ((frozen["beta"],) if frozen else (.75,))
        arms=[("wald_same640",None,640),("mix23",None,640)]+[("factorial",b,640) for b in betas]
        schedule=[("wide",WORD_SLA,arms)]
        if short:
            arms=[("wald_same640",None,640),("mix23",None,short["raw_caps"]["mix23"]),
                  ("factorial",short["factorial_beta"],short["raw_caps"]["factorial"])]
            schedule.append(("short",short["deadline_s"],arms))
    stage_cells(out,panel,config,back,n,schedule)
    if config.profile=="word640" and config.stage=="dev":
        frozen=freeze_word(out,panel,n)
        arms=[("wald_same640",None,640)]+[(m,frozen["beta"] if m=="factorial" else None,k)
                                         for m in ("factorial","mix23") for k in SHORT_POOLS]
        dev_short=[("short",frozen["short_deadline_s"],arms)]
        stage_cells(out,panel,config,back,n,dev_short)
        freeze_short(out,panel,n,frozen["beta"],frozen["short_deadline_s"])
    reports=[p.name for p in sorted(out.glob(f"{config.stage}.*.summary.json"))]
    locked(out/f"{config.stage}.done.json",{"reports":reports})

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--history",type=Path)
    p.add_argument("--patch-contexts",type=Path)
    p.add_argument("--patch-archive",type=Path)
    p.add_argument("--profile",choices=("word640","patch1024"),required=True)
    p.add_argument("--stage",choices=("panel","smoke","dev","holdout"),required=True)
    p.add_argument("--ref-draws",type=int,default=32768)
    p.add_argument("--confirm-reps",type=int)
    a=p.parse_args()
    if a.profile=="word640" and a.history is None:
        p.error("word640 requires --history")
    if a.profile=="word640" and a.stage=="holdout" and (a.confirm_reps is None or a.confirm_reps<1):
        p.error("word640 holdout requires the dev-frozen --confirm-reps")
    if a.profile=="patch1024" and a.stage=="panel" and not (a.patch_contexts and a.patch_archive):
        p.error("patch1024 panel requires --patch-contexts and --patch-archive")
    if a.ref_draws<128 or a.ref_draws%128:
        p.error("--ref-draws must be a positive multiple of 128")
    run(a)
