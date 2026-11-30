"""Reserve distinct effective Torch CPU RNG streams without changing a frozen seed rule."""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import sys

from bank_common import digest,guard,seed_for
from run_state import ledger,now

ROOT=guard.WS/"manifests/seed_domains"
KEYS=guard.RUNS/"archives/seed_domains"
MASK=(1<<32)-1


def dump(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()


def byte_keys(keys):
    a=array("I",sorted(keys))
    assert a.itemsize==4
    if sys.byteorder!="little":a.byteswap()
    return a.tobytes()


def bank_suffixes(m):
    out=[]
    for pid in m["problem_ids"][m.get("parent_n",0):]:
        out.append(b","+dump([pid,"base",0,-1])[1:])
        for t in m["depths"]:
            for j in range(m["K"]):
                out.append(b","+dump([pid,"fresh" if t==0 else "cont",t,j])[1:])
    return out


def stream_generator(m):
    if m.get("runner")!="live_diffusion.py":
        suffixes=bank_suffixes(m)
        def keys(run):
            start=b"["+dump(run)
            for tail in suffixes:
                full=hashlib.sha256(start+tail).digest()
                yield (int.from_bytes(full[:8],"big")>>1)&MASK
        return keys
    configs={}
    for c in m["configurations"]:
        domain=("paired_dev_lambda",c["lanes"],c["event"]) if m["purpose"]=="lambda_calibration" else (c["id"],)
        configs[domain]=c
    def keys(run):
        for pid in m["problem_ids"]:
            for domain,c in configs.items():
                group=seed_for(run,pid,*domain)
                for j in range(c["lanes"]):yield seed_for(group,"noise",j)&MASK
                if c["arm"]=="fk":yield seed_for(group,"resampling")&MASK
    return keys


def occupied_keys():
    # All ingredients are job metadata or precommitted design fields. This
    # planner never reads a generated outcome, even after a test bank exists.
    occupied={41003}
    dependencies=[]
    for name in ["B_cal_D1_events_dev_v1","G0_D1_dev_v1","B_cal_D2_events_dev_v1"]:
        mp=guard.WS/"manifests"/(name+".json")
        if not mp.exists():continue
        m=json.loads(mp.read_text())
        keys=list(stream_generator(m)(name));unique=set(keys)
        if len(keys)!=len(unique) or unique & occupied:
            raise ValueError(f"Effective key collision in prior acquisition {name}; inspect scope before proceeding")
        occupied.update(unique)
        dependencies.append(dict(run_id=name,manifest_sha256=guard.sha256_file(mp),
                                 effective_keys_sha256=hashlib.sha256(byte_keys(unique)).hexdigest()))
    for p in sorted(ROOT.glob("*.json")):
        sha=guard.sha256_file(p)
        if sha not in guard.LEDGER.read_text():raise ValueError(f"Unregistered seed reservation {p}")
        r=json.loads(p.read_text());kpath=guard.REPO/r["effective_keys_file"]
        if guard.sha256_file(kpath)!=r["effective_keys_sha256"]:raise ValueError(kpath)
        a=array("I");a.frombytes(kpath.read_bytes())
        if sys.byteorder!="little":a.byteswap()
        keys=set(a)
        if len(keys)!=r["unique_streams"] or keys&occupied:raise ValueError("Overlapping reserved domains")
        occupied.update(keys);dependencies.append(dict(run_id=r["run_id"],reservation_sha256=sha))
    return occupied,dependencies


def reserve(logical):
    path=ROOT/(logical+".json")
    if path.exists():
        if guard.sha256_file(path) not in guard.LEDGER.read_text():raise ValueError("Unregistered existing receipt")
        return json.loads(path.read_text())["run_id"]
    mp=guard.WS/"manifests"/(logical+".json");m=json.loads(mp.read_text())
    assert m["cell"] in ("D1","D2") and guard.sha256_file(mp) in guard.LEDGER.read_text()
    if (guard.run_dir(logical)/"job.json").exists():raise ValueError("Never relabel an existing run")
    occupied,deps=occupied_keys();generate=stream_generator(m)
    original=list(generate(logical));base=set(original);internal=len(original)-len(base);overlap=len(base&occupied)
    trial=0
    while True:
        physical=logical if trial==0 else f"{logical}_rng{trial}"
        if trial==0 and not internal and not overlap:
            chosen=base;break
        if trial:
            chosen=set()
            for key in generate(physical):
                if key in chosen or key in occupied:break
                chosen.add(key)
            else:
                break
        trial+=1
    assert len(chosen)==len(original) and not chosen&occupied
    KEYS.mkdir(parents=True,exist_ok=True);ROOT.mkdir(exist_ok=True)
    kp=KEYS/(logical+".u32le");kp.open("xb").write(byte_keys(chosen))
    receipt=dict(logical_manifest=mp.name,manifest_sha256=guard.sha256_file(mp),run_id=physical,original_name=logical,
        candidate_index=trial,original_internal_effective_collisions=internal,original_cross_domain_collisions=overlap,
        unique_streams=len(chosen),reserved_before=len(occupied),effective_keys_file=str(kp.relative_to(guard.REPO)),
        effective_keys_sha256=guard.sha256_file(kp),prior_domains=deps,created_utc=now(),
        rule="First physical run ID in [original, original_rng1, ...] whose original frozen seed rule yields unique Torch CPU low-32-bit keys disjoint from all prior reserved streams. No outcomes enter this operation.",
        intentional_common_random_numbers=m["purpose"]=="lambda_calibration")
    with path.open("x") as f:json.dump(receipt,f,indent=2);f.write("\n")
    ledger(logical+" seed domain · FROZEN",[str(path.relative_to(guard.REPO))+" sha256 "+guard.sha256_file(path),
           "physical run id: "+physical,"frozen scientific manifest: "+str(mp.relative_to(guard.REPO))+" sha256 "+receipt["manifest_sha256"],
           "effective stream keys: "+receipt["effective_keys_file"]+" sha256 "+receipt["effective_keys_sha256"]])
    return physical


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("manifests",nargs="+")
    for logical in p.parse_args().manifests:
        print(json.dumps(dict(manifest=logical,run_id=reserve(logical))),flush=True)
