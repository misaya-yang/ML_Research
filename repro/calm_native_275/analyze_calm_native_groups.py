#!/usr/bin/env python3
"""Verify/score CALM native exact alpha=1.5 group receipts (directory or ZIP).

Primary exact comparison: all M=32 delivered by both 65,536 physically charged
rows and 4s. Predeclared exact comparators include weighted_serial, vector_mendo, and registered optimized/joint controls.
Secondary .25/.5/1/2/4 seconds × 65,536/131,072 rows. No survivor-only
latency or conditional exactness claims. No upload, no model/device access.
"""
from argparse import ArgumentParser
from collections import Counter
import gzip
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path, PurePosixPath
import random
import re
import sys
import zipfile
import numpy as np

LEAD = "weighted_prefix"  # legacy receipts without an explicit lead_arm
SIMPLE_LEAD = "simple_prefix"
SIMPLE_NATIVE_PROTOCOL = "native-group-termination-v1"
TERMINATIONS = ("complete", "draw_cutoff", "wall_cutoff", "post_sync_wall_cutoff")
MIN_DEV_PRIMARY_CONTEXTS = 2
REQUIRED_CONTROLS = ("vector_mendo", "weighted_serial")
CONTROLS = (*REQUIRED_CONTROLS, "vector_mendo_c", "ml_prefix")

def control_family(lead):
    return CONTROLS if lead==LEAD else (*CONTROLS,LEAD)
TIMES = (.25, .5, 1., 2., 4.)
BUDGETS = (65536, 131072)
PRIMARY = (65536, 4.)
ALPHA = .05
SEED = 20261204
MICRO = 64  # src protocol.py, checked alongside the pinned native source
HEX = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
MAX_COMPRESSED = 1 << 22
MAX_EXPANDED = 1 << 24

class Invalid(ValueError):
    pass

def req(c, text):
    if not c:
        raise Invalid(text)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def order_seed(id_, rep):
    return int(digest(canonical(("joint-a15-order",id_,rep)))[:16],16)%(2**63-1)

def as_int(x, lo=0):
    return type(x) is int and x>=lo

def finite(x):
    return type(x) in (int,float) and math.isfinite(x)

def dhex(x):
    return isinstance(x,str) and HEX.fullmatch(x) is not None

def parse(data, where):
    def reject_(s):
        raise Invalid(f"nonfinite JSON constant {s} at {where}")
    def pairs(ps):
        d={}
        for k,v in ps:
            req(k not in d, f"duplicate JSON key {k} at {where}")
            d[k]=v
        return d
    try:
        return json.loads(data,parse_constant=reject_,object_pairs_hook=pairs)
    except (UnicodeError, json.JSONDecodeError) as e:
        raise Invalid(f"invalid JSON at {where}: {e}") from e

def flat_scope(paths, stage):
    names=[p for p in paths if p.name=="manifest.json"]
    if stage is not None:
        same=[p for p in names if p.parent.name==stage]
        if same:
            names=same
    req(len(names)==1,"need one stage manifest; specify --stage or use a stage-scoped input")
    return names[0].parent

class Archive:
    """Normalize stage folder without extracting arbitrary archive members."""
    def __init__(self, path, stage=None):
        self.z=None;self.path=Path(path);self.prefix=None
        if self.path.is_dir():
            if (self.path/"manifest.json").is_file():
                self.prefix=self.path
            else:
                available=[s for s in ("dev","holdout") if (self.path/s/"manifest.json").is_file()]
                if stage is not None:
                    available=[s for s in available if s==stage]
                req(len(available)==1,"need one stage directory; specify --stage")
                self.prefix=self.path/available[0]
            self.members={p.name:p for p in self.prefix.iterdir() if p.is_file()}
        else:
            req(self.path.is_file() and zipfile.is_zipfile(self.path),"input must be a stage/run folder or ZIP")
            self.z=zipfile.ZipFile(self.path)
            paths={}
            for i in self.z.infolist():
                if i.is_dir():continue
                p=PurePosixPath(i.filename)
                req(not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename,"unsafe ZIP member")
                req(p not in paths,"duplicate ZIP member")
                paths[p]=i
            self.prefix=flat_scope(paths,stage)
            self.members={p.name:v for p,v in paths.items() if p.parent==self.prefix}
        req("manifest.json" in self.members,"no manifest in stage scope")
    def __enter__(self):
        return self
    def __exit__(self,*_):
        if self.z:self.z.close()
    def get(self,name,limit=MAX_COMPRESSED):
        req(name in self.members,f"missing archive entry {name}")
        path=self.members[name]
        if self.z:
            req(path.file_size<=limit,f"oversized archive entry {name}")
            return self.z.read(path)
        req(not path.is_symlink() and path.stat().st_size<=limit,f"unsafe/oversized entry {name}")
        return path.read_bytes()

def strict_simple(m):
    return m.get("receipt_protocol")==SIMPLE_NATIVE_PROTOCOL


def check_manifest(m, stage=None):
    req(isinstance(m, dict),"manifest not a mapping")
    req(type(m.get("real")) is bool,"manifest real must be a bool")
    req(m.get("stage") in ("dev","holdout") and (stage is None or m["stage"]==stage),"bad manifest stage")
    for k in ("raw","prefetch","M","reps"):
        req(as_int(m.get(k),1),f"bad manifest {k}")
    req(m["prefetch"]%MICRO==0 and m["raw"]%MICRO==0,"physical caps not aligned to microbatch")
    req(finite(m.get("seconds")) and m["seconds"]>0,"bad manifest seconds")
    req(dhex(m.get("source_sha")),"invalid native source hash")
    req(isinstance(m.get("hardware"),dict),"missing hardware identity")
    mock_hardware=(m["hardware"].get("gpu")=="MOCK_NO_GPU" or "mock_clock" in m["hardware"])
    req(m["real"] != mock_hardware,"manifest real flag does not agree with hardware")
    req(isinstance(m.get("arms"), list) and m["arms"] and all(isinstance(a,str) and ID.fullmatch(a) for a in m["arms"]),"bad arm list")
    req(len(m["arms"])==len(set(m["arms"])),"duplicate manifest arm")
    lead=m.get("lead_arm",LEAD)
    req(isinstance(lead,str) and lead in (LEAD,SIMPLE_LEAD),"invalid preregistered lead arm")
    if "lead_arm" in m:
        req(lead in m["arms"],"registered lead arm is absent")
    if SIMPLE_LEAD in m["arms"]:
        req(lead==SIMPLE_LEAD and finite(m.get("simple_L")) and m["simple_L"]>0
            and as_int(m.get("simple_B"),1),"simple lead configuration is absent")
        if m["real"]:
            req(strict_simple(m),"simple native receipts lack the strict termination protocol")
            req(set(m["arms"])=={SIMPLE_LEAD,LEAD,*CONTROLS},"strict native stage must have exactly the six registered exact arms")
    if "receipt_protocol" in m:
        req(strict_simple(m) and SIMPLE_LEAD in m["arms"],"unrecognized native receipt protocol")
        req(m.get("prefill_included") is True,"strict receipt omits shared timed prefill")
        if m["stage"]=="holdout":
            req(dhex(m.get("qualified_dev_manifest_sha")) and dhex(m.get("qualified_dev_receipts_sha")),
                "strict holdout omits qualification digests")
    items=m.get("items")
    req(isinstance(items,list) and items and all(isinstance(x,list) and len(x)==2 and isinstance(x[0],str) and ID.fullmatch(x[0]) and dhex(x[1]) for x in items),"bad manifest items")
    req(len({x[0] for x in items})==len(items),"duplicate context ID")
    req(len({x[1] for x in items})==len(items),"duplicate prompt SHA: cannot call it an independent context")
    for k in ("weighted_m","weighted_packet"):
        if LEAD in m["arms"]:req(as_int(m.get(k),2 if k=="weighted_m" else 1),f"invalid lead {k}")
    return m

def verify_optional_prefix(trace, row, m, at):
    # This is a structural supplement, not attestation that the trace came from
    # a real sampler. States not resolved before the index cutoff are irrelevant.
    req(isinstance(trace,dict) and trace.get("schema")=="ordered-prefix-v1",f"{at}: unknown prefix trace")
    packets=trace.get("packets")
    req(isinstance(packets,list) and packets,f"{at}: empty prefix trace")
    W=m["M"]*m["weighted_packet"]; needed=m["M"]
    total_attempts=0
    for j,p in enumerate(packets):
        req(isinstance(p,dict) and p.get("tickets")==W,f"{at}: wrong fixed packet proposal count")
        r=p.get("resolved_prefix"); ac=p.get("accepted_in_resolved_prefix"); sel=p.get("selected")
        req(as_int(r,1) and r<=W,f"{at}: bad resolved prefix")
        for a in (ac,sel):
            req(isinstance(a,list) and all(as_int(i) and i<r for i in a)
                and all(u<v for u,v in zip(a,a[1:])),f"{at}: bad or out-of-order attempt indices")
        req(sel==ac[:needed],f"{at}: selected fastest/later ticket, not earliest successful indices")
        needed-=len(sel); total_attempts+=W
        if j<len(packets)-1:
            req(needed>0 and r==W,f"{at}: later packet before exhausted older packet")
        else:
            req(needed==0 and sel and r>=sel[-1]+1,f"{at}: unresolved final prefix")
    req(total_attempts*m["weighted_m"]<=row["valid_consumed"],f"{at}: uncharged announced proposal tickets")
    req(trace.get("out_sha")==digest(canonical(row["outputs"])),f"{at}: outputs/trace hash mismatch")

def check_row(r,m,id_):
    req(isinstance(r,dict),f"{id_}: row not an object")
    a=r.get("arm"); rep=r.get("rep")
    at=f"{id_}/{rep}/{a}"
    req(isinstance(a,str) and a in m["arms"] and as_int(rep) and rep<m["reps"],f"{at}: unexpected rep/arm")
    e=r.get("elapsed"); t=m["seconds"]
    done=r.get("delivered")
    req(finite(e) and e>=0 and type(done) is bool,f"{at}: bad elapsed/delivered")
    req(finite(r.get("rmst")) and math.isclose(r["rmst"],e if done else t,rel_tol=1e-12,abs_tol=1e-12),f"{at}: inconsistent RMST ledger")
    for field in ("raw_physical","raw_consumed","valid_consumed","bursts"):
        req(as_int(r.get(field)),f"{at}: bad {field}")
    b,c,v,n=r["raw_physical"],r["raw_consumed"],r["valid_consumed"],r["bursts"]
    x=m["prefetch"]; cap=m["raw"]; actual_max=(cap+x-1)//x
    req(n<=actual_max and b==min(n*x,cap),f"{at}: physical/burst ledger; uncharged or over-cap batch")
    req(0<=v<=c<=b<=cap,f"{at}: invalid consumed/physical/raw cap")
    req(c>=max(0,(n-1)*x),f"{at}: discarded uncharged earlier FIFO full burst")
    req((b==0 and r.get("first_raw_sha") is None) or (b>0 and dhex(r.get("first_raw_sha"))),f"{at}: bad first raw prefix digest")
    req("outputs" in r and "first_raw_sha" in r,f"{at}: output/prefix field missing")
    if strict_simple(m) or "prompt_token_sha" in r:
        req(dhex(r.get("prompt_token_sha")),f"{at}: invalid/missing prompt token SHA")
    if strict_simple(m) or "termination" in r:
        reason=r.get("termination")
        req(reason in TERMINATIONS and done==(reason=="complete"),f"{at}: invalid/missing termination or delivery mismatch")
        if reason=="draw_cutoff":
            req(b==c==cap,f"{at}: draw cutoff before consuming the paid raw cap")
        if reason in ("wall_cutoff","post_sync_wall_cutoff"):
            req(e>t,f"{at}: wall cutoff before deadline")
    outputs=r["outputs"]
    if done:
        req(e<=t,f"{at}: claimed delivery despite post-deadline return")
        req(isinstance(outputs,list) and len(outputs)==m["M"] and all(isinstance(y,str) and y and len(y)<4096 for y in outputs),f"{at}: invalid complete output vector")
        if a in (LEAD,SIMPLE_LEAD,*CONTROLS,"weighted_fifo","fifo","separate_pareto"):
            witness=sum((3*cnt+1)//2 for cnt in Counter(outputs).values())
            req(v>=witness,f"{at}: fewer consumed valid labels than necessary joint rarity witness")
        if a==LEAD:
            req(v>=m["M"]*m["weighted_packet"]*m["weighted_m"],f"{at}: successful prefix skipped charged ticket proposals")
            if "prefix_audit" in r:verify_optional_prefix(r["prefix_audit"],r,m,at)
        if a==SIMPLE_LEAD:
            req(v>=m["simple_B"],f"{at}: simple group skipped charged proposal tickets")
    else:
        req(outputs is None,f"{at}: exposed partial/late result as output")
        req("prefix_audit" not in r,f"{at}: certified selected outputs despite non-delivery")
    return r

def load_archive(path,stage=None,manifest_sha=None):
    with Archive(path,stage) as z:
        mb=z.get("manifest.json")
        h=digest(mb)
        if manifest_sha is not None:
            req(dhex(manifest_sha) and h==manifest_sha,"external manifest hash does not match")
        m=check_manifest(parse(mb,"manifest.json"),stage)
        expected={id_+s for id_,_ in m["items"] for s in (".json.gz",".json.sha256")}
        actual={n for n in z.members if n.endswith((".json.gz",".json.sha256"))}
        req(expected==actual,"missing/unlisted context receipts; no survivor analysis")
        hashes={}; contexts=[]; trace_groups=0
        for id_,_ in m["items"]:
            fn=id_+".json.gz";raw=z.get(fn);hs=digest(raw)
            want=z.get(id_+".json.sha256",256).decode("ascii").strip()
            req(hs==want,f"{id_}: archive checksum mismatch")
            try:
                with gzip.GzipFile(fileobj=BytesIO(raw)) as gz:data=gz.read(MAX_EXPANDED+1)
            except (OSError,EOFError) as e:
                raise Invalid(f"{id_}: invalid gzip archive") from e
            req(len(data)<=MAX_EXPANDED,f"{id_}: gzip receipt exceeds size cap")
            ent=parse(data,id_)
            req(isinstance(ent,dict) and ent.get("id")==id_ and isinstance(ent.get("rows"),list),f"{id_}: wrong context receipt")
            rows=ent["rows"];na=len(m["arms"])
            req(len(rows)==m["reps"]*na,f"{id_}: incomplete rep/arm set")
            pairs=[];hashes[id_]=hs;prompt_tokens=set()
            for rep in range(m["reps"]):
                group=rows[rep*na:(rep+1)*na]
                expected_order=m["arms"][:]
                random.Random(order_seed(id_,rep)).shuffle(expected_order)
                for r in group:
                    check_row(r,m,id_)
                    trace_groups+=int("prefix_audit" in r)
                    if "prompt_token_sha" in r:prompt_tokens.add(r["prompt_token_sha"])
                req([r["arm"] for r in group]==expected_order and all(r["rep"]==rep for r in group),
                    f"{id_}/{rep}: unordered/duplicated arms or randomized execution order mismatch")
                prefix={r["first_raw_sha"] for r in group if r["first_raw_sha"] is not None}
                req(len(prefix)<=1,f"{id_}/{rep}: different paired raw source prefix")
                pairs.append(group)
            if strict_simple(m):
                req(len(prompt_tokens)==1,f"{id_}: context/prompt token drift across arms or repetitions")
            contexts.append((id_,pairs))
    return dict(manifest=m,manifest_sha=h,receipts=hashes,contexts=contexts,trace_groups=trace_groups)

def receipt_set_sha(loaded):
    return digest(canonical(loaded["receipts"]))


def primary_success(r):
    return r["delivered"] and r["raw_physical"]<=PRIMARY[0] and r["elapsed"]<=PRIMARY[1]


def qualify_dev(loaded):
    """Qualification is symmetric: evidence from any registered exact arm counts.

    Whole all-abstention, or one isolated passing context, cannot justify
    opening the native holdout. In particular a weak lead must not be exempted
    from holdout solely because a stronger comparator delivered and it did not.
    """
    m=loaded["manifest"]
    req(m["real"] and m["stage"]=="dev" and strict_simple(m) and len(loaded["contexts"])==16,
        "strict qualification requires all 16 real development contexts")
    req(m["M"]==32 and m["raw"]==131072 and m["seconds"]==4. and m["prefetch"]==1024,
        "strict qualification differs from the frozen M32 physical service")
    arms=(SIMPLE_LEAD,*CONTROLS,LEAD)
    by_arm={a:0 for a in arms}
    n_contexts=0
    for _,reps in loaded["contexts"]:
        here=False
        for rows in reps:
            for r in rows:
                if r["arm"] in by_arm and primary_success(r):
                    here=True;by_arm[r["arm"]]+=1
        n_contexts+=here
    req(n_contexts>=MIN_DEV_PRIMARY_CONTEXTS,
        f"native dev floor: only {n_contexts} context(s) with a full group under the primary caps; need {MIN_DEV_PRIMARY_CONTEXTS}")
    return dict(contexts_with_primary_delivery=n_contexts,primary_deliveries_by_registered_arm=by_arm)


def one_sided_floor(x,a):
    """Valid finite-sample floor for equally weighted independent clusters (not necessarily IID).
       AM-GM E prod(1+d_i)/(1+mu)^n<=1 under mean expectation <=mu; invert Markov."""
    if np.any(x<=-1.):
        return -1.
    return float(np.expm1((np.log(a)+np.log1p(x).sum())/len(x)))

def ci_joint(x, bootstrap, rng):
    """Two-sided pointwise paired bootstrap and one-sided joint lower band.
       No claim of universal validity when prompt clusters share drifts."""
    x=np.asarray(x,dtype=float)
    n,K=x.shape; mu=x.mean(0)
    se=x.std(0,ddof=1)/np.sqrt(n) if n>1 else np.zeros(K)
    lo_inv=np.asarray([one_sided_floor(x[:,k],ALPHA/K) for k in range(K)])
    if n<2:
        return [(float(mu[k]),None,None,float(lo_inv[k])) for k in range(K)]
    boots=[]
    for offset in range(0,bootstrap,2000):
        indices=rng.integers(0,n,size=(min(2000,bootstrap-offset),n))
        boots.append(x[indices].mean(1))
    b=np.concatenate(boots)
    pct=np.quantile(b,[.025,.975],axis=0)
    ok=se>0; lb=np.full(K,np.nan)
    if np.any(ok):
        cv=float(np.quantile(np.max((b[:,ok]-mu[ok])/se[ok],axis=1),.95))
        lb[ok]=np.maximum(-1.,mu[ok]-cv*se[ok])
    return [(float(mu[k]),pct[:,k].tolist(),float(lb[k]) if ok[k] else None,float(lo_inv[k])) for k in range(K)]

def summarize(loaded,bootstrap=20000):
    m=loaded["manifest"]; arms=m["arms"]; ns=len(loaded["contexts"]); nr=m["reps"]
    lead=m.get("lead_arm",LEAD); family=control_family(lead)
    raw=m["raw"]; tmax=float(m["seconds"]); N=ns*nr
    budgets=[b for b in BUDGETS if b<=raw] or [raw]
    times=[t for t in TIMES if t<=tmax] or [tmax]
    if tmax < TIMES[-1] and tmax not in times: times.append(tmax)
    points=[(b,t) for b in budgets for t in times]
    pk=points.index(PRIMARY) if PRIMARY in points else None
    C=np.zeros((ns,len(arms),len(points))); T=np.zeros_like(C)
    prows={a:[] for a in arms}; orders={a:Counter() for a in arms}
    n_pairs_same_prefix=0; n_prefix_partial=0; n_prefix_zero=0
    relative={a:{"lead_first":[], "control_first":[]} for a in family if a in arms and lead in arms}
    for i,(_, reps) in enumerate(loaded["contexts"]):
        for rs in reps:
            prefix_nonempty=sum(r["first_raw_sha"] is not None for r in rs)
            n_pairs_same_prefix+=prefix_nonempty==len(rs)
            n_prefix_partial+=0<prefix_nonempty<len(rs); n_prefix_zero+=prefix_nonempty==0
            for rr,r in enumerate(rs):
                a=r["arm"]; j=arms.index(a);orders[a][rr+1]+=1;prows[a].append(r)
                for k,(b,t) in enumerate(points):
                    ok=r["delivered"] and r["elapsed"]<=t and r["raw_physical"]<=b
                    C[i,j,k]+=int(ok)/nr
                    T[i,j,k]+=(r["elapsed"] if ok else t)/nr
            if pk is not None:
                pos={r["arm"]:n for n,r in enumerate(rs)}
                P={r["arm"]:int(primary_success(r)) for r in rs}
                for b in relative:
                    key="lead_first" if pos[lead]<pos[b] else "control_first"
                    relative[b][key].append(P[lead]-P[b])
    outputs=[]
    for k,(b,t) in enumerate(points):
        z={}
        for j,a in enumerate(arms):
            R=prows[a]
            delivered=sorted(r["elapsed"] for r in R if r["delivered"] and r["raw_physical"]<=b and r["elapsed"]<=t)
            # Percentiles are over all requests, not over survivors.
            QQ={}
            for pct in (.5,.95):
                rank=math.ceil(pct*N)
                QQ[str(pct)]=float(delivered[rank-1]) if rank<=len(delivered) else None
            z[a]=dict(delivered=len(delivered),requests=N,rate=float(C[:,j,k].mean()),rmst_s=float(T[:,j,k].mean()),
                       completion_quantiles_s=QQ,quantiles_not_identified_beyond_this_joint_cap=[p for p,v in QQ.items() if v is None])
        outputs.append(dict(physical_rows=b,wall_seconds=t,arms=z))
    other=[a for a in family if lead in arms and a in arms]
    cmporder=[(k,b) for k in range(len(points)) for b in other]
    if cmporder:
        diff=np.column_stack([C[:,arms.index(lead),k]-C[:,arms.index(a),k] for k,a in cmporder])
        rng=np.random.default_rng(SEED)
        stats=ci_joint(diff,bootstrap,rng)
        upper_r=np.column_stack([(T[:,arms.index(a),k]-T[:,arms.index(lead),k])/points[k][1] for k,a in cmporder])
        rstats=ci_joint(upper_r,bootstrap,rng)
        pst=ci_joint(diff[:,[i for i,(k,a) in enumerate(cmporder) if k==pk]],bootstrap,rng) if pk is not None else []
        for ix,(k,a) in enumerate(cmporder):
            mean,pt,ba,fm=stats[ix]; col=diff[:,ix]
            r=dict(delta_rate=mean,paired_pointwise_95=pt,bootstrap_95_lower_joint_grid=ba,
                   bounded_95_lower_joint_grid=fm,contexts_win_tie_loss=[int((col>1e-14).sum()),int((abs(col)<=1e-14).sum()),int((col< -1e-14).sum())],
                   delta_rmst_s=float((T[:,arms.index(lead),k]-T[:,arms.index(a),k]).mean()))
            _,rt_pt,rt_boot,rt_fin=rstats[ix];t=points[k][1]
            r.update(delta_rmst_pointwise_95_s=[-t*rt_pt[1],-t*rt_pt[0]] if rt_pt else None,
                     delta_rmst_bootstrap_95_upper_joint_grid_s=-t*rt_boot if rt_boot is not None else None,
                     delta_rmst_bounded_95_upper_joint_grid_s=-t*rt_fin)
            if k==pk:
                _,_,pa,pf=pst[other.index(a)]
                r.update(bootstrap_95_lower_joint_primary=pa,bounded_95_lower_joint_primary=pf)
            outputs[k].setdefault("prefix_minus_control",{})[a]=r
    spending={}
    for a,R in prows.items():
        spending[a]={"mean_physical_spent_at_recorded_limits":float(np.mean([r["raw_physical"] for r in R])),
             "mean_unused_prefetch_at_recorded_limits":float(np.mean([r["raw_physical"]-r["raw_consumed"] for r in R])),
             "mean_invalid_consumed_at_recorded_limits":float(np.mean([r["raw_consumed"]-r["valid_consumed"] for r in R])),
             "failure_requests":sum(not r["delivered"] for r in R),
             "termination_counts":dict(Counter(r.get("termination","legacy_unspecified") for r in R)),
             "wall_overran_success_guard_failures":sum(not r["delivered"] and r["elapsed"]>tmax for r in R),
             "physical_limit_reached_failures":sum(not r["delivered"] and r["raw_physical"]==raw for r in R),
             "ambiguous_early_non_delivery":sum(not r["delivered"] and r["elapsed"]<=tmax and r["raw_physical"]<raw for r in R),
             "max_elapsed_including_overrun":max(r["elapsed"] for r in R)}
    pjson=outputs[pk] if pk is not None else None
    if pjson is not None and "prefix_minus_control" in pjson:
        pjson["strongest_observed_exact_control"] = max(other,key=lambda a:pjson["arms"][a]["rate"])
        pjson["delta_vs_strongest_primary"] = pjson["prefix_minus_control"][pjson["strongest_observed_exact_control"]]
        bound = min(r["bounded_95_lower_joint_primary"] for r in pjson["prefix_minus_control"].values())
        pjson["bounded_95_lower_vs_all_registered_exact_controls"] = bound
        if len(other) == 2:
            pjson["bounded_95_lower_vs_either_exact_control"] = bound
    primary_all_abstained=pjson is not None and not any(v["delivered"] for v in pjson["arms"].values())
    classification="MOCK_ONLY" if not m["real"] else "NATIVE_DEVELOPMENT_ONLY" if m["stage"]=="dev" else "NATIVE_HOLDOUT_UNVERIFIED_PROTOCOL_LOCK"
    if m["real"] and primary_all_abstained:
        classification=("NATIVE_DEVELOPMENT_INCONCLUSIVE_NO_PRIMARY_DELIVERY" if m["stage"]=="dev"
                        else "NATIVE_HOLDOUT_UNVERIFIED_INCONCLUSIVE_NO_PRIMARY_DELIVERY")
    return dict(classification=classification,primary_all_abstained=primary_all_abstained,registered_lead_arm=lead,manifest_sha=loaded["manifest_sha"],source_sha=m["source_sha"],
        method="Raw and wall condition together. For RMST all unsuccessful group attempts receive the cutoff. No extrapolated uncapped p95, no logit/no empirical proof of exactness.",
        bootstrap={"resamples":bootstrap,"seed":SEED,"unit":"entire prompt cluster, all reps and arms together",
                   "coverage":"primary family contains all registered controls present in the manifest, grid family all predeclared cells × controls. Finite bound requires independent clusters; bootstrap is asymptotic. Secondary shape is not new primary."},
        exactness_trace_note="Structural proposed-prefix trace checked if present. Equal raw-prefix hash is only first microbatch, not proof of joint law or actual experiment execution. No comparative quality from completed-only labels.",
        manifest=m,verified_prompt_receipt_hashes=loaded["receipts"],n_contexts=ns,n_per_arm=N,
        pair_raw_prefix_counts={"all_present_equal":n_pairs_same_prefix,"partial_present_equal":n_prefix_partial,"all_absent":n_prefix_zero},
        structurally_audited_prefix_groups=loaded["trace_groups"],raw_query_spending_all_attempts=spending,
        randomized_order_position_counts={a:dict(sorted(v.items())) for a,v in orders.items()},
        primary_order_sensitivity_descriptive={a:{k:{"n":len(x),"delta":float(np.mean(x)) if x else None} for k,x in d.items()} for a,d in relative.items()},
        primary=pjson,secondary=outputs)

def check_paper(hold,dev,source_sha):
    m=hold["manifest"];d=dev["manifest"]
    req(m["stage"]=="holdout" and m["real"] and m["hardware"].get("gpu") and m["M"]==32,"paper mode requires real native M32 holdout")
    req(len(m["items"])==48 and len(d["items"])==16 and d["stage"]=="dev" and d["real"],"complete 48 holdout +16 real dev prompts required")
    req(m["raw"]==131072 and m["seconds"]==4. and m["prefetch"]==1024,"paper raw/prefetch/time protocol lock differs")
    lead=m.get("lead_arm",LEAD)
    req(lead==d.get("lead_arm",LEAD),"dev/holdout registered lead arm differs")
    required=(LEAD,*REQUIRED_CONTROLS)
    if lead==SIMPLE_LEAD:
        required=(*required,SIMPLE_LEAD,"vector_mendo_c","ml_prefix")
        req(m.get("simple_L")==d.get("simple_L")==1. and m.get("simple_B")==d.get("simple_B")==1024,
            "predeclared simple lead setting differs")
        req(strict_simple(m) and strict_simple(d) and m["reps"]==d["reps"],
            "simple dev/holdout strict protocol or repeat count differs")
        dependency_names=("simple_joint_gate/native_simple.py","analyze_calm_native_groups.py")
        deps=m.get("dependencies")
        req(isinstance(deps,dict) and all(dhex(deps.get(n)) for n in dependency_names),
            "strict run has unpinned simple/scorer dependencies")
        req(deps["analyze_calm_native_groups.py"]==digest(Path(__file__).read_bytes()),"strict receipt was qualified under a different scorer")
        req(m["qualified_dev_manifest_sha"]==dev["manifest_sha"] and m["qualified_dev_receipts_sha"]==receipt_set_sha(dev),
            "holdout did not bind this exact qualified development archive")
        qualify_dev(dev)
    req(all(a in m["arms"] and a in d["arms"] for a in required), "paper comparator missing from dev or holdout")
    req(m["arms"]==d["arms"],"unregistered or missing holdout arm")
    req(m["source_sha"]==source_sha==d["source_sha"],"not the externally approved matched source")
    for k,v in {"weighted_L":16.,"weighted_m":8,"weighted_packet":16,"weighted_serial_L":4.,"weighted_serial_m":4}.items():
        req(m.get(k)==v==d.get(k),f"paper gate config differs: {k}")
    req(not ({i for i,_ in m["items"]}&{i for i,_ in d["items"]}) and not ({s for _,s in m["items"]}&{s for _,s in d["items"]}),"dev vs holdout context/prompt overlap")
    for k in ("M","raw","seconds","prefetch"):
        req(m[k]==d[k],f"mismatched native dev protocol {k}")
    req(m["hardware"].get("weights")==d["hardware"].get("weights"),"dev/holdout native weights differ")
    if "vector_mendo_c" in m["arms"]:
        host=m.get("host_c")
        req(isinstance(host,dict) and host==d.get("host_c") and host.get("protocol")=="native-host-v1"
            and host.get("arm")=="vector_mendo_c" and host.get("max_valid_per_dispatch")==128,
            "C comparator host protocol differs or is absent")
        hashes=host.get("source_shas")
        required={"native_host_controls/"+name for name in ("__init__.py","kernel.py","warm_scan.c")}
        req(isinstance(hashes,dict) and set(hashes)==required and all(dhex(x) for x in hashes.values()),
            "C comparator sources are not pinned")
        req(m.get("dependencies")==d.get("dependencies") and isinstance(m.get("dependencies"),dict)
            and all(m["dependencies"].get(k)==v for k,v in hashes.items()),"C control dependency mismatch")
        req(all(m["hardware"].get(k)==d["hardware"].get(k) for k in ("gpu","source_rev")),
            "C comparator GPU/source differs across stages")

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path);p.add_argument("--out",type=Path);p.add_argument("--stage",choices=("dev","holdout"))
    p.add_argument("--expect-manifest",help="external SHA-256 of stage manifest")
    p.add_argument("--paper",action="store_true",help="require registered real M32 and verified dev manifest/source")
    p.add_argument("--dev-archive",type=Path);p.add_argument("--expect-dev-manifest")
    p.add_argument("--expect-source");p.add_argument("--bootstrap",type=int,default=20000)
    a=p.parse_args()
    try:
        req(a.bootstrap>=1000,"at least 1000 cluster resamples")
        hold=load_archive(a.archive,a.stage,a.expect_manifest)
        if a.expect_source is not None:
            req(dhex(a.expect_source) and hold["manifest"]["source_sha"]==a.expect_source, "external source hash does not match")
        if a.paper:
            req(a.dev_archive and all(dhex(v) for v in (a.expect_dev_manifest,a.expect_manifest,a.expect_source)),
                "paper mode requires --dev-archive and three external --expect-* digests")
            dev=load_archive(a.dev_archive,"dev",a.expect_dev_manifest)
            check_paper(hold,dev,a.expect_source)
        x=summarize(hold,a.bootstrap)
        if a.paper:
            x["classification"]=("NATIVE_HOLDOUT_INCONCLUSIVE_NO_PRIMARY_DELIVERY" if x["primary_all_abstained"]
                                 else "NATIVE_HOLDOUT_PROTOCOL_AND_RECEIPTS_VALIDATED")
            x["verified_dev_manifest_sha"]=dev["manifest_sha"]
        raw=json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n"
        if a.out:a.out.write_text(raw)
        else:sys.stdout.write(raw)
    except (OSError,UnicodeError,KeyError,TypeError,zipfile.BadZipFile,Invalid) as e:
        p.exit(2,f"Invalid experiment receipt: {e}\n")
if __name__=="__main__":
    main()
