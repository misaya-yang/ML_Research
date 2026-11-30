"""Freeze two full next-token laws per held-out WikiText-2 article, entirely offline."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import time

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


ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "results/local_runs/pro-a1-real"
OUT = ROOT / "results/pro_screen/a1_real"
WEIGHTS_REV = "607a30d783dfa663caf39e06633721c8d4cfcd7e"
DATA_REV = "b08601e04326c79dfdd32d625aee71d232d685c3"
WEIGHTS_SHA = "248dfc3911869ec493c76e65bf2fcf7f615828b0254c12b473182f0f81d3a707"
DATA_SHA = "5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91"
VALID_SHA = "204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c"
FILES = ("model.safetensors", "config.json", "tokenizer.json", "vocab.json", "merges.txt", "tokenizer_config.json")


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def article_examples(parquet, tokenizer, split, limit):
    rows = pq.read_table(parquet, columns=["text"]).column("text").to_pylist()
    documents = []
    heading = None
    for index, raw in enumerate(rows):
        text = raw.strip()
        if (text.startswith("= ") and not text.startswith("= =") and text.endswith(" =")
                and index > 0 and not rows[index - 1].strip()
                and index + 1 < len(rows) and not rows[index + 1].strip()):
            heading = (index, text[2:-2])
            continue
        if heading is None or not text or text.startswith("="):
            continue
        ids = tokenizer.encode(text, add_special_tokens=False, verbose=False)
        if len(ids) >= 33:
            docs_row, title = heading
            context = ids[:32]
            documents.append({
                "split": split, "title": title, "heading_row": docs_row,
                "paragraph_row": index, "observed_next_id": ids[32],
                "prefix_ids_sha256": hashlib.sha256(np.asarray(context, dtype="<i4").tobytes()).hexdigest(),
                "context": context,
            })
            heading = None
            if len(documents) == limit:
                break
    return documents


def freeze(model, documents, length):
    begin = time.perf_counter()
    laws = []
    with torch.inference_mode():
        for example in documents:
            inputs = torch.tensor([example["context"][-length:]], dtype=torch.long, device="cpu")
            logits = model(input_ids=inputs, use_cache=False).logits[0, -1, :]
            probabilities = torch.softmax(logits.double(), dim=-1).cpu().numpy()
            laws.append(probabilities)
    laws = np.stack(laws)
    if laws.shape != (64, 50257) or not np.all(np.isfinite(laws) & (laws > 0)):
        raise ValueError("Expected positive finite mass on every model token")
    if not np.allclose(laws.sum(axis=1), 1., atol=1e-12, rtol=0.):
        raise ValueError("Unexpected softmax normalization")
    return laws, time.perf_counter() - begin


def main():
    hub = Path(os.environ.get("HF_HUB_CACHE", Path.home() / ".cache/huggingface/hub"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=hub / "models--gpt2/snapshots" / WEIGHTS_REV)
    parser.add_argument("--data-dir", type=Path, default=hub / "datasets--wikitext/snapshots" / DATA_REV / "wikitext-2-raw-v1")
    args = parser.parse_args()
    begin = time.perf_counter()
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    files = {name: digest(args.model_dir / name) for name in FILES}
    test = args.data_dir / "test-00000-of-00001.parquet"
    validation = args.data_dir / "validation-00000-of-00001.parquet"
    if files["model.safetensors"] != WEIGHTS_SHA or digest(test) != DATA_SHA or digest(validation) != VALID_SHA:
        raise ValueError("Input hashes differ from the frozen model or WikiText evaluation splits")
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir, local_files_only=True)
    docs = article_examples(test, tokenizer, "test", None) + article_examples(validation, tokenizer, "validation", 4)
    if len(docs) != 64 or len({row["title"] for row in docs}) != 64:
        raise ValueError("Expected all 60 test articles and four distinct validation articles")
    for index, doc in enumerate(docs):
        doc["doc"] = index
    model = AutoModelForCausalLM.from_pretrained(args.model_dir, local_files_only=True, use_safetensors=True)
    model = model.to(device="cpu", dtype=torch.float32).eval().requires_grad_(False)
    p, p_time = freeze(model, docs, 32)
    q, q_time = freeze(model, docs, 8)
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    observed = np.asarray([d["observed_next_id"] for d in docs], dtype=np.int32)
    np.savez(CACHE / "distributions.npz", p=p, q=q, observed=observed)
    manifest_rows = [{k: v for k, v in item.items() if k != "context"} for item in docs]
    with (OUT / "documents.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=manifest_rows[0])
        writer.writeheader()
        writer.writerows(manifest_rows)
    receipt = {
        "checkpoint": "openai-community/gpt2", "model_revision": WEIGHTS_REV, "model_file_sha256": files,
        "dataset": "Salesforce/wikitext", "data_revision": DATA_REV, "config": "wikitext-2-raw-v1",
        "splits": {"test": 60, "validation_first_four": 4}, "parquet_file_sha256": {"test": DATA_SHA, "validation": VALID_SHA}, "documents": len(docs),
        "prompt_rule": "One prompt per article in file order. Strip outer whitespace. Take the first nonheading paragraph with at least 33 GPT-2 BPEs. Predict token 33 from tokens 1..32 (p) or 25..32 (q). No added BOS.",
        "temperature": 1., "vocabulary_size": len(tokenizer), "eos_id": tokenizer.eos_token_id,
        "forward_calls": {"p": len(docs), "q": len(docs)}, "batched_examples_per_forward": 1,
        "forward_seconds": {"p": p_time, "q": q_time}, "device": "cpu", "torch_threads": torch.get_num_threads(),
        "torch_interop_threads": torch.get_num_interop_threads(), "model_dtype": "float32", "softmax_dtype": "float64",
        "full_vocabulary": True, "numpy": np.__version__, "torch": str(torch.__version__), "transformers": transformers.__version__,
        "pyarrow": pyarrow.__version__, "python": platform.python_version(), "platform": platform.platform(),
        "distribution_archive_sha256": digest(CACHE / "distributions.npz"), "documents_csv_sha256": digest(OUT / "documents.csv"),
        "probabilities_array_sha256": {"p": hashlib.sha256(p.tobytes()).hexdigest(), "q": hashlib.sha256(q.tobytes()).hexdigest()},
        "source_minimum_probability": {"p": float(p.min()), "q": float(q.min())},
        "all_outputs_strictly_positive": True, "prepare_seconds_total": time.perf_counter() - begin,
    }
    (OUT / "frozen_inputs.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"documents": len(docs), "calls": receipt["forward_calls"], "seconds": receipt["forward_seconds"]}), flush=True)


if __name__ == "__main__":
    main()
