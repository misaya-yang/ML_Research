"""Recover only the forward cached tail rows used to center a common completion."""

import argparse
import gzip
import json
from pathlib import Path

from extract_rows import extract, np
from extract_reverse_top32 import inputs, encode


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    here = Path(__file__).resolve().parent
    archive, old, docs, vocab, _, _, _, lock, _ = inputs(a.root, here / "rows.jsonl.gz")
    path = (
        a.root
        / "results/local_runs/duet-partial-identification-goal-20261202/panel.json"
    )
    panel = json.loads(path.read_text())["panels"]["gpt2_native"]["rows"]
    word = {int(r["qwen"]): r["raw"].hex() for r in vocab if r["qwen"]}
    candidates = sorted(
        [(-float(width), r["doc"], u) for r in panel for u, width in r["margin_top32"]]
    )
    chosen = [
        {
            "global_rank": i + 1,
            "doc": doc,
            "target_native_id": u,
            "bytes_hex": word[u],
            "five_percent_margin_width": -neg,
        }
        for i, (neg, doc, u) in enumerate(candidates)
        if i >= 192
    ]
    with np.load(archive, allow_pickle=False) as f:
        rows = extract(
            "gpt2",
            "qwen",
            vocab,
            {"qwen": f["q"], "gpt2": f["p"]},
            docs,
            chosen,
            lock,
            old,
        )
    # These are hypothetical shared successor rows. Only their attainable
    # positive contribution can help; all other histories may use a private token.
    retained = [r for r in rows if r["margin_max"] > 0]
    with (
        a.out.open("xb") as raw,
        gzip.GzipFile(filename="", fileobj=raw, mtime=0, mode="wb") as dest,
    ):
        for row in retained:
            dest.write(encode(row))
    print(len(rows), len(retained), sum(r["margin_max"] for r in retained) / 64)


if __name__ == "__main__":
    main()
