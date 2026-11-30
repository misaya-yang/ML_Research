"""Freeze two next-token distributions on a common byte-string vocabulary offline."""

import csv
import gzip
import hashlib
import io
import json
import math
import os
from collections import Counter
from pathlib import Path
import platform
import sys
import time
import unicodedata

for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[variable] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import numpy as np
import pyarrow
import pyarrow.parquet as pq
import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
from transformers.models.gpt2.tokenization_gpt2 import bytes_to_unicode

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.pro_screen.a1_real.prepare import DATA_REV, DATA_SHA, VALID_SHA, WEIGHTS_REV, WEIGHTS_SHA, FILES, digest

OUT = ROOT / "results/pro_screen/a1_cross"
CACHE = ROOT / "results/local_runs/pro-a1-cross"
PROTOCOL = Path(__file__).with_name("protocol.json")
QWEN_REV = "4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2"
QWEN_SHA = "f7aa8d665ab44d3b461bed742fe93cdcedc15d2e31e50dc372c126e6f720857b"


def id_hash(ids):
    return hashlib.sha256(np.asarray(ids, dtype="<i4").tobytes()).hexdigest()


def utf8_valid(raw):
    try:
        raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return False
    return True


def native_labels(directory, source, tokenizer):
    spec = json.loads((directory / "tokenizer.json").read_text())
    if type(tokenizer.backend_tokenizer.model).__name__ != "BPE" or spec["decoder"]["type"] != "ByteLevel":
        raise ValueError("Expected an ordinary BPE vocabulary and ByteLevel decoder")
    reverse = {ch: value for value, ch in bytes_to_unicode().items()}
    vocab = {idx: token for token, idx in spec["model"]["vocab"].items()}
    added = {item["id"]: item for item in spec["added_tokens"]}
    special = set(tokenizer.all_special_ids) | {idx for idx, item in added.items() if item["special"]}
    size = json.loads((directory / "config.json").read_text())["vocab_size"]
    if any(idx < 0 or idx >= size for idx in vocab.keys() | added.keys() | special):
        raise ValueError("Tokenizer IDs outside the frozen output head")
    keys, counts = [], Counter()
    for idx in range(size):
        if idx in special:
            kind, value = "special", (source, "special", idx)
        elif idx in vocab:
            kind, value = "bpe", bytes(reverse[ch] for ch in vocab[idx])
        elif idx in added:
            kind, value = "added_literal", added[idx]["content"].encode("utf-8")
        else:
            kind, value = "unallocated", (source, "unallocated", idx)
        if value == b"":
            kind, value = "empty", (source, "empty", idx)
        keys.append(value)
        counts[kind] += 1

    # The backend's lossy text decoder is an independent check only. All keys
    # above retain the original bytes, including invalid UTF-8 continuations.
    regular = [idx for idx, key in enumerate(keys) if isinstance(key, bytes)]
    for offset in range(0, len(regular), 2048):
        chunk = regular[offset:offset + 2048]
        rendered = tokenizer.backend_tokenizer.decode_batch([[idx] for idx in chunk], skip_special_tokens=False)
        if any(text != keys[idx].decode("utf-8", errors="replace") for idx, text in zip(chunk, rendered)):
            raise ValueError("Raw-byte map disagrees with the tokenizer's own singleton decoding")
    counts["invalid_utf8_ordinary_ids"] = sum(not utf8_valid(keys[idx]) for idx in regular)
    return keys, dict(counts)


def make_labels(source_keys):
    labels = list(dict.fromkeys(key for keys in source_keys for key in keys))
    union_ids = {key: idx for idx, key in enumerate(labels)}
    maps = [np.array([union_ids[key] for key in keys], dtype=np.int32) for keys in source_keys]
    memberships = [np.zeros(len(labels), dtype=bool) for _ in maps]
    for active, ids in zip(memberships, maps):
        active[ids] = True
    shared = memberships[0] & memberships[1]
    if any(not isinstance(labels[idx], bytes) for idx in np.flatnonzero(shared)):
        raise ValueError("A private token is shared across models")
    for value in range(256):
        if not shared[union_ids[bytes([value])]]:
            raise ValueError("Missing a common single-byte label")
    return labels, maps, shared


def write_vocabulary(labels, maps):
    local_ids = []
    for ids in maps:
        reverse = [[] for _ in labels]
        for token, key in enumerate(ids):
            reverse[key].append(str(token))
        local_ids.append(reverse)
    with (OUT / "vocabulary.tsv.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as archive:
            with io.TextIOWrapper(archive, encoding="utf-8", newline="") as text:
                writer = csv.writer(text, delimiter="\t", lineterminator="\n")
                writer.writerow(["union_id", "label_kind", "bytes_hex", "gpt2_ids", "qwen_ids"])
                for idx, key in enumerate(labels):
                    kind = "bytes" if isinstance(key, bytes) else f"{key[0]}_{key[1]}"
                    writer.writerow([idx, kind, key.hex() if isinstance(key, bytes) else "",
                                     ",".join(local_ids[0][idx]), ",".join(local_ids[1][idx])])


def reconstruct(keys, ids):
    return b"".join(keys[idx] for idx in ids)


def common_contexts(source_csv, data_dir, tokenizers, source_keys):
    paragraphs = {}
    for split, expected in (("test", DATA_SHA), ("validation", VALID_SHA)):
        path = data_dir / f"{split}-00000-of-00001.parquet"
        if digest(path) != expected:
            raise ValueError(f"Wrong {split} data")
        paragraphs[split] = pq.read_table(path, columns=["text"]).column("text").to_pylist()
    with source_csv.open() as handle:
        rows = list(csv.DictReader(handle))
    if Counter(row["split"] for row in rows) != {"test": 60, "validation": 4}:
        raise ValueError("Wrong split or article counts")
    seqs = [[], []]
    documents = []
    for idx, row in enumerate(rows):
        paragraph = paragraphs[row["split"]][int(row["paragraph_row"])].strip()
        original = tokenizers[0].encode(paragraph, add_special_tokens=False, verbose=False)
        nominal = original[:32]
        if int(row["doc"]) != idx or id_hash(nominal) != row["prefix_ids_sha256"] or original[32] != int(row["observed_next_id"]):
            raise ValueError(f"Different source document or context at row {idx}")
        count = len(nominal)
        raw = reconstruct(source_keys[0], nominal)
        while count > 0 and not utf8_valid(raw):
            count -= 1
            raw = reconstruct(source_keys[0], nominal[:count])
        if not raw or not paragraph.encode("utf-8").startswith(raw):
            raise ValueError("GPT-2 byte sequence did not reconstruct the source prefix")
        original_text = raw.decode("utf-8")
        common = unicodedata.normalize("NFC", original_text)
        data = common.encode("utf-8")
        for j, tokenizer in enumerate(tokenizers):
            ids = tokenizer.encode(common, add_special_tokens=False)
            if reconstruct(source_keys[j], ids) != data:
                raise ValueError(f"Model {j} did not see the common prompt on document {idx}")
            seqs[j].append(ids)
        documents.append({
            "doc": idx, "split": row["split"], "title": row["title"], "heading_row": row["heading_row"],
            "paragraph_row": row["paragraph_row"], "common_prefix": common, "common_utf8_sha256": hashlib.sha256(data).hexdigest(),
            "gpt2_nominal32_ids_sha256": row["prefix_ids_sha256"], "gpt2_complete_ids_used": count,
            "nfc_changed": int(common != original_text), "gpt2_retokenized": int(seqs[0][-1] != nominal[:count]),
            "gpt2_input_ids_sha256": id_hash(seqs[0][-1]), "qwen_input_ids_sha256": id_hash(seqs[1][-1]),
            "gpt2_input_tokens": len(seqs[0][-1]), "qwen_input_tokens": len(seqs[1][-1]),
        })
    return seqs, documents


def freeze(directory, dtype, sequences, mapping, union_size):
    model = AutoModelForCausalLM.from_pretrained(directory, local_files_only=True, use_safetensors=True, dtype=dtype)
    model = model.to(device="cpu").eval().requires_grad_(False)
    if {param.dtype for param in model.parameters()} != {dtype} or next(model.parameters()).device.type != "cpu":
        raise ValueError("Unexpected model dtype or device")
    result = np.zeros((len(sequences), union_size), dtype=np.float64)
    timer = time.perf_counter()
    mass_errors, native_sum_errors, aligned_sum_errors, minima = [], [], [], []
    native_hash = hashlib.sha256()
    with torch.inference_mode():
        for i, ids in enumerate(sequences):
            inputs = torch.tensor([ids], dtype=torch.long, device="cpu")
            logits = model(input_ids=inputs, use_cache=False, logits_to_keep=1).logits[0, -1].double().cpu().numpy()
            # Accurately sum the complete 151,936-way exponential denominator.
            # Reordering IDs for the union can otherwise make reduction error
            # indistinguishable from dropped mass on concentrated distributions.
            weights = np.exp(logits - logits.max())
            probabilities = weights / math.fsum(weights)
            if len(probabilities) != len(mapping) or not np.all(np.isfinite(probabilities) & (probabilities > 0)):
                raise ValueError("A model output row has invalid weight")
            native_hash.update(probabilities.tobytes())
            result[i] = np.bincount(mapping, weights=probabilities, minlength=union_size)
            native_sum, aligned_sum = probabilities.sum(), result[i].sum()
            native_sum_errors.append(abs(native_sum - 1.))
            aligned_sum_errors.append(abs(aligned_sum - 1.))
            mass_errors.append(abs(native_sum - aligned_sum))
            minima.append(probabilities.min())
            if (i + 1) % 16 == 0:
                print(f"{directory.parents[1].name}: {i + 1}/{len(sequences)}", flush=True)
    if max(max(native_sum_errors), max(aligned_sum_errors), max(mass_errors)) > 2e-14:
        raise ValueError(f"Unexpected native, aligned or conservation error: {max(native_sum_errors)}, {max(aligned_sum_errors)}, {max(mass_errors)}")
    return result, {
        "native_weights_sha256": native_hash.hexdigest(), "union_weights_sha256": hashlib.sha256(result.tobytes()).hexdigest(),
        "native_minimum_probability": float(min(minima)), "max_abs_native_row_sum_minus_one": float(max(native_sum_errors)),
        "max_abs_union_row_sum_minus_one": float(max(aligned_sum_errors)),
        "max_native_vs_union_row_sum_difference": float(max(mass_errors)), "forward_seconds": time.perf_counter() - timer,
        "calls": len(sequences), "examples_per_call": 1, "dtype": str(dtype), "parameters": sum(param.numel() for param in model.parameters()),
    }


def main():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    start = time.perf_counter()
    hub = Path(os.environ.get("HF_HUB_CACHE", Path.home() / ".cache/huggingface/hub"))
    directories = [hub / "models--gpt2/snapshots" / WEIGHTS_REV, hub / "models--Qwen--Qwen2.5-Math-1.5B/snapshots" / QWEN_REV]
    data_dir = hub / "datasets--wikitext/snapshots" / DATA_REV / "wikitext-2-raw-v1"
    source_csv = ROOT / "results/pro_screen/a1_real/documents.csv"
    protocol = json.loads(PROTOCOL.read_text())
    if digest(source_csv) != protocol["source_documents_sha256"]:
        raise ValueError("Source document manifest hash changed")
    file_hashes = [{name: digest(path / name) for name in FILES} for path in directories]
    if [files["model.safetensors"] for files in file_hashes] != [WEIGHTS_SHA, QWEN_SHA]:
        raise ValueError("Snapshot weights differ from the lock")
    tokenizers = [AutoTokenizer.from_pretrained(path, local_files_only=True, use_fast=True) for path in directories]
    source_keys, counts = zip(*(native_labels(path, name, tok) for path, name, tok in zip(directories, ("gpt2", "qwen"), tokenizers)))
    labels, maps, shared = make_labels(source_keys)
    seqs, documents = common_contexts(source_csv, data_dir, tokenizers, source_keys)
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    write_vocabulary(labels, maps)
    with (OUT / "documents.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=documents[0])
        writer.writeheader()
        writer.writerows(documents)
    p, p_info = freeze(directories[0], torch.float32, seqs[0], maps[0], len(labels))
    q, q_info = freeze(directories[1], torch.bfloat16, seqs[1], maps[1], len(labels))
    if np.any(((p > 0) & (q > 0)) != shared[None, :]):
        raise ValueError("Positive common support differs from the matched byte-string vocabulary")
    path = CACHE / "distributions.npz"
    np.savez(path, p=p, q=q, gpt2_ids_to_union=maps[0], qwen_ids_to_union=maps[1])
    per_source = {}
    for j, (name, array, info) in enumerate((("p", p, p_info), ("q", q, q_info))):
        private = np.unique([maps[j][k] for k, key in enumerate(source_keys[j]) if not isinstance(key, bytes)])
        info.update({
            "source": protocol["sources"][name], "file_sha256": file_hashes[j], "output_head_rows": len(maps[j]),
            "label_counts": counts[j], "distinct_union_ids_in_source": len(np.unique(maps[j])),
            "source_only_mass_doc_range": [float(z) for z in (array[:, ~shared].sum(1).min(), array[:, ~shared].sum(1).max())],
            "source_private_markers_mass_doc_range": [float(z) for z in (array[:, private].sum(1).min(), array[:, private].sum(1).max())],
        })
        per_source[name] = info
    receipt = {
        "protocol_sha256": digest(PROTOCOL), "prepare_sha256": digest(__file__),
        "dataset": "Salesforce/wikitext", "dataset_revision": DATA_REV, "data_config": "wikitext-2-raw-v1",
        "parquet_sha256": {"test": DATA_SHA, "validation": VALID_SHA}, "source_documents_sha256": digest(source_csv),
        "documents": len(documents), "split_counts": dict(Counter(d["split"] for d in documents)),
        "source_specific_token_count_ranges": {s: [min(map(len, ids)), max(map(len, ids))] for s, ids in zip(("p", "q"), seqs)},
        "utf8_boundary_retreat_documents": [d["doc"] for d in documents if d["gpt2_complete_ids_used"] < 32],
        "nfc_changed_documents": [d["doc"] for d in documents if d["nfc_changed"]],
        "gpt2_retokenized_documents": [d["doc"] for d in documents if d["gpt2_retokenized"]],
        "union_size": len(labels), "shared_ordinary_byte_strings": int(shared.sum()),
        "shared_ordinary_invalid_utf8": sum(bool(yes) and not utf8_valid(key) for key, yes in zip(labels, shared)),
        "common_single_byte_labels": 256, "temperature": 1, "device": "cpu", "torch_threads": torch.get_num_threads(),
        "torch_interop_threads": torch.get_num_interop_threads(), "dtype_softmax_and_distribution": "float64",
        "per_source": per_source, "distribution_shape": list(p.shape), "archive_sha256": digest(path),
        "documents_sha256": digest(OUT / "documents.csv"), "vocabulary_tsv_gz_sha256": digest(OUT / "vocabulary.tsv.gz"),
        "python": platform.python_version(), "torch": str(torch.__version__), "numpy": np.__version__,
        "transformers": transformers.__version__, "pyarrow": pyarrow.__version__, "hardware": platform.platform(),
        "prepare_seconds": time.perf_counter() - start,
    }
    (OUT / "frozen_inputs.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"{p.shape}, shared byte strings {shared.sum()}, archive {receipt['archive_sha256']}", flush=True)


if __name__ == "__main__":
    main()
