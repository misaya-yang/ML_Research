"""Audit operations on generated text and extracted answers in fixed pools."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
from statistics import median


def load(prefix, keep):
    records = {}
    digests = {}
    for kind, ext in (("labels", ".scored.jsonl"), ("text", ".jsonl")):
        path = prefix.parent / (prefix.name + ext)
        digest = hashlib.sha256()
        rows = {}
        with path.open("rb") as source:
            for line in source:
                digest.update(line)
                d = json.loads(line)
                if keep is not None and d["pid"] not in keep:
                    continue
                key = (d["pid"], d["sample_idx"])
                if key in rows:
                    raise ValueError("duplicate key")
                value = d["raw_output"] if kind == "text" else d["extracted_answer"]
                rows[key] = (value, d["n_tokens"], d["finish_reason"])
        records[kind] = rows
        digests[kind] = digest.hexdigest()
    assert records["labels"].keys() == records["text"].keys()
    all_ids = {pid for pid, _ in records["labels"]}
    assert len(all_ids) == 24 and len(records["labels"]) == 24 * 64
    assert set(records["labels"]) == {(pid, i) for pid in all_ids for i in range(64)}
    by_problem = defaultdict(Counter)
    for key, (label, n_tokens, reason) in records["labels"].items():
        raw, raw_tokens, raw_reason = records["text"][key]
        assert n_tokens == raw_tokens and reason == raw_reason
        if label:
            by_problem[key[0]][(label, raw)] += 1
    return by_problem, digests


def labels(text_counts):
    counts = Counter()
    for (label, _), v in text_counts.items():
        counts[label] += v
    return counts


def overlap(left, right):
    return {k: left[k] * right[k] for k in left.keys() & right.keys()}


def tv(a, b):
    sa, sb = sum(a.values()), sum(b.values())
    return (
        sum(abs(F(a.get(k, 0), sa) - F(b.get(k, 0), sb)) for k in a.keys() | b.keys())
        / 2
    )


def audit(mistral, qwen):
    m, h1 = load(mistral, None)
    q, h2 = load(qwen, set(m))
    assert m.keys() == q.keys()
    rows = []
    for pid in sorted(m):
        texts = m[pid]
        frequencies = labels(texts)
        distinct_by_label = Counter(k for k, _ in texts)
        self_answer = overlap(frequencies, frequencies)
        self_text = labels(overlap(texts, texts))
        cross_answer = overlap(frequencies, labels(q[pid]))
        cross_text = overlap(texts, q[pid])
        common_byte_strings = {s for _, s in texts} & {s for _, s in q[pid]}
        assert common_byte_strings == {s for _, s in cross_text}
        rows.append(
            {
                "pid": pid,
                "mistral_valid": sum(texts.values()),
                "qwen_valid": sum(q[pid].values()),
                "mistral_distinct_full_texts": len(texts),
                "mistral_distinct_answers": len(frequencies),
                "mistral_rows_in_multiple_text_answers": sum(
                    v for k, v in frequencies.items() if distinct_by_label[k] > 1
                ),
                "mistral_tv": str(tv(self_answer, self_text)),
                "cross_common_answers": len(cross_answer),
                "cross_common_full_texts": len(cross_text),
                "cross_answer_mass": str(
                    F(
                        sum(cross_answer.values()),
                        sum(texts.values()) * sum(q[pid].values()),
                    )
                ),
                "cross_full_text_mass": str(
                    F(
                        sum(cross_text.values()),
                        sum(texts.values()) * sum(q[pid].values()),
                    )
                ),
                "cross_both_defined_tv": str(tv(cross_answer, labels(cross_text)))
                if cross_text
                else None,
            }
        )
    tvs = [F(row["mistral_tv"]) for row in rows]
    summary = {
        "questions": len(rows),
        "cross_answer_nonempty": sum(bool(r["cross_common_answers"]) for r in rows),
        "cross_full_text_nonempty": sum(
            bool(r["cross_common_full_texts"]) for r in rows
        ),
        "mistral_nonzero_tv": sum(p > 0 for p in tvs),
        "median_tv": str(median(tvs)),
        "median_tv_display": float(median(tvs)),
        "mistral_valid": sum(r["mistral_valid"] for r in rows),
        "mistral_rows_in_multiple_text_answers": sum(
            r["mistral_rows_in_multiple_text_answers"] for r in rows
        ),
        "mistral_with_no_repeated_full_text": sum(
            r["mistral_distinct_full_texts"] == r["mistral_valid"] for r in rows
        ),
    }
    return {
        "mistral_sha256": h1,
        "qwen_sha256": h2,
        "summary": summary,
        "by_problem": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mistral_prefix", type=Path)
    parser.add_argument("qwen_prefix", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.mistral_prefix, args.qwen_prefix)
    with args.output.open("x") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps(result["summary"]))
