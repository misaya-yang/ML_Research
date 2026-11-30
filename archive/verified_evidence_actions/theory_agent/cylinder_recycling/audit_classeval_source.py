"""Verify the pinned ClassEval archive shape and generation code without scoring code.

With no arguments, fetch the two official public files. To use an existing download,
provide --bank and --pipeline. Emits a byte-reproducible normalized receipt to stdout.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

REVISION = "eaeac44d0d5dcd8a95feec50726d66fedc73a98f"
BASE = "https://raw.githubusercontent.com/FudanSELab/ClassEval/" + REVISION + "/"
BANK = "output/model_output_v1.0.0/deepseek-coder-6.7b-instruct_method_C_t0.2.json"
PIPELINE = "generation/inference_pipeline.py"
EXPECTED_BANK = "56912c8c86c157fb2036c702615dba100491041d6b5971f80e428596d4afab88"
EXPECTED_PIPELINE = "5323b022f4b384616c3ca19b5649bb033caa82dba221a2cd30357fc7193a9781"


def read_and_check(path, local_path, expected):
    if local_path is None:
        with urlopen(BASE + path, timeout=45) as result:
            content = result.read()
    else:
        content = local_path.read_bytes()
    actual = sha256(content).hexdigest()
    if actual != expected:
        raise ValueError(f"Hash mismatch for {path}. Got {actual}")
    return content


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank", type=Path)
    parser.add_argument("--pipeline", type=Path)
    args = parser.parse_args()

    raw = read_and_check(BANK, args.bank, EXPECTED_BANK)
    source = read_and_check(PIPELINE, args.pipeline, EXPECTED_PIPELINE)
    data = json.loads(raw)
    sizes = Counter()
    for item in data:
        width = len(item["methods_info"])
        sizes[width] += 1
        assert len(item["predict"]) == len(item["raw_output"]) == 5
        for row in item["raw_output"]:
            assert len(row) == width and all(isinstance(x, str) for x in row)
    assert len({item["task_id"] for item in data}) == len(data) == 100
    assert sum(width * count for width, count in sizes.items()) == 410
    source_text = source.decode("utf-8")
    assert 'outputs = self.tokenizer.decode(outputs[0], skip_special_tokens = True)' in source_text
    fields = sorted(set.union(*(set(item) for item in data)))
    receipt = {
        "repository": "FudanSELab/ClassEval",
        "revision": REVISION,
        "bank_path": BANK,
        "bank_sha256": EXPECTED_BANK,
        "bank_bytes": len(raw),
        "pipeline_path": PIPELINE,
        "pipeline_sha256": EXPECTED_PIPELINE,
        "pipeline_bytes": len(source),
        "classes": len(data),
        "methods": sum(width * count for width, count in sizes.items()),
        "raw_output_strings": sum(len(rep) for item in data for rep in item["raw_output"]),
        "replicates_per_task": 5,
        "width_histogram": dict(sorted(sizes.items())),
        "all_top_level_field_names": fields,
        "tests_or_reference_solutions_scored": False,
        "fresh_model_calls": 0,
        "method_prompt": "Fixed shell and other method signatures, plus requested method description. No previous generated method body.",
        "archived_deepseek_text": "Full generated tensor decoded with skip_special_tokens, including prompt and continuation. Token IDs and actual billed generation costs were not archived.",
    }
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
