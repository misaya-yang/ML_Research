"""Native preflight for paired CALM-L independent exact word groups (alpha=1.5)."""
import argparse
from collections import Counter, defaultdict, deque
from contextlib import ExitStack
import gzip
import hashlib
import heapq
import json
import math
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"Claude_worksapce/A_STAR_Long/calm_quality"))
import dataset
from backend import Mock, Real
from protocol import canonical, sha, seed, atomic_bytes
from samplers import Oracle, Stop

BETA=.5
NATIVE_C_ARM="vector_mendo_c"
NATIVE_C_NAMESPACE="native-host-v1"
NATIVE_C_MAX_WARM=128
SIMPLE_ARM="simple_prefix"
SIMPLE_L=1.0
SIMPLE_B=1024
SIMPLE_NATIVE_PROTOCOL="native-group-termination-v1"
SIMPLE_REQUIRED_NATIVE={"weighted_prefix","weighted_serial","vector_mendo",NATIVE_C_ARM,"ml_prefix",SIMPLE_ARM}
NATIVE_C_FILES=("__init__.py","kernel.py","warm_scan.c")
NATIVE_C_FLAGS=("-O3","-std=c11","-shared","-fPIC")


def _host_modules():
    # Support both the original script invocation and Python module import.
    if __package__:
        from .native_host_controls import kernel
    else:
        from native_host_controls import kernel
    return kernel


def _native_source_hashes():
    directory=Path(__file__).resolve().parent/"native_host_controls"
    return {"native_host_controls/"+name:sha((directory/name).read_bytes()) for name in NATIVE_C_FILES}


def _host_preflight(kernel, state):
    """Deterministic CPU-only comparison; a real backend is never constructed."""
    cases=[
        (3,128,4096,4.,1),
        (32,128,4096,4.,2),
        (32,128,64,4.,3),
        (32,128,4096,.04,4),
    ]
    results=[]
    for M,prefetch,cap,wall,tag in cases:
        auxiliary=seed("joint-a15-native-c-smoke-aux",tag)
        def replay(fast):
            backend=Mock("L")
            backend.reset(seed("joint-a15-native-c-smoke-raw",tag))
            started=backend.clock()
            backend.context("mock "+str(tag))
            oracle=Oracle(backend,"word",prefetch,started,cap=cap,stop=wall)
            out=None
            cutoff=None
            try:
                if fast:
                    adapter=kernel.FastFIFO(oracle,Stop,trace=True)
                    out=state.arm(adapter,M,auxiliary,max_warm=NATIVE_C_MAX_WARM)
                else:
                    out=vector_mendo(oracle,kernel.SplitMix(auxiliary),M)
            except Stop as e:
                cutoff=str(e)
            mapping=adapter.marks if fast else oracle.marks
            ledger=(oracle.physical,oracle.raw,oracle.valid,oracle.bursts,oracle.first_raw_sha)
            return out,cutoff,ledger,mapping
        reference=replay(False)
        candidate=replay(True)
        if candidate!=reference:
            raise RuntimeError(f"native Mendo C preflight failed (label ordering or charge ledger, case {tag})")
        results.append(candidate[1] or "complete")
    if results!=["complete","complete","draw_cutoff","wall_cutoff"]:
        raise RuntimeError(f"native Mendo C preflight failed to exercise all required cases: {results}")
    return results


def _build_host_kernel(stack,cc):
    compiler=shutil.which(cc)
    if not compiler:
        raise RuntimeError(f"opt-in native Mendo compiler is unavailable: {cc}")
    source_dir=Path(__file__).resolve().parent/"native_host_controls"
    build=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="calm-native-host-")))
    library=build/"warm_scan.so"
    sources=_native_source_hashes()
    c_source=build/"warm_scan.c"
    c_source.write_bytes((source_dir/"warm_scan.c").read_bytes())
    if sha(c_source.read_bytes())!=sources["native_host_controls/warm_scan.c"]:
        raise RuntimeError("native C source changed during preflight")
    try:
        version=subprocess.run([compiler,"--version"],check=True,capture_output=True,text=True,timeout=10).stdout
        subprocess.run([compiler,*NATIVE_C_FLAGS,str(c_source),"-o",str(library),"-lm"],
                       check=True,capture_output=True,text=True,timeout=60)
    except (OSError,subprocess.SubprocessError) as e:
        summary=(getattr(e,"stderr",None) or str(e)).strip()
        raise RuntimeError(f"native Mendo C build failed: {summary[:1000]}") from e
    kernel=_host_modules()
    scanner=kernel.Scan(library)
    state=kernel.NativeState(scanner.lib)
    results=_host_preflight(kernel,state)
    if _native_source_hashes()!=sources:
        raise RuntimeError("native host sources changed during preflight")
    # The temporary binary is intentionally absent from receipts; pin its inputs
    # and compiler/ABI identity, not an ephemeral linker path or a copied binary.
    metadata=dict(protocol=NATIVE_C_NAMESPACE,arm=NATIVE_C_ARM,max_valid_per_dispatch=NATIVE_C_MAX_WARM,
                  compiler=Path(compiler).name,compiler_version=(version.splitlines() or [""])[0],
                  platform=sys.platform,machine=platform.machine(),compiler_flags=[*NATIVE_C_FLAGS,"-lm"],
                  preflight=results,source_shas=sources)
    return kernel,state,metadata


def ticket(oracle,rng,scale):
    x=oracle.draw_one()
    a=rng.random()<(1-BETA)/(1-BETA+scale)
    if not a and oracle.draw_one()!=x:return None
    return x,a


def weighted_ticket(oracle,rng,L,m):
    counts=Counter(oracle.draw_batch(m));labels=list(counts)
    first=[counts[x]*(counts[x]-1) for x in labels]
    second=[(m-1)*counts[x]/L for x in labels]
    W=sum(first)+sum(second); a=rng.random()*W<sum(first)
    x=rng.choices(labels,weights=first if a else second)[0]
    if a:
        counts[x]-=2
    else:
        counts[x]-=1
        z=rng.choices(labels,weights=[counts[y] for y in labels])[0]
        counts[z]-=1
    v=max(counts.values(),default=0)
    D=sum(y*(y-1)+(m-1)*y/L for y in counts.values())+4*v+2+2*(m-1)/L
    if not 0<W<=D*(1+1e-12):raise AssertionError("bad weighted ticket ceiling")
    return (x,a) if rng.random()*D<W else None


def clocks(oracle,rng,queues,scale,weighted=False,need=None,ml=False):
    """Literal merged marked process. Each valid source draw is spent once."""
    timers=[]; cur={}; accepted={}; t=0.
    pending={idx for q in queues.values() for idx,_ in q}
    order=sorted(pending)
    resolved=0
    prefix_success=0
    def close(slot):
        nonlocal resolved,prefix_success
        pending.remove(slot)
        if need is None:return False
        while resolved<len(order) and order[resolved] not in pending:
            prefix_success+=order[resolved] in accepted
            resolved+=1
            if prefix_success>=need:return True
        return False
    def begin(label,now):
        if not queues[label]:return
        slot,a=queues[label].popleft()
        u=1-rng.random()
        if ml:
            expiry=now+scale*rng.gammavariate(.5,1.)*((1-u)*(1+u)/(u*u))
        elif weighted and a:
            # On U in (0,1), sample density 2(1-U), then t=L U².
            u=min(u,1-rng.random())
            expiry=now+scale*u*u
        elif weighted:
            expiry=now+scale*u**(-1/BETA)
        else:
            expiry=now+(scale*u**(-1/BETA) if a else scale*u**(1/(1-BETA)))
        cur[label]=(slot,a,now)
        heapq.heappush(timers,(expiry,slot,label))
    for label in queues:begin(label,0.)
    while cur:
        t+=rng.expovariate(1)
        while timers and timers[0][0]<t:
            expiry,slot,label=heapq.heappop(timers)
            state=cur.get(label)
            if state is None or state[0]!=slot:continue
            _,a,_=cur.pop(label)
            if a==weighted:accepted[slot]=label
            if close(slot):return accepted
            begin(label,expiry)
        if not cur:break
        label=oracle.draw_one()
        if label in cur:
            slot,a,started=cur.pop(label)
            if (weighted and not a) or (not weighted and a and t-started>=scale):accepted[slot]=label
            if close(slot):return accepted
            begin(label,t)
    return accepted


def raw_group(oracle,rng,M,scale,packet,share,weighted_m=0,stop_prefix=False,one_ticket=False,ml=False):
    xs=[]
    while len(xs)<M:
        q=defaultdict(deque)
        for i in range(1 if one_ticket else M*packet):
            v=(weighted_ticket(oracle,rng,scale,weighted_m) if weighted_m else ticket(oracle,rng,scale))
            if v is not None:
                x,t=v;q[x].append((i,t))
        if share:
            accepted=clocks(oracle,rng,q,scale,weighted_m>0,M-len(xs) if stop_prefix else None,ml)
        else:
            accepted={}
            for x,queue in q.items():
                for task in queue:
                    accepted.update(clocks(oracle,rng,{x:deque([task])},scale,weighted_m>0))
        xs.extend(accepted[i] for i in sorted(accepted))
    return xs[:M]


def vector_mendo(oracle,rng,M):
    """Independent lanes on one physical FIFO; presample each gate's rejection index.

    For beta=.5, arcsine R and geometric K conditional on R have
    P(K>=j)=prod_(ell<j)(1−beta/ell). Matching at the rejection index wins.
    """
    def cutoff():
        u=max(rng.random(),2.0**-54)
        z=(math.pi/2)*u
        lnR=2*math.log(math.sin(z)) if u<.5 else math.log1p(-math.cos(z)**2)
        return 1+int(math.log(max(rng.random(),2.0**-54))/lnR)
    labels={i:oracle.draw_one() for i in range(M)}
    remaining=[cutoff() for _ in range(M)]
    done={}
    while labels:
        for i,goal in tuple(labels.items()):
            if oracle.draw_one()==goal:
                done[i]=goal;del labels[i]
            else:
                remaining[i]-=1
                if not remaining[i]:
                    labels[i]=oracle.draw_one();remaining[i]=cutoff()
    return [done[i] for i in range(M)]


def approximate(oracle,rng,M,n,pool,kind):
    def draw_group(size,reps):
        c=Counter(oracle.draw_batch(size))
        vals=list(c)
        if kind=="factorial":
            w=[v*math.sqrt(v-1) for v in c.values()]
            if not any(w):w=list(c.values())
        else:w=[v**1.5 for v in c.values()]
        return rng.choices(vals,weights=w,k=reps)
    if pool:return draw_group(n,M)
    return [draw_group(max(1,n//M),1)[0] for _ in range(M)]


def arm(oracle,rng,args,kind):
    if kind=="fifo":return raw_group(oracle,rng,args.M,args.scale,args.packet,True)
    if kind=="separate_pareto":return raw_group(oracle,rng,args.M,args.scale,args.packet,False)
    if kind=="vector_mendo":return vector_mendo(oracle,rng,args.M)
    if kind==NATIVE_C_ARM:
        host=getattr(args,"_native_host_runtime",None)
        if host is None:raise RuntimeError("uninitialized opt-in native Mendo C control")
        kernel,state=host
        return state.arm(kernel.FastFIFO(oracle,Stop),args.M,rng.getrandbits(64),max_warm=NATIVE_C_MAX_WARM)
    if kind==SIMPLE_ARM:
        if __package__:
            from .simple_joint_gate.native_simple import simple_prefix
        else:
            from simple_joint_gate.native_simple import simple_prefix
        return simple_prefix(oracle,rng,args.M,L=SIMPLE_L,B=SIMPLE_B)
    if kind=="weighted_fifo":return raw_group(oracle,rng,args.M,args.weighted_L,args.weighted_packet,True,args.weighted_m)
    if kind=="weighted_prefix":return raw_group(oracle,rng,args.M,args.weighted_L,args.weighted_packet,True,args.weighted_m,True)
    if kind=="ml_prefix":return raw_group(oracle,rng,args.M,32.,args.weighted_packet,True,16,True,ml=True)
    if kind=="weighted_serial":return raw_group(oracle,rng,args.M,args.weighted_serial_L,1,False,args.weighted_serial_m,one_ticket=True)
    if kind=="adaptive_exact":
        # Pilot uses no returned label and never shares sampled labels with
        # the selected exact kernel. Future FIFO rows are IID and all paid.
        observed=Counter(oracle.draw_batch(128))
        if max(observed.values())>=16:
            return vector_mendo(oracle,rng,args.M)
        return raw_group(oracle,rng,args.M,args.weighted_L,args.weighted_packet,True,args.weighted_m,True)
    if kind.startswith(("shared_","independent_")):
        a,k=kind.split("_",1)
        return approximate(oracle,rng,args.M,args.approx_draws,a=="shared",k)
    raise ValueError(kind)


def panel(args):
    if not args.real:return {"dev":dataset.mock_public()["dev"][:2],"holdout":[]}
    original=dataset.load_public(args.out/"public.jsonl")
    seen={x["id"] for subset in original.values() for x in subset}
    saved=dataset.RULE,dataset.SIZES
    try:
        dataset.RULE="word-frontier-alpha275-dec03-frozen-v1";dataset.SIZES={"pool":600}
        old=[z for z in dataset.load_public(args.out/"public.jsonl")["pool"] if z["id"] not in seen]
        seen.update(z["id"] for z in old[:64])
        dataset.RULE="calm-exact-iid-m-group-fresh-a15-v1";dataset.SIZES={"pool":400}
        fresh=[z for z in dataset.load_public(args.out/"public.jsonl")["pool"] if z["id"] not in seen]
    finally:
        dataset.RULE,dataset.SIZES=saved
    if len(fresh)<64:raise RuntimeError("cannot construct disjoint native panel")
    return {"dev":fresh[:16],"holdout":fresh[16:64]}


def _frozen_config(a):
    config=dict(raw=a.raw,seconds=a.seconds,M=a.M,scale=a.scale,packet=a.packet,
                weighted_L=a.weighted_L,weighted_m=a.weighted_m,weighted_packet=a.weighted_packet,
                weighted_serial_L=a.weighted_serial_L,weighted_serial_m=a.weighted_serial_m,
                prefetch=a.prefetch,approx_draws=a.approx_draws,arms=a.arms)
    if SIMPLE_ARM in a.arms:
        config.update(lead_arm=SIMPLE_ARM,simple_L=SIMPLE_L,simple_B=SIMPLE_B,
                      receipt_protocol=SIMPLE_NATIVE_PROTOCOL)
    return config


def main(a):
    enabled=getattr(a,"enable_native_host_c",False)
    preflight_only=getattr(a,"native_host_preflight_only",False)
    cc=getattr(a,"host_cc",None)
    if len(a.arms)!=len(set(a.arms)):
        raise ValueError("duplicate arms do not receive an equal tuning budget")
    if preflight_only and not enabled:
        raise ValueError("native host preflight-only requires --enable-native-host-c")
    if cc and not enabled:
        raise ValueError("--host-cc requires --enable-native-host-c")
    if not preflight_only and ((NATIVE_C_ARM in a.arms)!=enabled):
        raise ValueError("vector_mendo_c and --enable-native-host-c must be selected together")
    if enabled and not preflight_only and not {"vector_mendo",NATIVE_C_ARM}<=set(a.arms):
        raise ValueError("C host qualification requires both reference and C Mendo arms on every paired prompt")
    if not preflight_only and a.real and SIMPLE_ARM in a.arms and SIMPLE_REQUIRED_NATIVE!=set(a.arms):
        raise ValueError("native simple lead requires exactly the six preregistered independent and jointly-exact arms")
    with ExitStack() as stack:
        runtime=None
        if enabled:
            kernel,state,host_meta=_build_host_kernel(stack,cc or "cc")
            runtime=(kernel,state)
        else:
            host_meta=None
        if preflight_only:
            print("NATIVE_C_HOST_PREFLIGHT",json.dumps(host_meta,sort_keys=True),flush=True)
            return
        a._native_host_runtime=runtime
        try:
            return _run(a,host_meta)
        finally:
            a._native_host_runtime=None


def _strict_dev_archive(path,a,ds):
    if __package__:
        from . import analyze_calm_native_groups as scorer
    else:
        import analyze_calm_native_groups as scorer
    # Use the same complete read-only structural parser as the paper scorer
    # before a model is even constructed. A matching sidecar is not sufficient.
    qualified=scorer.load_archive(path,"dev",a.dev_manifest_sha)
    d=qualified["manifest"]
    expected=[(p["id"],sha(p["prompt"].encode())) for p in ds["dev"]]
    if d["items"]!=[list(x) for x in expected]:
        raise ValueError("dev contexts do not match the fixed panel and prompt hashes")
    if d["reps"]!=a.reps:
        raise ValueError("strict native dev and holdout repeat counts differ")
    scorer.qualify_dev(qualified)
    return dict(qualified_dev_manifest_sha=qualified["manifest_sha"],
                qualified_dev_receipts_sha=scorer.receipt_set_sha(qualified))


def _run(a,host_meta):
    has_simple=SIMPLE_ARM in a.arms
    root=(a.out/"native-host-simple-v1" if has_simple else
          a.out/NATIVE_C_NAMESPACE if host_meta is not None else a.out)
    source_sha=sha(Path(__file__).read_bytes())
    dependency_root=ROOT/"Claude_worksapce/A_STAR_Long/calm_quality"
    dependencies={x:sha((dependency_root/x).read_bytes()) for x in ("backend.py","dataset.py","protocol.py","samplers.py","fractional_power.py")}
    if host_meta is not None:
        current=_native_source_hashes()
        if current!=host_meta["source_shas"]:
            raise RuntimeError("native host sources do not match the kernel preflight")
        dependencies.update(current)
    if has_simple:
        here=Path(__file__).resolve().parent
        for dep in ("simple_joint_gate/native_simple.py","analyze_calm_native_groups.py"):
            dependencies[dep]=sha((here/dep).read_bytes())
    experiment=_frozen_config(a)
    qualified_dev={}
    stage=root/a.stage;lock=stage/"manifest.json"
    if lock.exists():
        old=json.loads(lock.read_text())
        config=dict(experiment,real=a.real,source_sha=source_sha,dependencies=dependencies,reps=a.reps,
                    stage=a.stage,host_c=host_meta)
        if any(old.get(k)!=v for k,v in config.items()):
            raise ValueError("existing frozen manifest changed; use a fresh output namespace, old receipts are unchanged")
    root.mkdir(parents=True,exist_ok=True)
    ds=panel(a)
    if a.stage=="holdout":
        p=root/"dev"/"manifest.json"
        if not a.real or not p.exists() or not json.loads(p.read_text()).get("real"):
            raise ValueError("real dev required")
        if not a.dev_manifest_sha or sha(p.read_bytes())!=a.dev_manifest_sha:
            raise ValueError("exact dev manifest hash required before opening holdout")
        dev=json.loads(p.read_text())
        if dev.get("stage")!="dev":
            raise ValueError("invalid native development stage")
        if host_meta is not None:
            paired=dict(experiment,source_sha=source_sha,dependencies=dependencies,host_c=host_meta)
            if any(dev.get(k)!=v for k,v in paired.items()):
                raise ValueError("C holdout requires the same compiled source, physical settings and arm list as its own dev")
        if len(dev["items"])!=16:
            raise ValueError("complete 16 native development prompts required; smoke is not enough")
        if has_simple:
            if a.limit is not None and a.limit!=len(ds["holdout"]):
                raise ValueError("strict native holdout requires the full fixed panel")
            qualified_dev=_strict_dev_archive(p.parent,a,ds)
        else:
            for id_,_ in dev["items"]:
                receipt=p.parent/(id_+".json.gz")
                expected=receipt.with_suffix(".sha256")
                if not receipt.is_file() or not expected.is_file() or sha(receipt.read_bytes())!=expected.read_text().strip():
                    raise ValueError("unverified dev prompt: "+id_)
        if {i for i,_ in dev["items"]}&{x["id"] for x in ds["holdout"]}:
            raise ValueError("native dev/holdout overlap")
    back=Real(root/"metadata","L") if a.real else Mock("L")
    if a.stage=="holdout" and host_meta is not None:
        if any(dev["hardware"].get(k)!=back.hardware.get(k) for k in ("gpu","weights","source_rev")):
            raise ValueError("C holdout GPU model or model weights differ from the native dev qualification")
    stage.mkdir(exist_ok=True)
    cases=ds[a.stage][:a.limit] if a.limit else ds[a.stage]
    manifest=dict(dependencies=dependencies,real=a.real,stage=a.stage,items=[(p["id"],sha(p["prompt"].encode())) for p in cases],
        hardware=back.hardware,runtime_id=back.runtime_id,prefill_included=True,reps=a.reps,
        source_sha=source_sha,**experiment,**qualified_dev)
    if host_meta is not None:
        manifest["host_c"]=host_meta
    if lock.exists() and lock.read_bytes()!=canonical(manifest):raise ValueError("manifest changed")
    if not lock.exists():atomic_bytes(lock,canonical(manifest))
    for p in cases:
        dst=stage/(p["id"]+".json.gz")
        check=dst.with_suffix(".sha256")
        if dst.exists():
            if not check.exists() or check.read_text().strip()!=sha(dst.read_bytes()):
                raise ValueError("bad existing checkpoint")
            continue
        rows=[]
        for rep in range(a.reps):
            order=list(a.arms);random.Random(seed("joint-a15-order",p["id"],rep)).shuffle(order)
            for kind in order:
                back.reset(seed("joint-a15-raw",p["id"],rep))
                started=back.clock();meta=back.context(p["prompt"])
                o=Oracle(back,"word",a.prefetch,started,cap=a.raw,stop=a.seconds)
                ys=None
                reason="complete"
                try: ys=arm(o,random.Random(seed("joint-a15-arm",p["id"],rep,kind)),a,kind)
                except Stop as exc:
                    reason=str(exc)
                    if reason not in ("draw_cutoff","wall_cutoff"):
                        raise RuntimeError(f"unexpected native stop {p['id']}/{rep}/{kind}: {reason!r}") from exc
                else:
                    # A broken sampler must never silently become an abstention.
                    if not isinstance(ys,list) or len(ys)!=a.M or any(not isinstance(y,str) or not y or len(y)>=4096 for y in ys):
                        raise RuntimeError(f"malformed complete group at {p['id']}/{rep}/{kind}: expected {a.M} word labels")
                back.sync()
                elapsed=back.clock()-started
                if reason=="complete" and elapsed>a.seconds:
                    reason="post_sync_wall_cutoff"
                done=reason=="complete"
                if reason=="draw_cutoff" and not o.raw==o.physical==a.raw:
                    raise RuntimeError(f"premature raw cutoff at {p['id']}/{rep}/{kind}")
                if reason in ("wall_cutoff","post_sync_wall_cutoff") and not elapsed>a.seconds:
                    raise RuntimeError(f"premature clock cutoff at {p['id']}/{rep}/{kind}")
                rows.append(dict(arm=kind,rep=rep,delivered=done,elapsed=elapsed,raw_physical=o.physical,
                    raw_consumed=o.raw,valid_consumed=o.valid,bursts=o.bursts,first_raw_sha=o.first_raw_sha,prompt_token_sha=meta["token_sha"],
                    termination=reason,outputs=ys if done else None,rmst=elapsed if done else a.seconds))
        blob=gzip.compress(canonical(dict(id=p["id"],rows=rows)),mtime=0)
        atomic_bytes(dst,blob);atomic_bytes(check,(sha(blob)+"\n").encode())
        print("READY",p["id"],len(rows),flush=True)
    print("MANIFEST",sha(lock.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--stage",choices=("dev","holdout"),default="dev")
    p.add_argument("--real",action="store_true");p.add_argument("--dev-manifest-sha")
    p.add_argument("--raw",type=int,default=131072);p.add_argument("--seconds",type=float,default=4.)
    p.add_argument("--M",type=int,default=32);p.add_argument("--prefetch",type=int,default=1024)
    p.add_argument("--packet",type=int,default=32);p.add_argument("--scale",type=float,default=.25)
    p.add_argument("--weighted-L",type=float,default=16.);p.add_argument("--weighted-m",type=int,default=8)
    p.add_argument("--weighted-serial-L",type=float,default=4.);p.add_argument("--weighted-serial-m",type=int,default=4)
    p.add_argument("--weighted-packet",type=int,default=16)
    p.add_argument("--reps",type=int,default=4);p.add_argument("--limit",type=int)
    p.add_argument("--approx-draws",type=int,default=32768)
    p.add_argument("--arms",nargs="+",default=["fifo","vector_mendo","separate_pareto","shared_factorial","independent_factorial"])
    p.add_argument("--enable-native-host-c",action="store_true",
                   help="build C host control and use the isolated native-host-v1 run root")
    p.add_argument("--host-cc",help="C compiler executable for the opt-in native host control; default cc")
    p.add_argument("--native-host-preflight-only",action="store_true",
                   help="build and run CPU-only C parity checks; do not load a backend or create receipts")
    a=p.parse_args()
    if a.M<=0 or a.packet<=0 or a.scale<=0 or a.approx_draws<=0 or a.reps<=0 or a.weighted_L<=0 or a.weighted_m<2 or a.weighted_packet<=0 or a.weighted_serial_L<=0 or a.weighted_serial_m<2:p.error("positive sizes required")
    main(a)
