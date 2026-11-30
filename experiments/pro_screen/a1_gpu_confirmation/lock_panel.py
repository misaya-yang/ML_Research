"""Lock fresh WikiText article prefixes before model inference."""

import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.pro_screen.a1_real.prepare import DATA_REV, WEIGHTS_REV, article_examples, digest
from experiments.pro_screen.a1_cross.prepare import QWEN_REV, id_hash
from transformers import AutoTokenizer

OUT = ROOT / "results/pro_screen/a1_gpu_confirmation"
OLD = ROOT / "results/pro_screen/a1_cross"
CONFIG = Path(__file__).with_name("protocol.json")


def title_key(title):
    return " ".join(unicodedata.normalize("NFC", title).casefold().split())


def frozen_bytes():
    receipt = json.loads((OLD / "frozen_inputs.json").read_text())
    vocab = OLD / "vocabulary.tsv.gz"
    assert digest(vocab) == receipt["vocabulary_tsv_gz_sha256"]
    raw = [[None] * receipt["per_source"][s]["output_head_rows"] for s in ("p", "q")]
    with gzip.open(vocab, "rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["label_kind"] != "bytes":
                continue
            value = bytes.fromhex(row["bytes_hex"])
            for values, col in zip(raw, ("gpt2_ids", "qwen_ids")):
                for idx in filter(None, row[col].split(",")):
                    values[int(idx)] = value
    return raw


def prompt(row, tokens, raw):
    original = row["context"]
    keep = len(original)
    while keep:
        data = b"".join(raw[0][i] for i in original[:keep])
        try:
            text = data.decode("utf8")
            break
        except UnicodeDecodeError:
            keep -= 1
    if not keep:
        raise ValueError("Empty UTF-8 prefix")
    text = unicodedata.normalize("NFC", text)
    data = text.encode()
    ids = [tok.encode(text, add_special_tokens=False) for tok in tokens]
    for seq, keys in zip(ids, raw):
        if b"".join(keys[x] for x in seq) != data:
            raise ValueError("Native tokenization failed the common-byte check")
    return {"split": row["split"], "title": row["title"], "heading_row": row["heading_row"],
            "paragraph_row": row["paragraph_row"], "common_prefix": text,
            "prefix_sha256": hashlib.sha256(data).hexdigest(), "retreat": len(original) - keep,
            "p_ids": ids[0], "q_ids": ids[1]}


def main():
    protocol = json.loads(CONFIG.read_text())
    hub = Path(os.environ.get("HF_HUB_CACHE", Path.home() / ".cache/huggingface/hub"))
    data = hub / "datasets--wikitext/snapshots" / DATA_REV / "wikitext-2-raw-v1"
    paths = [hub / "models--gpt2/snapshots" / WEIGHTS_REV,
             hub / "models--Qwen--Qwen2.5-Math-1.5B/snapshots" / QWEN_REV]
    tokens = [AutoTokenizer.from_pretrained(path, local_files_only=True, use_fast=True) for path in paths]
    raw = frozen_bytes()
    candidates = {}
    for split, expected in protocol["parquet_sha256"].items():
        parquet = data / f"{split}-00000-of-00001.parquet"
        if digest(parquet) != expected:
            raise ValueError(f"Data revision mismatch in {split}")
        candidates[split] = [prompt(r, tokens, raw) for r in article_examples(parquet, tokens[0], split, None)]
    by_pos = {(r["split"], r["paragraph_row"]): r for group in candidates.values() for r in group}
    bridge = []
    with (OLD / "documents.csv").open() as stream:
        for original in csv.DictReader(stream):
            row = by_pos[original["split"], int(original["paragraph_row"])]
            assert row["title"] == original["title"] and row["prefix_sha256"] == original["common_utf8_sha256"]
            assert id_hash(row["p_ids"]) == original["gpt2_input_ids_sha256"]
            assert id_hash(row["q_ids"]) == original["qwen_input_ids_sha256"]
            bridge.append(row)
    assert len(bridge) == 64
    names = {title_key(r["title"]) for r in bridge}
    prefixes = {r["prefix_sha256"] for r in bridge}
    assert len(names) == len(prefixes) == len(bridge)

    def select(rows):
        selected = []
        for r in rows:
            key = title_key(r["title"])
            if key not in names and r["prefix_sha256"] not in prefixes:
                selected.append(r)
                names.add(key)
                prefixes.add(r["prefix_sha256"])
        return selected

    val = select(candidates["validation"])
    ordered = sorted(candidates["train"], key=lambda r: (
        hashlib.sha256(("a1-independent-native-v1|" + title_key(r["title"])).encode()).hexdigest(), r["heading_row"]))
    train_eligible = select(ordered)
    train = train_eligible[:256]
    assert val and len(train) == 256
    cohorts = {"bridge": bridge, "unseen_validation": val, "unseen_train256": train}
    docs = [dict(panel=name, **r) for name, rows in cohorts.items() for r in rows]
    for i, r in enumerate(docs):
        r["doc"] = i
    content = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in docs).encode()
    lock = {"protocol_sha256": digest(CONFIG), "documents_sha256": hashlib.sha256(content).hexdigest(),
            "source_manifest_sha256": digest(OLD / "documents.csv"), "selection_script_sha256": digest(__file__),
            "eligible_article_counts_before_any_exclusions": {s: len(rows) for s, rows in candidates.items()},
            "eligible_train_after_disjointness": len(train_eligible),
            "panel_counts": {s: len(rows) for s, rows in cohorts.items()},
            "utf8_retreat_counts": {s: sum(r["retreat"] > 0 for r in rows) for s, rows in cohorts.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / "documents.jsonl"
    previous = OUT / "panel_lock.json"
    if previous.exists():
        old = json.loads(previous.read_text())
        assert digest(dest) == lock["documents_sha256"] and all(old[k] == v for k, v in lock.items())
    else:
        dest.write_bytes(content)
        lock["locked_utc"] = datetime.now(timezone.utc).isoformat()
        previous.write_text(json.dumps(lock, indent=2) + "\n")
    print(json.dumps(lock, ensure_ascii=False))


if __name__ == "__main__":
    main()
