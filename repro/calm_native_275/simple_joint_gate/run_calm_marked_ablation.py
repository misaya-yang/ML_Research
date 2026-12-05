#!/usr/bin/env python3
"""Separate three-arm CALM marked-continuation ablation. No card allocation.

Mock uses only a seeded CPU source and the existing system C compiler.
Native must be explicitly selected with a separately verified stage panel.
From repo root, for CPU wiring:
    python3 -B experiments/a1_fractional/budget_hull/simple_joint_gate/run_calm_marked_ablation.py --mode mock --stage dev --out /tmp/calm-marked-smoke
For native dev use --mode native --panel PANEL.json --expect-panel SHA256.
A later confirmatory holdout additionally needs its precommitted panel SHA
(record it via --planned-holdout-panel-sha in dev), a complete dev manifest
and --expect-dev-manifest. The separate results namespace never reuses
the already frozen six-arm root experiment. No text or token IDs are saved.
Each pending context warms its actual forward-depth shapes in the current
process using one unscored burst per shape; costs are sealed separately.
"""
from argparse import ArgumentParser
from math import isfinite
from pathlib import Path
from random import Random
import json
import os
import shutil
import subprocess
import sys
from uuid import uuid4

HERE = Path(__file__).resolve().parent
BUDGET = HERE.parent
ROOT = HERE.parents[3]
if str(BUDGET) not in sys.path:
    sys.path.insert(0, str(BUDGET))
if __package__:
    from .calm_marked_prefix_native import MICRO, rollout_native
    from .marked_mendo_native import build_marked_mendo
else:
    from calm_marked_prefix_native import MICRO, rollout_native
    from marked_mendo_native import build_marked_mendo
from calm_native_exact_groups import Stop
from native_host_controls.kernel import FastFIFO
from protocol import atomic_bytes, canonical, seed, sha


SCHEMA = "calm-marked-ablation-v1"
ARMS = ("all_depths", "root_only", "vector_mendo_marked_c")
SPECS = {
    "all_depths": {"arm": "simple_prefix", "share_depth_limit": None},
    "root_only": {"arm": "simple_prefix", "share_depth_limit": 1},
    "vector_mendo_marked_c": {"arm": "vector_mendo", "share_depth_limit": None},
}
CUTOFFS = {"complete", "draw_cutoff", "wall_cutoff"}
WARMUP = "calm-marked-service-warmup-v1"
LOCK_FILES = (
    HERE / "run_calm_marked_ablation.py",
    HERE / "calm_marked_prefix_native.py",
    HERE / "marked_mendo_native.py",
    HERE / "marked_mendo_scan.c",
    HERE / "native_simple.py",
    HERE / "projected_patch_lift.py",
    BUDGET / "calm_native_exact_groups.py",
    BUDGET / "native_host_controls/kernel.py",
    BUDGET / "calm_chunk_rollover.py",
    BUDGET / "calm_confirmation.py",
    *(ROOT / "Claude_worksapce/A_STAR_Long/calm_quality" / name
      for name in ("backend.py", "dataset.py", "protocol.py", "samplers.py")),
)


def _hex64(v):
    return isinstance(v, str) and len(v)==64 and all(x in "0123456789abcdef" for x in v)


def _locked(path, data):
    raw = canonical(data)
    if path.exists():
        if path.is_symlink() or path.read_bytes()!=raw:
            raise ValueError(f"frozen {path.name} conflicts; choose a fresh output parent")
    else:
        atomic_bytes(path,raw)
    return sha(raw)


def _load_canonical(path):
    if path.is_symlink():
        raise ValueError(f"refusing symlinked receipt {path.name}")
    raw = path.read_bytes()
    v = json.loads(raw)
    if canonical(v)!=raw:
        raise ValueError(f"noncanonical or corrupt receipt {path.name}")
    return v,sha(raw)


def _panel(path, expected_sha, stage):
    raw = path.read_bytes()
    h = sha(raw)
    if not _hex64(expected_sha) or h!=expected_sha:
        raise ValueError("stage panel SHA-256 does not match the externally pinned bytes")
    x = json.loads(raw)
    if isinstance(x,dict):
        other = "holdout" if stage=="dev" else "dev"
        if other in x or ("stage" in x and x["stage"]!=stage):
            raise ValueError("use a separate JSON file for each actual panel stage")
        x = x.get(stage,x.get("contexts"))
    if not isinstance(x,list) or not x:
        raise ValueError("stage panel must contain a nonempty prompt list")
    seen, contexts = set(), {}
    for item in x:
        if (not isinstance(item,dict) or not isinstance(item.get("id"),str) or not item["id"]
                or not isinstance(item.get("prompt"),str) or not item["prompt"].strip()):
            raise ValueError("each panel item requires a nonempty string id and prompt")
        p = item["prompt"]
        k = sha(canonical((SCHEMA,"context",sha(p.encode("utf-8")))))
        if item["id"] in seen or k in contexts:
            raise ValueError("duplicate context ID or original prompt in stage panel")
        seen.add(item["id"])
        contexts[k] = p
    return h,dict(sorted(contexts.items()))


def _mock_panel():
    prompts = ("mock first multistep context", "mock second multistep context")
    h = sha(canonical((SCHEMA,"mock-only",prompts)))
    return h,dict(sorted((sha(canonical((SCHEMA,"context",sha(p.encode())))),p) for p in prompts))


class MockProvider:
    patch = 4
    MICRO = MICRO
    runtime_id = "CPU-virtual-clock-no-GPU-v1"
    hardware = {"gpu": "MOCK_NO_GPU", "clock": "virtual-batch-v1"}
    marks = ((10,1,4,1),(10,2,4,1),(11,2,3,2),(11,5,3,2),(0,0,0,0))

    def __init__(self):
        self.back = self
        self.now = 0.
        self.r = Random()
        self.state = 0

    def clock(self):
        return self.now

    def reset(self,s):
        self.r.seed(s)

    def sync(self):
        return None

    def ids(self,prompt):
        return (seed(SCHEMA,"mock-prefix",prompt)%1009+20, 23, 0, 0)

    def advance(self,ids):
        if not ids or len(ids)%4:
            raise ValueError("bad mock token boundary")
        self.state = sum(ids)%3
        self.now += .002

    def batch(self,n):
        if n%MICRO:
            raise ValueError("unaligned mock batch")
        self.now += .001*n/MICRO
        weights = ((.35,.20,.10,.12,.23),(.09,.16,.23,.32,.20),(.22,.28,.18,.17,.15))[self.state]
        return self.r.choices(self.marks,weights=weights,k=n)

    def words(self,patches):
        return [{10:"A",11:"B",0:None}[x[0]] for x in patches]


def _gpu_processes():
    try:
        pids = subprocess.check_output(["nvidia-smi","--query-compute-apps=pid",
                                        "--format=csv,noheader,nounits"],text=True,timeout=15)
        return {int(x) for x in pids.split()}
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        raise RuntimeError("cannot verify idle native device with nvidia-smi") from e


def _self_pids():
    pids = {os.getpid()}
    # nvidia-smi may show an outer PID; accept only known IDs of this process
    # after capability probing, never an arbitrary already-running process.
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("NSpid:"):
                pids.update(map(int,line.split()[1:]))
    except (OSError,ValueError):
        pass
    return pids


def _native_modules():
    import torch
    import transformers
    import huggingface_hub.constants
    return torch,transformers,huggingface_hub.constants


def _make_native(directory):
    # Reserve the stricter ordering for this separate runner. Some CUDA
    # capability queries initialize this process's context. Check *before*
    # torch/Transformers/CUDA (any PID means busy), then only other PIDs.
    if _gpu_processes():
        raise RuntimeError("native device already has a compute process before CUDA initialization")
    import backend as calm_backend
    from calm_chunk_rollover import Native
    source = (Path(os.environ.get("A2_CALM_SOURCE_CACHE","/content/a2-pinned-calm"))/
              calm_backend.CODE_REV/"models")
    if any(not (source/name).is_file() or sha((source/name).read_bytes())!=tag
           for name,tag in calm_backend.SOURCES.items()):
        raise RuntimeError("existing pinned CALM vendor source is missing or differs")
    meta = directory/"calm_meta"
    weights_file = meta/"weights-lock.json"
    expected = {"model":"L","weights":{calm_backend.MODEL_NAMES["L"]:calm_backend.REVS["L"],
                                       calm_backend.AE:calm_backend.REVS["AE"]}}
    if weights_file.exists() and calm_backend.load(weights_file)!=expected:
        raise RuntimeError("existing CALM weight identity is not the pinned L/AE revision")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    torch,tf,hub = _native_modules()
    if not hub.HF_HUB_OFFLINE:
        raise RuntimeError("Hugging Face was initialized online; use a fresh offline process")
    if tf.__version__!="4.43.0" or not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("requires existing CUDA/BF16 and Transformers 4.43.0")
    if _gpu_processes()-_self_pids():
        raise RuntimeError("another compute process appeared during native device capability checks")
    calm_backend.MICRO = MICRO  # Real.batch uses this global, not a back.MICRO attribute.
    return Native(calm_backend.Real(meta,"L"))


def _settings(a):
    s = dict(m=a.M,horizon=a.horizon,reps=a.reps,max_raw=a.raw,max_seconds=a.seconds,
             prefetch=a.prefetch,microbatch=MICRO,simple_L=1.,
             simple_packet_cap=a.simple_packet_cap,simple_tickets_per_route=a.simple_tickets_per_route,
             min_share_routes=a.min_share_routes,eos_absorbing=False)
    if (min(s[k] for k in ("m","horizon","reps","max_raw","prefetch","simple_packet_cap",
                          "simple_tickets_per_route","min_share_routes"))<1
            or s["m"]>65536 or s["prefetch"]%MICRO or s["max_raw"]%MICRO
            or not isfinite(s["max_seconds"]) or s["max_seconds"]<=0):
        raise ValueError("invalid positive shape, packet policy, or physical/wall cap")
    return s


def _warm_policy(s):
    return dict(protocol=WARMUP,depths=list(range(s["horizon"])),
                physical_per_depth=min(s["prefetch"],s["max_raw"]),max_seconds=30.,
                scope="each-pending-context-once-per-run-process",
                suffix="repeat-initial-last-patch",scored=False)


def _warm_context(provider, initial, stage, key, process, stage_root, manifest_hash,
                  settings_sha, policy):
    # Repeat a harmless patch of caller-tokenized IDs to get the exact measured
    # sequence LENGTH at each depth. Raw warmup marks never enter a gate, a
    # continuation, a scored RNG, or a receipt. One real decode/projection/sync
    # per normal prefetch shape; unplanned short final bursts can still differ.
    ident = sha(canonical((WARMUP,stage,key,process)))
    back,clock = provider.back,provider.clock
    started = clock()
    steps = []
    status,failure_type = "failed",None
    state = tuple(initial)
    inert = state[-4:]
    n = policy["physical_per_depth"]

    def tick():
        # A nonpreemptible kernel may overrun; still keep its paid warm row
        # ledger and fail the launch rather than score a partly cold context.
        if clock()-started > policy["max_seconds"]:
            raise RuntimeError("unscored CALM context warmup exceeded its setup limit")

    try:
        for depth in policy["depths"]:
            step = dict(depth=depth,prefix_tokens=len(state),requested=0,confirmed=0,
                        valid=None,elapsed_s=0.)
            steps.append(step)
            t0 = clock()
            try:
                tick()
                provider.reset(seed(WARMUP,"non-scored-source",stage,key,depth))
                tick()
                provider.advance(state)
                tick()
                step["requested"] = n
                raw = back.batch(n)
                if len(raw)!=n:
                    raise RuntimeError("wrong physical size in CALM warmup batch")
                step["confirmed"] = n
                if any(len(p)!=4 for p in raw):
                    raise RuntimeError("non-four-token CALM patch in warmup")
                tick()
                labels = back.words(raw)
                if len(labels)!=n:
                    raise RuntimeError("short projection in CALM warmup")
                step["valid"] = sum(x is not None for x in labels)
                back.sync()
                tick()
                del raw,labels
            finally:
                step["elapsed_s"] = clock()-t0
            state += inert
        status = "complete"
    except BaseException as e:
        failure_type = type(e).__name__
        raise
    finally:
        record = dict(protocol=WARMUP,stage=stage,context_key=key,warmup_id=ident,
                      manifest_sha256=manifest_hash,settings_sha256=settings_sha,
                      status=status,physical_requested=sum(x["requested"] for x in steps),
                      physical_confirmed=sum(x["confirmed"] for x in steps),
                      elapsed_s=clock()-started,steps=steps)
        if failure_type is not None:
            record["failure_type"] = failure_type
        _no_hidden_content(record)
        source_hash = _locked(stage_root/"warmups"/f"{ident}.json",record)
    return ident,source_hash


def _warm_receipts(folder,manifest,manifest_hash):
    """Bind every attempted warmup (even a paid failed setup) to this stage."""
    policy = manifest["warmup_policy"]
    settings_sha = manifest["settings_sha256"]
    directory = folder/"warmups"
    if directory.is_symlink():
        raise ValueError("refusing a symlinked warmup directory")
    n = policy["physical_per_depth"]
    found = {}
    for path in sorted(directory.glob("*.json")):
        warm,h = _load_canonical(path)
        ident = path.stem
        status = warm.get("status")
        if (not _hex64(ident) or warm.get("warmup_id")!=ident or warm.get("protocol")!=WARMUP or
                warm.get("stage")!=manifest["stage"] or warm.get("manifest_sha256")!=manifest_hash or
                warm.get("settings_sha256")!=settings_sha or warm.get("context_key") not in manifest["context_keys"] or
                status not in ("complete","failed") or ("failure_type" in warm)!=(status=="failed")):
            raise ValueError("invalid or foreign non-scored warmup receipt")
        steps = warm.get("steps")
        if (not isinstance(steps,list) or len(steps)>len(policy["depths"]) or
                [x.get("depth") for x in steps]!=policy["depths"][:len(steps)] or
                (status=="complete" and len(steps)!=len(policy["depths"]))):
            raise ValueError("non-scored warmup depth sequence differs from frozen policy")
        for x in steps:
            if (x["requested"] not in (0,n) or x["confirmed"] not in (0,x["requested"]) or
                    (x["valid"] is not None and not 0<=x["valid"]<=x["confirmed"]) or
                    not isfinite(x["elapsed_s"]) or x["elapsed_s"]<0 or
                    (status=="complete" and (x["confirmed"]!=n or x["valid"] is None))):
                raise ValueError("invalid per-depth non-scored physical ledger")
        if (warm["physical_requested"]!=sum(x["requested"] for x in steps) or
                warm["physical_confirmed"]!=sum(x["confirmed"] for x in steps) or
                not isfinite(warm["elapsed_s"]) or warm["elapsed_s"]<0):
            raise ValueError("invalid total non-scored physical ledger")
        _no_hidden_content(warm)
        found[ident] = (warm,h)
    return found


def _warm_link(cell,warmups):
    ident = cell.get("warmup_id")
    if not _hex64(ident) or ident not in warmups:
        raise ValueError("paired trial has no sealed context warmup")
    warm,tag = warmups[ident]
    if (warm["status"]!="complete" or warm["context_key"]!=cell["context_key"] or
            cell.get("warmup_sha256")!=tag):
        raise ValueError("paired trial context warmup is not complete or does not match")


def _warm_summary(warmups):
    shakes = [dict(warmup_id=i,sha256=warmups[i][1]) for i in sorted(warmups)]
    values = [warmups[x["warmup_id"]][0] for x in shakes]
    totals = dict(contexts_attempted=len(values),contexts_completed=sum(x["status"]=="complete" for x in values),
                  physical_requested=sum(x["physical_requested"] for x in values),
                  physical_confirmed=sum(x["physical_confirmed"] for x in values),
                  elapsed_s=sum(x["elapsed_s"] for x in values))
    return shakes,totals


def trial_id(stage,key,rep):
    return sha(canonical((SCHEMA,"trial",stage,key,rep)))


def trial_order(stage,key,rep):
    order = list(ARMS)
    Random(seed(SCHEMA,"arm-order",stage,key,rep)).shuffle(order)
    return order


def _no_hidden_content(v):
    private = {"prompt","tokens","token_ids","patches","outputs","text","candidate","payload","state","prefix"}
    if isinstance(v,dict):
        if private.intersection(v):
            raise ValueError("raw text, token ids, or private payload encountered in public receipt")
        for x in v.values():
            _no_hidden_content(x)
    elif isinstance(v,(tuple,list)):
        for x in v:
            _no_hidden_content(x)


def _check_cell(cell, stage, spec, settings, settings_sha):
    if not isinstance(cell,dict):
        raise ValueError("invalid paired cell")
    for k,v in dict(spec,schema=SCHEMA,settings_sha256=settings_sha).items():
        if cell.get(k)!=v:
            raise ValueError(f"paired cell does not match frozen field {k}")
    order = trial_order(stage,spec["context_key"],spec["rep"])
    rows = cell.get("rows")
    if (cell.get("order")!=order or not isinstance(rows,list) or
            not all(isinstance(r,dict) for r in rows) or
            [r.get("comparison_arm") for r in rows]!=order):
        raise ValueError("incomplete or reordered paired cell")
    by_arm = {}
    for name,row in zip(order,rows):
        by_arm[name] = row
        if (row.get("arm")!=SPECS[name]["arm"] or "share_depth_limit" not in row or
                row.get("share_depth_limit")!=SPECS[name]["share_depth_limit"]):
            raise ValueError("wrong declared ablation arm")
        for k in ("horizon","max_raw","max_seconds","prefetch","microbatch","simple_L",
                  "simple_packet_cap","simple_tickets_per_route","min_share_routes","eos_absorbing"):
            if row.get(k)!=settings[k]:
                raise ValueError(f"paired arm protocol mismatch: {k}")
        elapsed = row.get("elapsed_s")
        if (row.get("routes")!=settings["m"] or row.get("termination") not in CUTOFFS or
                type(row.get("complete")) is not bool or
                row["complete"]!=(row["termination"]=="complete") or
                not isinstance(elapsed,(int,float)) or not isfinite(elapsed) or elapsed<0 or
                (row["complete"] and elapsed>settings["max_seconds"])):
            raise ValueError("invalid delivery state or charged walls")
        if not (0<=row["valid"]<=row["logical"]<=row["physical"]<=settings["max_raw"] and
                row["physical"]%MICRO==0 and 0<=row["valid_physical"]<=row["physical"] and
                row["valid"]<=row["valid_physical"]):
            raise ValueError("invalid paired physical ledger")
        if (not isinstance(row.get("buckets"),list) or
                row["physical"]!=sum(b["physical"] for b in row["buckets"])):
            raise ValueError("partial or inconsistent bucket ledger")
        root_done = row.get("root_completed")
        root_sha = row.get("root_payload_sha")
        if (type(root_done) is not bool or
                root_done != bool(row["buckets"] and row["buckets"][0]["depth"]==0 and row["buckets"][0]["complete"]) or
                (not _hex64(root_sha) if root_done else root_sha is not None) or
                (row["complete"] and not root_done)):
            raise ValueError("missing or inconsistent redacted root evidence")
    a,b = by_arm["all_depths"],by_arm["root_only"]
    if a["root_completed"] and b["root_completed"]:
        keys = ("physical","logical","valid","valid_physical","bursts","routes","sampler")
        if (a["root_payload_sha"]!=b["root_payload_sha"] or
                any(a["buckets"][0].get(k)!=b["buckets"][0].get(k) for k in keys)):
            raise ValueError("root_only/all_depths do not share the same original completed root")
    _no_hidden_content(cell)


def _read_certified(folder, manifest, manifest_hash, *, qualify=False):
    stage = manifest["stage"]
    cert,_ = _load_canonical(folder/"complete.json")
    if cert.get("schema")!=SCHEMA or cert.get("stage")!=stage or cert.get("manifest_sha256")!=manifest_hash:
        raise ValueError("completion marker does not bind its stage manifest")
    expected = {r["trial_id"]:r for r in manifest["cells"]}
    hs = cert.get("trials")
    if (not isinstance(hs,list) or cert.get("n_trials")!=len(expected) or not all(isinstance(r,dict) for r in hs)
            or [r.get("trial_id") for r in hs]!=sorted(expected)):
        raise ValueError("completion marker does not contain every frozen paired cell")
    if {p.stem for p in (folder/"trials").glob("*.json")}!=set(expected):
        raise ValueError("certified stage lacks exact planned trial files")
    warmups = _warm_receipts(folder,manifest,manifest_hash)
    seals,totals = _warm_summary(warmups)
    if cert.get("warmups")!=seals or cert.get("warmup_totals")!=totals:
        raise ValueError("completion marker does not bind non-scored warmup receipts")
    any_delivery, child_exposure = False,False
    for r in hs:
        i = r["trial_id"]
        cell,h = _load_canonical(folder/"trials"/f"{i}.json")
        if h!=r.get("sha256"):
            raise ValueError("certified paired trial content changed")
        _check_cell(cell,stage,expected[i],manifest["settings"],manifest["settings_sha256"])
        _warm_link(cell,warmups)
        if qualify:
            rows = {r["comparison_arm"]:r for r in cell["rows"]}
            any_delivery |= any(r["complete"] for r in rows.values())
            a,b = rows["all_depths"],rows["root_only"]
            threshold = manifest["settings"]["min_share_routes"]
            child_exposure |= bool(a["root_completed"] and b["root_completed"] and
                               any(n>=threshold for x in a["planned_bucket_sizes"][1:] for n in x))
    if qualify and not any_delivery:
        raise ValueError("dev has no full delivery in any arm; run a separate fresh longer-cap dev before freezing holdout")
    if qualify and not child_exposure:
        raise ValueError("dev matched roots leave zero eligible child groups; use a separate informative dev before freezing holdout")
    return cert


def _read_qualified_dev(folder, expect, static):
    if not _hex64(expect):
        raise ValueError("holdout requires the exact externally pinned --expect-dev-manifest SHA-256")
    d,dh = _load_canonical(folder/"manifest.json")
    if dh!=expect or d.get("stage")!="dev" or d.get("schema")!=SCHEMA:
        raise ValueError("development manifest hash/stage mismatch")
    for k in ("mode","source_shas","settings","settings_sha256","arms","arm_specs","compiler","warmup_policy"):
        if d.get(k)!=static.get(k):
            raise ValueError(f"holdout differs from qualified dev {k}")
    if d.get("planned_holdout_panel_sha256")!=static["panel_sha256"]:
        raise ValueError("holdout panel was not pinned independently before the dev run")
    if set(d["context_keys"])&set(static["context_keys"]):
        raise ValueError("holdout uses overlapping original dev prompts")
    _read_certified(folder,d,dh,qualify=True)
    return d,dh


def _compiler(cc):
    executable = shutil.which(cc)
    if not executable:
        raise ValueError("existing C compiler required for all three arms")
    s = subprocess.run([executable,"--version"],capture_output=True,text=True,check=True,timeout=15)
    line = s.stdout.splitlines()
    return {"executable": Path(executable).name,"version": line[0] if line else ""}


def run(a):
    settings = _settings(a)
    settings_sha = sha(canonical(settings))
    if a.mode=="native" and a.panel is None:
        raise ValueError("native mode requires a pinned JSON prompt panel and expected SHA-256")
    if a.panel is None:
        if a.expect_panel is not None or a.stage=="holdout":
            raise ValueError("holdout requires its own separately pinned panel")
        panel_sha,contexts = _mock_panel()
    else:
        panel_sha,contexts = _panel(a.panel,a.expect_panel,a.stage)
    if a.planned_holdout_panel_sha is not None and (a.stage!="dev" or
            not _hex64(a.planned_holdout_panel_sha) or a.planned_holdout_panel_sha==panel_sha):
        raise ValueError("planned holdout must be a different pinned SHA-256 set in dev")
    if a.stage=="dev" and a.expect_dev_manifest is not None:
        raise ValueError("dev must not consume an earlier dev stage manifest")
    if a.out.is_symlink() or (a.out.exists() and (not a.out.is_dir() or any(p.name!=SCHEMA for p in a.out.iterdir()))):
        raise ValueError("choose an empty output parent or a previously locked ablation-only root")
    parent = a.out/SCHEMA
    stage_root = parent/a.stage
    if parent.is_symlink() or stage_root.is_symlink():
        raise ValueError("refusing a symlinked stage directory")
    context_keys = list(contexts)
    cells = [dict(context_key=k,rep=r,trial_id=trial_id(a.stage,k,r))
             for k in context_keys for r in range(settings["reps"])]
    static = dict(schema=SCHEMA,mode=a.mode,stage=a.stage,arms=list(ARMS),arm_specs=SPECS,
                  settings=settings,settings_sha256=settings_sha,panel_sha256=panel_sha,
                  warmup_policy=_warm_policy(settings),
                  planned_holdout_panel_sha256=a.planned_holdout_panel_sha,
                  context_keys=context_keys,cells=cells,
                  source_shas={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in LOCK_FILES},
                  compiler=_compiler(a.host_cc))
    dev = None
    if a.stage=="holdout":
        dev,dh = _read_qualified_dev(parent/"dev",a.expect_dev_manifest,static)
        static["dev_manifest_sha256"] = dh
    mf = stage_root/"manifest.json"
    if mf.exists():
        old,old_sha = _load_canonical(mf)
        if any(old.get(k)!=v for k,v in static.items()):
            raise ValueError("frozen manifest settings/source/panel differ; use a new ablation parent")
        if (stage_root/"complete.json").exists():
            # An intact finished stage never recompiles or touches the device.
            return _read_certified(stage_root,old,old_sha)

    # Reject invalid stage or file hashes before any native backend construction.
    with build_marked_mendo(a.host_cc) as kernel:
        provider = _make_native(parent/"metadata") if a.mode=="native" else MockProvider()
        back = provider.back
        padded = {k:tuple(provider.ids(prompt)) for k,prompt in contexts.items()}
        token_shas = {k:sha(canonical(p)) for k,p in padded.items()}
        if len(set(token_shas.values()))!=len(token_shas):
            raise ValueError("repeated exact padded token context in stage")
        if dev and set(token_shas.values())&set(dev["context_token_hashes"].values()):
            raise ValueError("holdout padded token overlaps a dev state")
        if dev and dev.get("hardware")!=back.hardware:
            raise ValueError("holdout requires the same native device/model/software configuration")
        manifest = dict(static,context_token_hashes=token_shas,
                        hardware=back.hardware,runtime_id=back.runtime_id)
        mh = _locked(mf,manifest)
        trial_folder = stage_root/"trials"
        if trial_folder.is_symlink():
            raise ValueError("refusing a symlinked trial directory")
        expected = {c["trial_id"] for c in cells}
        if trial_folder.exists() and any(p.stem not in expected for p in trial_folder.glob("*.json")):
            raise ValueError("unregistered paired trial file")
        hashes = {}
        previous_warmups = _warm_receipts(stage_root,manifest,mh)
        current_warmups = {}
        process = uuid4().hex
        def independent(o,r,n):
            return kernel.run(FastFIFO(o,Stop),n,r.getrandbits(64))
        for spec in cells:
            key, rep, i = spec["context_key"],spec["rep"],spec["trial_id"]
            cell_path = trial_folder/f"{i}.json"
            if cell_path.exists():
                cell,h = _load_canonical(cell_path)
                _check_cell(cell,a.stage,spec,settings,settings_sha)
                _warm_link(cell,previous_warmups)
                hashes[i] = h
                continue
            if key not in current_warmups:
                current_warmups[key] = _warm_context(provider,padded[key],a.stage,key,process,
                                                      stage_root,mh,settings_sha,manifest["warmup_policy"])
            warm_id,warm_sha = current_warmups[key]
            order = trial_order(a.stage,key,rep)
            pair = seed(SCHEMA,"paired-source",a.stage,key,rep)
            rows = []
            for name in order:
                result = rollout_native(provider,padded[key],settings["m"],settings["horizon"],
                       pair_seed=pair,independent_sampler=independent,**SPECS[name],
                       **{k:settings[k] for k in ("max_raw","max_seconds","prefetch","microbatch","simple_L",
                                                "simple_packet_cap","simple_tickets_per_route","min_share_routes")})
                rows.append(dict(result.public(),comparison_arm=name))
            cell = dict(spec,schema=SCHEMA,settings_sha256=settings_sha,order=order,rows=rows,
                        warmup_id=warm_id,warmup_sha256=warm_sha)
            _check_cell(cell,a.stage,spec,settings,settings_sha)
            hashes[i] = _locked(cell_path,cell)
            print("PAIR_READY",i,flush=True)
    seals,overhead = _warm_summary(_warm_receipts(stage_root,manifest,mh))
    cert = dict(schema=SCHEMA,stage=a.stage,manifest_sha256=mh,n_trials=len(hashes),
                trials=[dict(trial_id=i,sha256=hashes[i]) for i in sorted(hashes)],
                warmups=seals,warmup_totals=overhead)
    _locked(stage_root/"complete.json",cert)
    return cert


def parser():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("mock","native"),required=True)
    p.add_argument("--stage",choices=("dev","holdout"),required=True)
    p.add_argument("--out",type=Path,required=True,help="isolated output parent, not the primary run")
    p.add_argument("--panel",type=Path)
    p.add_argument("--expect-panel")
    p.add_argument("--planned-holdout-panel-sha")
    p.add_argument("--expect-dev-manifest")
    p.add_argument("--M",type=int,default=32)
    p.add_argument("--horizon",type=int,default=2)
    p.add_argument("--reps",type=int,default=4)
    p.add_argument("--raw",type=int,default=262144)
    p.add_argument("--seconds",type=float,default=8.)
    p.add_argument("--prefetch",type=int,default=1024)
    p.add_argument("--simple-packet-cap",type=int,default=1024)
    p.add_argument("--simple-tickets-per-route",type=int,default=32)
    p.add_argument("--min-share-routes",type=int,default=4)
    p.add_argument("--host-cc",default="cc")
    return p


def main():
    p = parser()
    try:
        cert = run(p.parse_args())
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        p.exit(2,f"ablation refused: {e}\n")
    print("COMPLETE",json.dumps(cert,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
