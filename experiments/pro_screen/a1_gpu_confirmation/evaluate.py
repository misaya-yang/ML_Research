"""Evaluate locked rules on fresh GPU probabilities and compare the original CPU controls."""

import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
import zipfile

for env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[env] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments/pro_screen/product_batch"))
from asymmetric import three_by_two_costs
from query_floor import header
from pilot_table import event_masses, table_costs

OUT = ROOT / "results/pro_screen/a1_gpu_confirmation"
OLD = OUT.parent / "a1_cross"
CACHE = ROOT / "results/local_runs/pro-a1-gpu-confirmation"
BRIDGE_ARCHIVE = ROOT / "results/local_runs/pro-a1-cross/distributions.npz"
METHODS = ("paired", "routed", "routed_p", "routed_q", "fixed_3p2q", "fixed_2p3q",
           "random_direction", "reverse_direction", "balanced_floor", "calibrated", "calibrated_p", "calibrated_q")
SEED = 20261127041


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def vocabulary(receipt):
    path = OLD / "vocabulary.tsv.gz"
    assert file_hash(path) == receipt["vocabulary_tsv_gz_sha256"]
    maps = [np.full(receipt["per_source"][side]["output_head_rows"], -1, dtype="int32") for side in ("p", "q")]
    display, first = [], []
    private = 256
    with gzip.open(path, "rt") as stream:
        for i, row in enumerate(csv.DictReader(stream, delimiter="\t")):
            assert int(row["union_id"]) == i
            if row["label_kind"] == "bytes":
                raw = bytes.fromhex(row["bytes_hex"])
                display.append(repr(raw))
                first.append(raw[0])
            else:
                display.append(f'{row["label_kind"]}:{i}')
                first.append(private)
                private += 1
            for arr, col in zip(maps, ("gpt2_ids", "qwen_ids")):
                for k in filter(None, row[col].split(",")):
                    assert arr[int(k)] == -1
                    arr[int(k)] = i
    assert all((arr >= 0).all() for arr in maps) and len(first) == receipt["union_size"]
    group = np.argsort(first, kind="stable")
    values = np.asarray(first)[group]
    starts = np.r_[0, np.flatnonzero(np.diff(values)) + 1]
    assert len(starts) == private
    return maps, display, group, starts


def costs(p, q, policy):
    # The label oracles normalize their own binary64 weights before drawing.
    p, q = p / math.fsum(p), q / math.fsum(q)
    product = p*q
    z = float(product.sum())
    assert 0 < z <= 1 + 1e-14
    p2, q2 = float(p@p), float(q@q)
    joint_square = float(product@product)
    record = three_by_two_costs(z, p2, q2, float(p@product), float(q@product), joint_square)
    p_peak, q_peak = float(p.max()), float(q.max())
    record.update(Z=z, p2=p2, q2=q2, p_peak=p_peak, q_peak=q_peak, balanced_floor=2*max(p_peak, q_peak)/z,
                  any_floor=(p_peak + q_peak)/z)
    mass = event_masses(record, both=p2*q2-joint_square)
    a,b = table_costs(record, mass, policy)
    record.update(calibrated=a+b, calibrated_p=a, calibrated_q=b)
    assert record["routed"] <= record["random_direction"] + 1e-10 * record["paired"]
    return record


def describe(rows):
    means = {k: statistics.fmean(row[k] for row in rows) for k in METHODS}
    saves = [1-row["routed"]/row["paired"] for row in rows]
    trial_oracle = statistics.fmean(min(row["paired"], row["fixed_3p2q"], row["fixed_2p3q"]) for row in rows)
    return {"n": len(rows), "means": means, "savings_vs_pair": 1-means["routed"]/means["paired"],
            "savings_vs_dev_fixed": 1-means["routed"]/means["fixed_3p2q"],
            "below_balanced_floor": 1-means["routed"]/means["balanced_floor"],
            "median_fraction_saved": statistics.median(saves),
            "wins_vs_pair": sum(row["routed"] < row["paired"] for row in rows),
            "wins_vs_dev_fixed": sum(row["routed"] < row["fixed_3p2q"] for row in rows),
            "per_input_best_of_three_paid_trials": trial_oracle,
            "routed_excess_vs_per_input_best_trial": means["routed"]/trial_oracle-1,
            "calibrated_savings_vs_dev_fixed": 1-means["calibrated"]/means["fixed_3p2q"],
            "calibrated_savings_vs_pairs": 1-means["calibrated"]/means["paired"]}


def summarize(rows):
    summary = describe(rows)
    ranks = sorted(rows, key=lambda r: -r["paired"])
    removed = ranks[:2]
    rest = ranks[2:]
    summary["without_two_largest_pair_costs"] = describe(rest)
    summary["largest_pair_costs"] = [{k: row[k] for k in ("title", "paired", "routed", "fixed_3p2q",
                                                           "Z", "p_mode", "q_mode")} for row in removed]
    delta = sum(row["paired"] - row["routed"] for row in rows)
    summary["top_two_share_of_net_savings"] = sum(row["paired"]-row["routed"] for row in removed)/delta if delta else None
    summary["top_two_share_of_pair_cost"] = sum(row["paired"] for row in removed)/sum(row["paired"] for row in rows)
    # Resample independent units of analysis (whole articles), with the same index draws for all methods.
    rng = random.Random(SEED)
    matrix = np.asarray([[r[k] for k in ("routed", "paired", "fixed_3p2q", "balanced_floor", "calibrated")] for r in rows])
    measures = []
    for _ in range(4096):
        sums = matrix[rng.choices(range(len(rows)), k=len(rows))].sum(axis=0)
        routed, paired, fixed, floor, calibrated = sums
        measures.append((1-routed/paired, 1-routed/fixed, 1-routed/floor, 1-calibrated/paired, 1-calibrated/fixed))
    bounds = np.quantile(measures, (.025, .975), axis=0)
    summary["article_bootstrap_95"] = {name: bounds[:, i].tolist() for i, name in enumerate(
        ("savings_vs_pair", "savings_vs_dev_fixed", "below_balanced_floor",
         "calibrated_savings_vs_pairs", "calibrated_savings_vs_dev_fixed"))}
    return summary


def main():
    start, cpu = time.monotonic(), time.process_time()
    lock = json.loads((OUT / "panel_lock.json").read_text())
    assert file_hash(OUT / "documents.jsonl") == lock["documents_sha256"]
    assert file_hash(Path(__file__).with_name("protocol.json")) == lock["protocol_sha256"]
    docs = [json.loads(line) for line in (OUT / "documents.jsonl").read_text().splitlines()]
    policy_lock = OUT / "dev_policy_lock.json"
    assert file_hash(policy_lock) == json.loads((OUT / "dev_policy_preanalysis.json").read_text())["dev_policy_sha256"]
    policy = json.loads(policy_lock.read_text())["policy"]
    old = json.loads((OLD / "frozen_inputs.json").read_text())
    receipts = [json.loads((OUT / f"gpu_{s}.json").read_text()) for s in ("p", "q")]
    assert all(r["documents"] == len(docs) and r["signature"]["inputs_sha256"] == lock["documents_sha256"]
               and r["signature"]["device"] == "gpu" for r in receipts)
    maps, display, group, starts = vocabulary(old)
    fresh_hashes = [hashlib.sha256(), hashlib.sha256()]
    old_hashes = [hashlib.sha256(), hashlib.sha256()]
    rows, bridge = [], []
    with zipfile.ZipFile(BRIDGE_ARCHIVE) as frozen, frozen.open("p.npy") as p0, frozen.open("q.npy") as q0:
        assert header(p0) == header(q0) == (64, len(display))
        for i, doc in enumerate(docs):
            native = []
            for j, s in enumerate(("p", "q")):
                source = np.load(CACHE / s / f"{i:04d}.npy", allow_pickle=False)
                assert source.dtype == np.float64 and source.shape == maps[j].shape
                assert np.all(np.isfinite(source) & (source > 0)) and abs(math.fsum(source)-1) <= 2e-14
                fresh_hashes[j].update(source.tobytes())
                native.append(np.bincount(maps[j], weights=source, minlength=len(display)))
            p, q = native
            modes = display[int(p.argmax())], display[int(q.argmax())]
            identity = {k: doc[k] for k in ("panel", "doc", "title", "split")}
            native_costs = costs(p, q, policy)
            rows.append(dict(**identity, resolution="native", p_mode=modes[0], q_mode=modes[1], **native_costs))
            projected = [np.add.reduceat(law[group], starts) for law in native]
            assert all(abs(math.fsum(x)-1.0) < 2e-13 for x in projected)
            byte_modes = [str(int(x.argmax())) for x in projected]
            rows.append(dict(**identity, resolution="first_byte", p_mode=byte_modes[0], q_mode=byte_modes[1],
                             **costs(*projected, policy)))
            if doc["panel"] == "bridge":
                original = []
                for s, h in zip((p0, q0), old_hashes):
                    buffer = s.read(8*len(display))
                    assert len(buffer) == 8*len(display)
                    h.update(buffer)
                    original.append(np.frombuffer(buffer, dtype="<f8"))
                target = p*q
                reference = original[0]*original[1]
                ref_cost = costs(*original, policy)
                bridge.append(dict(doc=i, title=doc["title"],
                    p_tv=float(.5*np.abs(p-original[0]).sum()), q_tv=float(.5*np.abs(q-original[1]).sum()),
                    target_tv=float(.5*np.abs(target/target.sum()-reference/reference.sum()).sum()),
                    p_same_top=int(p.argmax() == original[0].argmax()), q_same_top=int(q.argmax() == original[1].argmax()),
                    cpu_paired=ref_cost["paired"], cpu_routed=ref_cost["routed"],
                    gpu_paired=native_costs["paired"], gpu_routed=native_costs["routed"]))
            if i % 4 == 3:
                delay = (time.process_time()-cpu)/.15 - (time.monotonic()-start)
                if delay > 0:
                    time.sleep(delay)
    assert len(bridge) == 64
    assert all(h.hexdigest() == old["per_source"][s]["union_weights_sha256"]
               for h, s in zip(old_hashes, ("p", "q")))
    assert all(h.hexdigest() == r["native_weights_sha256"] for h, r in zip(fresh_hashes, receipts))
    panels = {}
    for res in ("native", "first_byte"):
        selected = [r for r in rows if r["resolution"] == res]
        panels[res] = {k: summarize([r for r in selected if r["panel"] == k]) for k in lock["panel_counts"]}
        panels[res]["pooled_unseen"] = summarize([r for r in selected if r["panel"] != "bridge"])
    bread = {k: {"mean": statistics.fmean(r[k] for r in bridge), "max": max(r[k] for r in bridge)}
             for k in ("p_tv", "q_tv", "target_tv")}
    bread.update({k: sum(r[k] for r in bridge) for k in ("p_same_top", "q_same_top")})
    bread["cpu_savings"] = 1-sum(r["cpu_routed"] for r in bridge)/sum(r["cpu_paired"] for r in bridge)
    bread["gpu_savings"] = panels["native"]["bridge"]["savings_vs_pair"]
    write_csv(OUT / "expected_costs.csv", rows)
    write_csv(OUT / "cpu_gpu_bridge.csv", bridge)
    summary = {"panel_lock_sha256": file_hash(OUT / "panel_lock.json"),
               "supplementary_policy_sha256": file_hash(policy_lock),
               "sampler_sha256": file_hash(ROOT/"experiments/pro_screen/product_batch/asymmetric.py"),
               "evaluation_sha256": file_hash(Path(__file__)), "bootstrap_reps": 4096, "seed_per_panel": SEED,
               "panels": panels, "cpu_gpu_bridge": bread, "wall_seconds": time.monotonic()-start,
               "process_cpu_seconds": time.process_time()-cpu}
    (OUT/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    for k in ("unseen_validation", "unseen_train256", "pooled_unseen"):
        value = panels["native"][k]
        print(k, value["n"], value["savings_vs_pair"], value["savings_vs_dev_fixed"], value["below_balanced_floor"])


if __name__ == "__main__":
    main()
