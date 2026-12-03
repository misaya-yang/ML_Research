"""Prepare native-ID requests, or collect them on a separately approved CPU host."""

import argparse
from collections import defaultdict
import csv
from fractions import Fraction as F
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def hash_file(p):
    with p.open("rb") as f:
        h = sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def encode(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":")) + "\n").encode()


def seq_hash(seq):
    import struct

    return sha256(struct.pack("<" + "i" * len(seq), *seq)).hexdigest()


def plan(root, target, kind):
    from extract_reverse_top32 import inputs

    _, old, docs, _, _, _, _, lock, _ = inputs(root, HERE / "rows.jsonl.gz")
    side = "q" if target == "qwen" else "p"
    meta = lock["per_source"][side]
    tokenizer = old.cache_tokenizer(target, meta)
    lookup = {}
    for file in (HERE / "rows.jsonl.gz", HERE / "reverse_top32_candidates.jsonl.gz"):
        with gzip.open(file, "rt") as stream:
            for row in map(json.loads, stream):
                if row["target"] == target:
                    lookup[row["doc"], row["u"]] = row
    selected = {}
    if kind == "named":
        with (HERE / "certificates/rounded/named_plan.tsv").open() as f:
            for item in csv.DictReader(f, delimiter="\t"):
                if item["target"] == target:
                    key = (int(item["doc"]), int(item["parent_native_id"]))
                    selected.setdefault(key, []).append(int(item["next_native_id"]))
    elif kind in ("top20", "top20-rounded"):
        if target != "gpt2":
            raise ValueError(
                "The forward top-20 interface has a full-panel indistinguishable pair"
            )
        base = HERE / "certificates"
        if kind == "top20-rounded":
            base = base / "three_decimal"
        with (base / "top20_reverse_plan.tsv").open() as f:
            for item in csv.DictReader(f, delimiter="\t"):
                selected[int(item["doc"]), int(item["parent_native_id"])] = []
    else:
        limit = 192 if kind == "top256" else (17 if target == "qwen" else 148)
        for key, row in sorted(lookup.items(), key=lambda z: z[1]["rank"]):
            if row["rank"] <= limit:
                selected[key] = (
                    [t for t, c, d in row["children"]] if kind == "full" else []
                )
    tasks = []
    for (doc, parent), children in selected.items():
        row = lookup[doc, parent]
        ids = tokenizer.encode(
            docs[doc]["common_prefix"], add_special_tokens=False
        ).ids + [parent]
        assert (
            seq_hash(ids[:-1]) == row["root_native_ids_sha256"]
            and seq_hash(ids) == row["appended_native_ids_sha256"]
        )
        tasks.append(
            {
                "doc": doc,
                "parent_native_id": parent,
                "history_sha256": seq_hash(ids),
                "input_ids": ids,
                "mode": "top" if kind.startswith("top") else "named",
                "top_k": (256 if kind == "top256" else 20)
                if kind.startswith("top")
                else None,
                "next_ids": sorted(children),
            }
        )
    return {
        "source": meta["source"],
        "dtype": meta["dtype"],
        "target": target,
        "kind": kind,
        "temperature": 1,
        "device": "cpu",
        "torch_threads": lock["torch_threads"],
        "torch": lock["torch"],
        "transformers": lock["transformers"],
        "model_file_sha256": meta["file_sha256"],
        "output_head_rows": meta["output_head_rows"],
        "rows": tasks,
    }


def observation(task, weights, source):
    import math
    import numpy as np

    array = np.asarray(weights, dtype=np.float64)
    if not np.isfinite(array).all() or (array < 0).any() or not array.any():
        raise ValueError("Unexpected exponential weights")
    unique, counts = np.unique(array, return_counts=True)
    bins = defaultdict(int)
    for weight, count in zip(unique, counts, strict=True):
        n, d = float(weight).as_integer_ratio()
        bins[d.bit_length() - 1] += int(count) * n
    exp = max(bins)
    integer_sum = sum(n << (exp - k) for k, n in bins.items())
    total = F(integer_sum, 1 << exp)
    old_total = math.fsum(array)
    indices = (
        task["next_ids"]
        if task["mode"] == "named"
        else (np.lexsort((np.arange(len(array)), -array))[: task["top_k"]].tolist())
    )
    entries = []
    for i in indices:
        exact = F(float(array[i])) / total
        rounded = F(float(array[i] / old_total))
        entries.append(
            {
                "id": int(i),
                "probability_interval": [
                    str(min(exact, rounded)),
                    str(max(exact, rounded)),
                ],
            }
        )
    return {
        "source": source,
        "doc": task["doc"],
        "parent_native_id": task["parent_native_id"],
        "history_sha256": task["history_sha256"],
        "mode": task["mode"],
        "top_k": task["top_k"],
        "entries": entries,
        "weights_sha256": sha256(array.tobytes()).hexdigest(),
    }


def publish(path, data):
    import os
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as item:
        tmp = Path(item.name)
        item.write(data)
        item.flush()
        os.fsync(item.fileno())
    try:
        os.link(tmp, path)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError("An existing receipt differs: " + str(path))
    finally:
        tmp.unlink(missing_ok=True)


def collect(spec, snapshot, out):
    import numpy as np
    import torch
    import transformers
    from transformers import AutoModelForCausalLM

    if (
        torch.__version__.split("+")[0] != spec["torch"]
        or transformers.__version__ != spec["transformers"]
    ):
        raise ValueError(
            "Use the torch/transformers versions recorded in the source manifest"
        )
    for name, h in spec["model_file_sha256"].items():
        if hash_file(snapshot / name) != h:
            raise ValueError("Snapshot does not match the frozen source: " + name)
    out.mkdir(parents=True, exist_ok=True)
    binding = sha256(encode(spec)).hexdigest()
    loaded = None
    for req in spec["rows"]:
        if seq_hash(req["input_ids"]) != req["history_sha256"]:
            raise ValueError("Input IDs changed")
        dst = out / (req["history_sha256"] + ".json")
        if dst.exists():
            wrapper = json.loads(dst.read_text())
            if (
                wrapper["plan_sha256"] != binding
                or sha256(encode(wrapper["record"])).hexdigest()
                != wrapper["record_sha256"]
                or wrapper["record"]["history_sha256"] != req["history_sha256"]
            ):
                raise ValueError("Checkpoint differs from the selected plan")
            continue
        if loaded is None:
            torch.set_num_threads(spec["torch_threads"])
            dtype = {"torch.float32": torch.float32, "torch.bfloat16": torch.bfloat16}[
                spec["dtype"]
            ]
            loaded = (
                AutoModelForCausalLM.from_pretrained(
                    snapshot,
                    local_files_only=True,
                    use_safetensors=True,
                    dtype=dtype,
                    trust_remote_code=False,
                )
                .to("cpu")
                .eval()
                .requires_grad_(False)
            )
        with torch.inference_mode():
            ids = torch.tensor([req["input_ids"]], dtype=torch.long, device="cpu")
            logits = (
                loaded(input_ids=ids, use_cache=False, logits_to_keep=1)
                .logits[0, -1]
                .double()
                .cpu()
                .numpy()
            )
            assert len(logits) == spec["output_head_rows"]
            weights = np.exp(logits - logits.max())
        record = observation(req, weights, spec["source"])
        wrapper = {
            "plan_sha256": binding,
            "record_sha256": sha256(encode(record)).hexdigest(),
            "record": record,
        }
        publish(dst, encode(wrapper))
    # The individually bound records are authoritative even if assembly is interrupted.
    return [
        json.loads((out / (r["history_sha256"] + ".json")).read_text())["record"]
        for r in spec["rows"]
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("plan")
    a.add_argument("root", type=Path)
    a.add_argument("target", choices=("gpt2", "qwen"))
    a.add_argument(
        "kind", choices=("full", "named", "top20", "top20-rounded", "top256")
    )
    a.add_argument("output", type=Path)
    a = sub.add_parser("collect")
    a.add_argument("plan", type=Path)
    a.add_argument("snapshot", type=Path)
    a.add_argument("checkpoints", type=Path)
    a.add_argument("output", type=Path)
    args = p.parse_args()
    if args.cmd == "plan":
        result = plan(args.root, args.target, args.kind)
        with args.output.open("xb") as dest:
            dest.write(encode(result))
        print(
            len(result["rows"]),
            "unique native histories;",
            sum(len(r["next_ids"]) for r in result["rows"]),
            "named coordinates",
        )
    else:
        import fcntl

        args.checkpoints.mkdir(parents=True, exist_ok=True)
        with (args.checkpoints / ".collect.lock").open("a") as lease:
            fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            data = collect(
                json.loads(args.plan.read_text()), args.snapshot, args.checkpoints
            )
            publish(args.output, b"".join(encode(row) for row in data))
        print(len(data), "native rows")


if __name__ == "__main__":
    main()
