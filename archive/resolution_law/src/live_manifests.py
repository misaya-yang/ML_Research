"""Construct live references from a ledgered bank and the applicable dev decisions."""
import argparse
import json
from pathlib import Path
from bank_common import digest,guard,resolved_run
from manifests import write_manifest


def base_manifest(cell,split):
    p=guard.WS/"manifests"/f"{cell}_bank_{split}_v1.json"
    if guard.sha256_file(p) not in guard.LEDGER.read_text():
        raise ValueError("Bank design is not frozen")
    m=json.loads(p.read_text())
    m.pop("created_utc")
    m["parent_manifest_sha"]=guard.sha256_file(p)
    return m


def cohort(m,ids,count):
    m.update(problem_ids=ids,problem_ids_sha=digest(ids),rows_per_problem=count,expect_rows=len(ids)*count)


def tuning_manifest():
    m=base_manifest("D1","dev")
    spec=[dict(id=f"fk_{e}_n4_l{j}",event=e,arm="fk",lanes=4,**{"lambda":v},resample_steps=[6,12,18])
          for e in m["events"] for j,v in enumerate([0.,.5,1.,2.,4.])]
    m.update(purpose="lambda_calibration",runner="live_diffusion.py",configurations=spec,block_size=16)
    cohort(m,m["problem_ids"][:guard.prereg()["minimums"]["D1_roots_per_split"]],sum(c["lanes"] for c in spec))
    return write_manifest("D1_lambda_dev_v1",m)


def choose_lambda():
    logical="D1_lambda_dev_v1";run=resolved_run(logical)
    p=guard.WS/"manifests"/(logical+".json")
    m=json.loads(p.read_text())
    assert m["purpose"]=="lambda_calibration" and guard.sha256_file(p) in guard.LEDGER.read_text()
    rows=guard.load_sealed_rows(run)
    guard.assert_split(rows,"dev")
    sha=guard.sha256_file(p)
    assert len(rows)==m["expect_rows"] and all(r["manifest_sha"]==sha and r["sampler_hash"]==m["sampler_hash"]
                                               and r["grader_hash"]==m["event_hash"] for r in rows)
    expected={(pid,c["id"],j) for pid in m["problem_ids"] for c in m["configurations"] for j in range(c["lanes"])}
    assert {(r["root_id"],r["configuration"],r["lane"]) for r in rows}==expected
    hit={}
    for r in rows:
        key=(r["target"],r["configuration"],r["root_id"])
        hit[key]=hit.get(key,False) or bool(r["events"][r["target"]])
    decisions={}
    for event in m["events"]:
        configs=[c for c in m["configurations"] if c["event"]==event]
        rates={c["id"]:sum(hit[event,c["id"],p] for p in m["problem_ids"])/len(m["problem_ids"]) for c in configs}
        best=max(configs,key=lambda c:(rates[c["id"]],-c["lambda"]))
        decisions[event]=dict(strength=best["lambda"],width=best["lanes"],dev_success=rates)
    return decisions,dict(run_id=run,rows_sha256=guard.require_sealed(run)[0]["rows_sha256"],
                          manifest_sha256=guard.sha256_file(p))


def prepare_llm(cell,split,arm,depth):
    assert split=="test"
    frozen=guard.require_prediction_freeze()
    decisions=json.loads(guard.FREEZE.read_text())["live_design"][cell]
    m=base_manifest(cell,split)
    if arm=="entropy":
        assert split=="test" and "entropy" in decisions
        m["entropy_threshold"]=decisions["entropy"]["entropy_threshold"]
        m["source_run"]=f"{cell}_bank_test_v1"
        repetitions=m["B"];lanes=2;tag="entropy"
    elif arm=="full_lattice":
        assert cell=="L3" and split=="test"
        depth=m["cap"];lanes=8;repetitions=8;tag="full_lattice"
    else:
        assert arm=="lattice" and depth in (decisions["coupling_depth"],4)
        lanes=2;repetitions=8;tag=f"couple_d{depth}"
    m.update(purpose="live",runner="live_llm.py",arm=arm,
             coupling_depth=depth,lanes=lanes,repetitions=repetitions,freeze_sha256=frozen,
             lattice_source_sha=guard.sha256_file(guard.REPO/"experiments/prefix_sampling/e1p/e1p_lattice.py"))
    ids=m["problem_ids"]
    cohort(m,ids,lanes*repetitions)
    label=f"{cell}_{tag}_live_{split}_v1"
    return write_manifest(label,m)


def prepare_diff(split):
    assert split=="test"
    frozen=guard.require_prediction_freeze()
    decisions=json.loads(guard.FREEZE.read_text())["live_design"]
    m=base_manifest("D1",split)
    events=[e for e in m["events"] if "D1."+e in decisions]
    assert events
    depths={4,*[decisions["D1."+e]["coupling_depth"] for e in events]}
    spec=[dict(id=f"antithetic_d{d}",event=events[0],arm="antithetic",depth=d,lanes=2) for d in sorted(depths)]
    for e in events:
        lam=decisions["D1."+e]["lambda"]
        for n in (2,4,8):
            spec.append(dict(id=f"fk_{e}_n{n}",event=e,arm="fk",lanes=n,**{"lambda":lam},resample_steps=[6,12,18]))
    m.update(purpose="live",runner="live_diffusion.py",
             configurations=spec,block_size=16,freeze_sha256=frozen)
    ids=m["problem_ids"]
    cohort(m,ids,sum(c["lanes"] for c in spec))
    return write_manifest(f"D1_live_{split}_v1",m)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["tune","test"])
    p.add_argument("--cell")
    p.add_argument("--arm",choices=["lattice","full_lattice","entropy"],default="lattice")
    p.add_argument("--depth",type=int,default=4)
    a=p.parse_args()
    if a.stage=="tune": target=tuning_manifest()
    elif a.cell=="D1": target=prepare_diff("test")
    else: target=prepare_llm(a.cell,"test",a.arm,a.depth)
    print(target)
