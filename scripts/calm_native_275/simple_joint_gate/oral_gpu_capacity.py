#!/usr/bin/env python3
"""Unscored capacity study for CALM-L first-patch reference histograms. No allocation."""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
from random import Random
import re
from statistics import median
import subprocess
import time

HERE = Path(__file__).resolve().parent
MICRO = 64
NAMES = ("serial64", "wide_same", "wide_mixed")
SCHEMA = "calm-oracle-capacity-dev-v1"


def sha(b):
    return sha256(b).hexdigest()


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def save(path, x):
    # Unique, non-resumable capacity trial. Never replace a previous result.
    with path.open("x", encoding="utf8") as f:
        f.write(canon(x).decode() + "\n")


def ctx_seed(key, rep):
    return int(sha(canon((SCHEMA, "new-engineering-samples-not-historical", key, rep)))[:15], 16)


def load_panel(path, expected, lanes):
    raw = path.read_bytes()
    if sha(raw) != expected:
        raise ValueError("development panel SHA differs")
    data = json.loads(raw)
    # Deliberately reject holdout panels and unlabeled lists.
    if not isinstance(data, dict) or "dev" not in data or "holdout" in data:
        raise ValueError("provide a development-only {'dev': [...]} panel")
    rows = data["dev"]
    if (not isinstance(rows, list) or len(rows) < lanes
            or any(not isinstance(r, dict) or not isinstance(r.get("id"), str)
                   or not r["id"] or not isinstance(r.get("prompt"), str)
                   or not r["prompt"].strip() for r in rows)):
        raise ValueError("insufficient/invalid development contexts")
    ids = [r["id"] for r in rows]
    hashes = [sha(r["prompt"].encode()) for r in rows]
    if len(set(ids)) != len(ids) or len(set(hashes)) != len(hashes):
        raise ValueError("repeated context identity")
    return sorted(zip(hashes, (r["prompt"] for r in rows)))[:lanes]


@contextmanager
def lease(root):
    # Same UUID convention AND worker.lock as the Air G4 dispatcher. No new lock
    # directory; system lock shared even if an external experiment ignored it.
    boot = Path("/proc/sys/kernel/random/boot_id")
    if not boot.is_file():
        raise RuntimeError("native mode requires an assigned Linux GPU host")
    line = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
                                   text=True, timeout=10).strip()
    if not re.fullmatch(r"GPU-[0-9a-fA-F-]{36}", line):
        raise RuntimeError("native device must be a single known GPU")
    root = root.resolve(strict=True)
    owner = root / "worker.lock"
    if not owner.is_file() or owner.is_symlink() or not re.fullmatch(r"a1-calm-auto-[a-f0-9]{16}", root.name):
        raise ValueError("pass the existing CALM dispatcher assignment directory; owner lock absent/invalid")
    gp = Path(f"/tmp/a1-table3-{line}.lock")
    if not gp.is_file() or gp.is_symlink():
        raise RuntimeError("pre-existing shared UUID lock missing")
    with ExitStack() as stack:
        for path in (owner, gp):
            f = stack.enter_context(path.open("r+b"))
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError("another job owns the accelerator; no work started") from None
        def check_busy():
            remaining = subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid",
                                                    "--format=csv,noheader,nounits"], text=True, timeout=10)
            ours = {os.getpid()}
            for s in Path("/proc/self/status").read_text().splitlines():
                if s.startswith("NSpid:"):
                    ours.update(int(x) for x in s.split()[1:])
            if {int(x) for x in remaining.split()} - ours:
                raise RuntimeError("foreign GPU compute process; do not benchmark over it")
        check_busy()
        yield check_busy


def waves(layout, keys, blocks):
    """Same exact (context, block_index) multiset in every layout; local order fixed."""
    k = len(keys)
    if blocks < k or blocks % k:
        raise ValueError("blocks per context must be a positive multiple of lanes")
    if layout == "wide_mixed":
        return [[(key, b) for key in keys] for b in range(blocks)]
    if layout not in ("serial64", "wide_same"):
        raise ValueError("unknown layout")
    flat = [(key, b) for key in keys for b in range(blocks)]
    group = 1 if layout == "serial64" else k
    return [flat[i:i+group] for i in range(0, len(flat), group)]


def rendering(model, pairs, gen):
    """Use immutable one-prefix h[1,1,D]. One independent uniform RNG per prefix.
    The pinned vendor head takes only global torch.rand, so expose its one noise
    input and keep the original trained modules. Check equivalence to vendor below.
    """
    t, m, hs = model
    g = m.generative_head
    hidden = t.cat([hs[k].expand(1, MICRO, -1) for k, _ in pairs], dim=0)
    noise = t.cat([t.rand((1, MICRO, g.noise_size), device=hidden.device,
                          dtype=hidden.dtype, generator=gen[k]) for k, _ in pairs], dim=0) - 0.5
    z, cond = g.norm_noise(g.noise_embd(noise)), g.norm_hidden(g.hidden_embd(hidden))
    for block in g.mlp_blocks:
        z = block(z, cond)
    logits = m.ae_model.decoder(g.final_layer(z))
    return logits.argmax(dim=-1).reshape(len(pairs), MICRO, m.patch_size).cpu().tolist()


def generators(torch, keys, rep):
    return {k: torch.Generator(device="cuda").manual_seed(ctx_seed(k, rep)) for k in keys}


def validate_vendor(model, keys):
    """At the exact vendor shape, explicit noise must reproduce every token in two seeds."""
    t, m, hs = model
    for s in (-42, -43):
        gg = generators(t, keys, s)
        for k in keys:
            t.cuda.manual_seed(ctx_seed(k, s))
            h = hs[k].expand(1, MICRO, -1)
            native = m.ae_model.decoder(m.generative_head.sample(h)).argmax(-1)
            expect = native.reshape(MICRO, m.patch_size).cpu().tolist()
            observed = rendering(model, [(k, 0)], gg)[0]
            if observed != expect:
                raise ValueError("sample/decoder differs from the pinned vendor at micro=64")


def timed(layout, keys, blocks, render, words, sync):
    # Includes RNG, CUDA, device/host transfer, original word renderer, counts and
    # per-block audit hashes in every arm. No generated patch/text is saved.
    sync()
    start = time.perf_counter()
    dig = {k: sha256() for k in keys}
    counts = {k: Counter() for k in keys}
    physical = dict.fromkeys(keys, 0)
    for group in waves(layout, keys, blocks):
        patches = render(group)
        if len(patches) != len(group) or not all(len(p) == MICRO for p in patches):
            raise RuntimeError("render changed lane/payload shape")
        w = words([p for ps in patches for p in ps])
        if len(w) != MICRO*len(group):
            raise RuntimeError("word projection dropped physical rows")
        for i, ((k, b), ps) in enumerate(zip(group, patches)):
            if b*MICRO != physical[k]:
                raise RuntimeError("context stream repeated or reordered")
            physical[k] += MICRO
            chunk = w[i*MICRO:(i+1)*MICRO]
            counts[k].update(chunk)
            # Stable: group/scheduling order need not agree across contexts.
            # Binds *every* timed proposal (including refusals), not a TV estimate.
            dig[k].update(canon((b, ps, chunk)))
    sync()
    dt = time.perf_counter() - start
    per = {k: dict(raw=physical[k], valid=physical[k]-counts[k][None],
                   distinct_valid=len(counts[k])-int(None in counts[k]), digest=dig[k].hexdigest()) for k in keys}
    raw = sum(physical.values())
    valid = sum(r["valid"] for r in per.values())
    return dict(layout=layout, elapsed_s=dt, raw=raw, valid=valid,
                raw_per_s=raw/dt, valid_per_s=valid/dt, context_receipts=per)


def interval(values):
    b = Random(516422171)
    draws = sorted(median(b.choices(values, k=len(values))) for _ in range(2000))
    return [draws[49], draws[1949]]


def classify(rows, reps):
    by = {(r["rep"], r["layout"]): r for r in rows}
    if len(rows) != reps*len(NAMES) or len(by) != len(rows):
        raise ValueError("incomplete or repeated result panel")
    result = {}
    for name in NAMES:
        rates, ratios = [], []
        equal = True
        for r in range(reps):
            a, ref = by[r,name], by[r,"serial64"]
            equal &= a["context_receipts"] == ref["context_receipts"]
            if not a["valid"] or not ref["valid"]:
                raise ValueError("zero valid development patches")
            rates.append(a["valid_per_s"])
            ratios.append(a["valid_per_s"]/ref["valid_per_s"])
        ci = interval(ratios)
        result[name] = dict(median_valid_per_s=median(rates), per_rep_speedup=ratios,
                            median_speedup=median(ratios), paired_session_bootstrap95=ci,
                            all_scored_rows_identical_to_serial=bool(equal),
                            admit_to_new_histogram_pilot=(name!="serial64" and equal and reps>=6 and ci[0]>=1.10))
    return result


def ledger(dirs, raw):
    """Only count completed unique N2 shards; never compare per-worker elapsed sums."""
    out = {}
    duplicates = 0
    n = lambda x: type(x) is int
    for directory in dirs:
        for f in sorted(directory.glob("lambada-*.json")):
            d = json.loads(f.read_bytes())
            h, th = d.get("prompt_sha", ""), d.get("prompt_token_sha", "")
            counts = d.get("counts")
            if (d.get("split") != "n2" or not re.fullmatch(r"lambada-\d{5}", f.stem)
                    or f.stem != d.get("id") or d.get("stop") != "draw_cutoff"
                    or d.get("raw_physical") != raw or d.get("raw_consumed") != raw
                    or not isinstance(counts, dict) or not n(d.get("valid"))
                    or not 0 <= d["valid"] <= raw or d.get("n_labels") != len(counts)
                    or not re.fullmatch(r"[a-f0-9]{64}", h) or not re.fullmatch(r"[a-f0-9]{64}", th)
                    or not all(isinstance(k,str) and re.fullmatch(r"[a-f0-9]{16}", k)
                               and n(v) and v > 0 for k,v in counts.items())
                    or sum(counts.values()) != d["valid"]):
                raise ValueError(f"invalid finalized N2 record: {f.name}")
            row = dict(prompt=h, token_sha=th, valid=d["valid"], counts_sha=sha(canon(counts)))
            if f.stem in out:
                if out[f.stem] != row:
                    raise ValueError(f"conflicting N2 copies: {f.name}")
                duplicates += 1
            out[f.stem] = row
    if len({r["prompt"] for r in out.values()}) != len(out):
        raise ValueError("multiple IDs map to the same prefix")
    return out, duplicates


def snapshot(args):
    boot_file = Path("/proc/sys/kernel/random/boot_id")
    if not boot_file.is_file():
        raise RuntimeError("take live snapshots on the same Linux runtime, not copied Air file mtimes")
    roots = sorted(set(str(d.resolve(strict=True)) for d in args.receipt_dir))
    before = time.monotonic()
    entries, duplicates = ledger([Path(d) for d in roots], args.shard_raw)
    after = time.monotonic()
    doc = dict(schema=SCHEMA+"-N2-snapshot", roots=roots, host_boot_sha=sha(boot_file.read_bytes()),
               expected_raw=args.shard_raw, dir_scan_monotonic_s=[before,after], unix_s=time.time(),
               unique_contexts=len(entries), duplicate_identical_files=duplicates,
               total_valid=sum(r["valid"] for r in entries.values()), entries=entries)
    if args.previous:
        old=json.loads(args.previous.read_bytes())
        for k in ("schema","roots","host_boot_sha","expected_raw"):
            if old[k]!=doc[k]:
                raise ValueError(f"cannot compare ledgers with different {k}")
        if any(entries.get(k)!=val for k,val in old["entries"].items()):
            raise ValueError("old results moved, changed or disappeared")
        lo=before-old["dir_scan_monotonic_s"][1]; hi=after-old["dir_scan_monotonic_s"][0]
        if not 0<lo<=hi:
            raise ValueError("snapshot windows overlap or reversed")
        fresh=[r for k,r in entries.items() if k not in old["entries"]]
        valid=sum(r["valid"] for r in fresh)
        doc["delta"]=dict(new_unique=len(fresh),new_valid=valid,completion_window_seconds=[lo,hi],
                          valid_per_s_envelope=[valid/hi,valid/lo],
                          unique_contexts_per_minute_envelope=[len(fresh)*60/hi,len(fresh)*60/lo],
                          short_window=(lo<300), scope="completed shards only; inflight work is uncounted")
    save(args.out,doc)
    print(json.dumps({k:v for k,v in doc.items() if k not in ("entries","roots","host_boot_sha")},sort_keys=True))


def self_test():
    # Real CPU check of ownership/routing: seed/stream discipline, negative
    # cross-context swap and missing-row fixtures. Virtual labels, not GPU rates.
    keys = ["aa", "bb", "cc", "dd"]
    blocks = 8
    outputs = []
    for name in NAMES:
        rng = {k: Random(ctx_seed(k, 0)) for k in keys}
        def render(pairs):
            return [[(k, rng[k].randint(0, 99)) for _ in range(MICRO)] for k, _ in pairs]
        proj = lambda ps: [None if x%6 == 0 else f"{k}:{x%13}" for k,x in ps]
        outputs.append(dict(rep=0, **timed(name,keys,blocks,render,proj,lambda: None)))
    res = classify(outputs,1)
    assert all(v["all_scored_rows_identical_to_serial"] for v in res.values())
    c = outputs[-1]["context_receipts"]
    c[keys[0]],c[keys[1]] = c[keys[1]],c[keys[0]]
    assert not classify(outputs,1)["wide_mixed"]["all_scored_rows_identical_to_serial"]
    try:
        timed("serial64",keys,blocks,lambda g: [[] for _ in g],lambda ps: [],lambda: None)
    except RuntimeError:
        pass
    else:
        raise AssertionError("accepted missing GPU rows")
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        base=Path(tmp); r1=base/"r1"; r1.mkdir(); r2=base/"r2"; r2.mkdir()
        d=dict(id="lambada-00001",split="n2",raw_physical=64,raw_consumed=64,valid=43,
               n_labels=1,stop="draw_cutoff",prompt_sha="1"*64,prompt_token_sha="2"*64,
               counts={"a"*16:43})
        for path in (r1,r2):
            save(path/"lambada-00001.json",d)
        entries,dups=ledger([r1,r2],64)
        assert len(entries)==1 and dups==1
        d["counts"]={"b"*16:43}
        (r2/"lambada-00001.json").write_bytes(canon(d))
        try:
            ledger([r1,r2],64)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted conflicting duplicates")
    print(json.dumps(dict(mode="CPU_SELF_TEST", layouts=3, raw_each=blocks*MICRO*len(keys),
                          swap_detected=True, lost_rows_detected=True, ledger_dedup=True, ledger_conflict_detected=True, gpu_tested=False)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--receipt-dir", type=Path, action="append", help="read-only N2 live completion snapshot; repeat for shard directories")
    p.add_argument("--previous", type=Path)
    p.add_argument("--shard-raw", type=int, default=1<<20)
    p.add_argument("--owner-root", type=Path)
    p.add_argument("--panel", type=Path)
    p.add_argument("--panel-sha256")
    p.add_argument("--out", type=Path)
    p.add_argument("--lanes", type=int, default=4, choices=[2,4,8])
    p.add_argument("--blocks", type=int, default=64)
    p.add_argument("--reps", type=int, default=6)
    a = p.parse_args()
    if a.self_test:
        self_test(); return
    if a.receipt_dir:
        if not a.out or a.shard_raw<=0 or any(not d.is_dir() for d in a.receipt_dir):
            p.error("snapshot mode needs existing --receipt-dir and a new --out FILE")
        snapshot(a); return
    if not a.owner_root or not a.panel or not a.panel_sha256 or not a.out:
        p.error("native requires --owner-root --panel --panel-sha256 --out")
    if not (1<=a.reps<=12 and a.lanes<=a.blocks<=512 and a.blocks%a.lanes==0):
        p.error("reps in [1,12], blocks in [lanes,512] and divisible by lanes")
    panel = load_panel(a.panel, a.panel_sha256, a.lanes)
    keys = [k for k,_ in panel]
    with lease(a.owner_root) as check_busy:
        import run_calm_marked_ablation as service
        a.out.mkdir(parents=True,exist_ok=False)
        provider = service._make_native(a.out)
        back = provider.back; t = back.t
        source = Path(__file__).read_bytes()
        manifest = dict(schema=SCHEMA, study="independent immutable CALM-L prefix histograms",
                        mode="native_throughput_not_request_latency", source_sha256=sha(source),
                        frozen_source_identity=back.hardware, runtime_id=back.runtime_id, patch_micro=MICRO,
                        dev_panel_sha256=a.panel_sha256, context_sha256=keys, lanes=a.lanes,
                        blocks_per_context=a.blocks, reps=a.reps, scheduling_seed=5891,
                        measuring="all raw rows including invalid visible words, synchronized wall time",
                        output_policy="never mix these streams into old historical histogram shards",
                        warmup_raw=MICRO*a.lanes*a.lanes*len(NAMES),
                        vendor_preflight_raw=4*MICRO*len(keys), service_source_shas={
                        str(q.relative_to(service.ROOT)):sha(q.read_bytes()) for q in service.LOCK_FILES})
        save(a.out/"manifest.json",manifest)
        rows=[]
        hs={}
        with t.inference_mode():
            for k, prompt in panel:
                # Use exact same fixed-prefix oracle that supplied reference histograms.
                back.context(prompt)
                hs[k]=back.h.clone()
            model=(t, back.m, hs)
            validate_vendor(model,keys)
            for name in NAMES:
                gen=generators(t,keys,-1)
                timed(name,keys,a.lanes,lambda g:rendering(model,g,gen),back.words,back.sync)
            order_rng=Random(5891)
            # Every layout occupies each chronological position once per 3
            # repetitions; the second Latin block reverses orientation.
            base=list(NAMES);order_rng.shuffle(base)
            for i in range(a.reps):
                permutation = list(reversed(base)) if (i//3)%2 else base
                shift=i%3; order=permutation[shift:]+permutation[:shift]
                for name in order:
                    check_busy()
                    gen=generators(t,keys,i)
                    t.cuda.reset_peak_memory_stats()
                    row=dict(rep=i, **timed(name,keys,a.blocks,lambda g:rendering(model,g,gen),
                                            back.words,back.sync))
                    row["peak_allocated_mib"]=t.cuda.max_memory_allocated()/1048576
                    save(a.out/f"rep-{i:02d}-{name}.json",row)
                    rows.append(row)
        check_busy()
        res=classify(rows,a.reps)
        summary=dict(schema=SCHEMA,kind="unscored-dev-capacity",results=res,
                     production_promoted=False,
                     note="one host, immutable contexts; no model quality or request-latency inference")
        save(a.out/"complete.json",summary)
        print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
