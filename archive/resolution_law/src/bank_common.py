"""Frozen inputs, row seeds, guarded splits, and restartable per-problem output."""
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import rl_guard as guard


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(data).hexdigest()


def seed_for(*key):
    return int(digest(key)[:16], 16) >> 1


def resolved_run(logical):
    path=guard.WS/"manifests/seed_domains"/(logical+".json")
    if not path.is_file():return logical
    if guard.sha256_file(path) not in guard.LEDGER.read_text():raise ValueError("Unregistered seed domain")
    r=json.loads(path.read_text())
    if guard.sha256_file(guard.WS/"manifests"/r["logical_manifest"])!=r["manifest_sha256"]:
        raise ValueError("Frozen seed domain refers to a different manifest")
    return r["run_id"]


def load_manifest(path):
    path = Path(path)
    if guard.sha256_file(path) not in guard.LEDGER.read_text():
        raise ValueError(f"Unregistered manifest: {path}")
    manifest = json.loads(path.read_text())
    if manifest["split"] == "test":
        guard.require_prediction_freeze()
    if manifest["split"] not in {"dev", "test"}:
        raise ValueError("Unknown split")
    if manifest["cell"].startswith("D") and manifest["purpose"] in ("atlas","atlas_extension","lambda_calibration","live"):
        reservation=guard.WS/"manifests/seed_domains"/(path.stem+".json")
        if not reservation.is_file():raise ValueError("Missing effective Torch RNG stream reservation")
        physical=resolved_run(path.stem)
        if os.environ.get("RL_RUN_ID") and os.environ["RL_RUN_ID"]!=physical:
            raise ValueError("Physical run ID does not match the collision-free reservation")
    splits_path = guard.WS / "splits.json"
    if guard.sha256_file(splits_path) != manifest["splits_sha256"]:
        raise ValueError("Frozen split digest changed")
    splits = json.loads(splits_path.read_text())
    allowed = set(splits["cells"][manifest["cell"]][manifest["split"]])
    ids = manifest["problem_ids"]
    if manifest["purpose"]=="atlas_extension":
        if manifest["split"]!="dev" or guard.FREEZE.exists() and os.environ.get("RL_RUN_ID"):
            raise ValueError("Extensions generate only on dev before the freeze")
        order=sorted((p for p,h in splits["pools"][manifest["extension_pool"]].items() if int(h[0],16)<8),
                     key=splits["pools"][manifest["extension_pool"]].get)
        assert ids==order[:len(ids)] and set(ids[:manifest["parent_n"]])==allowed
        plan_path=guard.RUNS/"analysis/gates/G1_extension_plan.json"
        if not plan_path.is_file() or guard.sha256_file(plan_path) not in guard.LEDGER.read_text():
            raise ValueError("The extension budget and roster are not frozen")
        plan=json.loads(plan_path.read_text())
        match=[e for e in plan["entries"] if e.get("logical_run")==path.stem]
        assert len(match)==1 and match[0]["manifest_sha"]==guard.sha256_file(path)
        assert match[0]["parent"]["rows_sha256"]==manifest["parent_rows_sha"]
        assert match[0]["parent"]["manifest_sha256"]==manifest["parent_manifest_sha"]
        assert match[0]["parent"]["run_id"]==manifest["parent_run"] and manifest["block_size"]==1
        allowed=set(ids)
    if len(ids) != len(set(ids)) or not set(ids) <= allowed or digest(ids) != manifest["problem_ids_sha"]:
        raise ValueError("Invalid cohort membership or ordering")
    if guard.sha256_file(manifest["model_index"]) != manifest["model_sha"]:
        raise ValueError("Model index mismatch")
    if manifest["purpose"] in ("gate_smoke", "atlas", "atlas_extension"):
        minimums = guard.prereg()["minimums"]
        cell = manifest["cell"]
        if cell in ("L1", "L2", "L3"):
            key = f"{cell}_{manifest['split']}_problems"
            guard.assert_min(key, len(ids), minimums[key])
        if cell.startswith("L"):
            guard.assert_min("base_traces_B", manifest["B"], minimums["base_traces_B"])
        if cell == "D1":
            guard.assert_min("D1_roots_per_split", len(ids), minimums["D1_roots_per_split"])
        for name, value in [("continuations_K", manifest["K"]), ("depths", len(manifest["depths"]))]:
            minimum = minimums[name + ("_L2_only" if cell == "L2" else "")]
            guard.assert_min(name, value, minimum)
    return manifest


def run_folder():
    folder = Path(os.environ["RL_RUN_DIR"]).resolve()
    assert folder.parent == guard.RUNS / "runs" and not (folder / "SEALED").exists()
    lock = json.loads((guard.RUNS / ".gpu.lock").read_text())
    assert lock["run_id"] == folder.name and os.environ["RL_RUN_ID"] == folder.name
    return folder


def recover(path, ids, count, manifest_sha, resume):
    """Validate all complete blocks and trim only the interrupted trailing block."""
    if not path.exists():
        return 0
    if not resume:
        raise ValueError("Existing rows require --resume")
    complete, within, last_good = 0, 0, 0
    with path.open("rb+") as f:
        for line in iter(f.readline, b""):
            if not line.endswith(b"\n"):
                break
            try:
                row = json.loads(line)
            except (UnicodeDecodeError, json.JSONDecodeError):
                if f.read(1):
                    raise ValueError("Malformed interior row")
                break
            if complete >= len(ids) or row["problem_id"] != ids[complete] or row["manifest_sha"] != manifest_sha:
                raise ValueError("Existing rows disagree with frozen manifest order")
            if row["row_index"] != within:
                raise ValueError("Unexpected row within problem")
            within += 1
            if within == count:
                complete += 1
                within = 0
                last_good = f.tell()
        if f.seek(0, 2) != last_good:
            f.truncate(last_good)
    return complete


def append_problem(stream, rows, manifest, checksum, pid):
    assert len(rows) == manifest["rows_per_problem"]
    for idx, row in enumerate(rows):
        row.update(row_index=idx, cell=manifest["cell"], split=manifest["split"], problem_id=pid,
                   manifest_sha=checksum, purpose=manifest["purpose"])
        stream.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
    stream.flush()


def verify_extension_parent(m):
    parent=m["parent_run"];seal,job,_=guard.require_sealed(parent)
    assert seal["rows_sha256"]==m["parent_rows_sha"]
    mp=Path(job["cmd"][job["cmd"].index("--manifest")+1])
    assert guard.sha256_file(mp)==m["parent_manifest_sha"]
    pm=json.loads(mp.read_text())
    assert pm["purpose"]=="atlas" and pm["split"]=="dev" and pm["problem_ids"]==m["problem_ids"][:m["parent_n"]]
    changed={"created_utc","purpose","problem_ids","problem_ids_sha","expect_rows","block_size"}
    assert all(m[k]==v for k,v in pm.items() if k not in changed)
    assert seal["rows"]==job["expect_rows"]==pm["expect_rows"]==m["parent_n"]*m["rows_per_problem"]
    return parent


def extend_from_seal(output,start,m,checksum):
    if m["purpose"]!="atlas_extension":return start
    parent=verify_extension_parent(m)
    if start>=m["parent_n"]:return start
    rows=guard.load_sealed_rows(parent);guard.assert_split(rows,"dev")
    size=m["rows_per_problem"];assert len(rows)==m["parent_n"]*size
    with output.open("a") as f:
        for i in range(start,m["parent_n"]):
            original=rows[i*size:(i+1)*size];pid=m["problem_ids"][i]
            assert all(r["problem_id"]==pid and r["manifest_sha"]==m["parent_manifest_sha"] for r in original)
            copied=[dict(r,origin_run=parent,origin_row_sha=digest(r)) for r in original]
            append_problem(f,copied,m,checksum,pid)
    return m["parent_n"]


def durable_json(path,value):
    tmp=path.with_name(path.name+f".pending.{os.getpid()}")
    with tmp.open("x") as f:
        json.dump(value,f,allow_nan=False,separators=(",",":"));f.write("\n");f.flush();os.fsync(f.fileno())
    os.link(tmp,path)
    tmp.unlink()
    # Persist the reservation directory entry before allowing model work.
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def extension_debits(folder):
    records=[]
    for p in sorted((folder/"extension_work").glob("*.reserve.json")):
        item=json.loads(p.read_text());done=p.with_name(p.name.replace(".reserve.json",".done.json"))
        if done.is_file():
            settlement=json.loads(done.read_text())
            assert settlement["reservation_sha256"]==guard.sha256_file(p)
            debit=settlement["actual_work"]
            assert 0<=debit<=item["reserved_work"]
        else:debit=item["reserved_work"]
        records.append(dict(reservation=p.name,settled=done.is_file(),debit=debit))
    return records


def reserve_extension_work(m,pids):
    if m["purpose"]!="atlas_extension":return None
    assert len(pids)==m["block_size"]==1
    pid=pids[0];i=m["problem_ids"].index(pid);assert i>=m["parent_n"]
    folder=run_folder();logs=folder/"extension_work";logs.mkdir(exist_ok=True)
    attempt=json.loads((folder/"job.json").read_text())["attempt"]
    debit=sum(r["debit"] for r in extension_debits(folder))
    worst=m["worst_new_work_per_id"]
    if debit+worst>m["additional_work_limit"]:raise ValueError("No complete new unit fits the remaining extension work")
    serial=1+sum(1 for _ in logs.glob(f"p{i}_r*.reserve.json"))
    ticket=logs/f"p{i}_r{serial}.reserve.json"
    durable_json(ticket,dict(attempt=attempt,problem_id=pid,reserved_work=worst,previous_debit=debit))
    return ticket


def settle_extension_work(ticket,stream,rows,m):
    if ticket is None:return
    stream.flush();os.fsync(stream.fileno())
    field="nfe_spent" if m["cell"].startswith("D") else "gen_len"
    actual=sum(r[field] for r in rows)
    assert actual<=m["worst_new_work_per_id"]
    durable_json(ticket.with_name(ticket.name.replace(".reserve.json",".done.json")),
                 dict(reservation_sha256=guard.sha256_file(ticket),actual_work=actual))
