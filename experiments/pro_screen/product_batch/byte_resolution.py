"""Test how much cross-token disagreement persists at a common one-byte horizon."""

import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
FROZEN = ROOT / "results/pro_screen/a1_cross"
CACHE = ROOT / "results/local_runs/pro-a1-cross"
OUT = ROOT / "results/pro_screen/byte_resolution"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    manifest = json.loads((FROZEN / "frozen_inputs.json").read_text())
    vocab = FROZEN / "vocabulary.tsv.gz"
    laws = CACHE / "distributions.npz"
    assert sha(vocab) == manifest["vocabulary_tsv_gz_sha256"]
    assert sha(laws) == manifest["archive_sha256"]
    with gzip.open(vocab, "rt") as stream:
        vocab_rows = list(csv.DictReader(stream, delimiter="\t"))
    first_byte = []
    next_private = 256
    for index, row in enumerate(vocab_rows):
        assert int(row["union_id"]) == index
        if row["label_kind"] == "bytes":
            first_byte.append(bytes.fromhex(row["bytes_hex"])[0])
        else:
            first_byte.append(next_private)
            next_private += 1
    order = np.argsort(first_byte, kind="stable")
    labels = np.asarray(first_byte)[order]
    boundaries = np.r_[0, np.flatnonzero(np.diff(labels)) + 1, len(labels)]
    assert len(boundaries) == next_private + 1

    def project(row):
        # Sum the model's binary64 weights with one final rounding per new label.
        sorted_values = row[order]
        grouped = np.array([math.fsum(sorted_values[a:b]) for a, b in zip(boundaries[:-1], boundaries[1:])])
        assert abs(math.fsum(grouped) - math.fsum(row)) <= 4e-16
        return grouped

    with (FROZEN / "documents.csv").open() as stream:
        docs = list(csv.DictReader(stream))
    projected_p, projected_q, rows = [], [], []
    with np.load(laws) as opened:
        p, q = opened["p"], opened["q"]
    for doc, left, right in zip(docs, p, q, strict=True):
        a, b = project(left), project(right)
        projected_p.append(a)
        projected_q.append(b)
        native = left * right
        native_overlap = float(np.sum(native))
        byte_product = a * b
        byte_overlap = float(np.sum(byte_product))
        assert byte_overlap + 1e-15 >= native_overlap
        pushed_target = project(native / native_overlap)
        retargeted = byte_product / byte_overlap
        rows.append({"doc": doc["doc"], "title": doc["title"], "native_Z": native_overlap,
                     "byte_Z": byte_overlap, "native_pair_mean": 2 / native_overlap,
                     "byte_pair_mean": 2 / byte_overlap,
                     "tv_projected_target_vs_byte_product": np.abs(pushed_target - retargeted).sum() / 2,
                     "native_target_first_byte_space": pushed_target[32], "byte_target_first_byte_space": retargeted[32]})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "resolution_by_document.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    np.savez(CACHE / "first_byte_distributions.npz", p=projected_p, q=projected_q)
    print(json.dumps({"mean_native_pair_calls": np.mean([row["native_pair_mean"] for row in rows]),
                      "mean_first_byte_pair_calls": np.mean([row["byte_pair_mean"] for row in rows]),
                      "median_target_tv": np.median([row["tv_projected_target_vs_byte_product"] for row in rows]),
                      "union_labels": next_private, "documents": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
