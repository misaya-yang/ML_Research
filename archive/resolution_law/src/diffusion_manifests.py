"""Predeclare the DDIM kernel and event calibration before generation."""
import argparse
import json
from pathlib import Path

import numpy as np
from bank_common import digest, guard
from manifests import write_manifest


def make(cell, split, purpose):
    root = Path.home()/"models/particle-research"
    cifar = cell == "D1"
    model = root / ("google/ddpm-cifar10-32" if cifar else "anton-l/ddpm-butterflies-128")
    unet = model if cifar else model/"unet"
    scheduler = model if cifar else model/"scheduler"
    splits = guard.WS/"splits.json"
    ids = json.loads(splits.read_text())["cells"][cell][split]
    events = {"E1": dict(feature="mean_lum", quantile=.9)}
    if cifar:
        events["E2"] = dict(feature="rg_std", quantile=.98)
    calibration = f"B_cal_{cell}_events_dev_v1"
    if purpose == "calibration":
        assert split == "dev"
        label = calibration
        ids = ids[:256 if cifar else 128]
        k,steps = 0,[]
        source = None
    else:
        rows = guard.load_sealed_rows(calibration)
        guard.assert_split(rows,"dev")
        assert all(r["purpose"] == "calibration" and r["kind"] == "base" and r["cell"] == cell for r in rows)
        source = dict(run_id=calibration, rows_sha256=guard.require_sealed(calibration)[0]["rows_sha256"])
        for e in events.values():
            scores = np.array([r["features"][e["feature"]] for r in rows])
            e["threshold"] = float(np.quantile(scores,e["quantile"],method="linear"))
            e["soft_scale"] = float(np.std(scores,ddof=1))
            assert e["soft_scale"] > 0
        if purpose == "gate_smoke":
            assert cifar and split == "dev"
            ids = ids[:guard.prereg()["minimums"]["D1_roots_per_split"]]
            k,steps,label = 8,[0,6,12,18],f"G0_{cell}_dev_v1"
        else:
            k,steps = (16,[0,3,6,10,14,18,22]) if cifar else (8,[0,5,10,15,20])
            label = f"{cell}_bank_{split}_v1"
    index = model/"model_index.json"
    sampler = dict(scheduler="DDIMScheduler",timestep_spacing="trailing",eta=1.0,use_clipped_model_output=True,
                   steps=25,dtype="float32",scheduler_sha=guard.sha256_file(scheduler/"scheduler_config.json"),
                   config_sha=guard.sha256_file(unet/"config.json"),weights_sha=guard.sha256_file(unet/"diffusion_pytorch_model.safetensors"))
    count = 1+k*len(steps)
    m = dict(cell=cell,split=split,purpose=purpose,problem_ids=ids,problem_ids_sha=digest(ids),
             splits_sha256=guard.sha256_file(splits),model_path=str(unet),scheduler_path=str(scheduler),
             model_index=str(index),model_sha=guard.sha256_file(index),sampler=sampler,sampler_hash=digest(sampler),
             cap=25,B=1,K=k,depths=steps,events=events,event_hash=digest(events),calibration=source,
             features_sha=guard.sha256_file(guard.WS/"src/test2_features.py"),
             seeds_rule="SHA256(JSON([run_id,root_id,kind,step,lane]))[:64 bits] >> 1, one CPU torch.Generator per path; fresh noise per step",
             block_size=32 if cifar else 4,max_batch=128 if cifar else 8,rows_per_problem=count,
             expect_rows=count*len(ids),grader="TEST2 named feature > dev-calibrated threshold")
    return write_manifest(label,m)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("purpose",choices=["calibration","gate_smoke","atlas"])
    p.add_argument("--cell",choices=["D1","D2"],required=True)
    p.add_argument("--split",choices=["dev","test"],default="dev")
    a = p.parse_args()
    print(make(a.cell,a.split,a.purpose))
