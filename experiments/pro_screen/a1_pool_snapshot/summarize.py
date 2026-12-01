"""Verify the original A1 1.5B receipts and export answer-free aggregates."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import statistics

SPECS = {"math500": (500, 64), "aime60": (60, 256)}


def read_rows(path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def digest(path):
    with path.open("rb") as handle:
        h = sha256()
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def index(path):
    out = {}
    for row in read_rows(path):
        key = (row["pid"], row["sample_idx"])
        if key in out:
            raise ValueError(f"Duplicate key in {path}: {key}")
        out[key] = {k: row[k] for k in row if k != "raw_output"}
    return out


def collect(folder, name, specs):
    problems, draws = specs
    files = {
        "raw": folder / f"{name}.jsonl",
        "scored": folder / f"{name}.scored.jsonl",
        "original_summary": folder / f"{name}.summary.json",
    }
    scored, raw = index(files["scored"]), index(files["raw"])
    assert raw.keys() == scored.keys(), f"{name}: raw/scored key mismatch"
    by_problem = defaultdict(list)
    for key, row in scored.items():
        assert row["correct"] in (0, 1)
        assert all(row[k] == raw[key][k] for k in ("n_tokens", "finish_reason"))
        assert row["extracted_answer"] is not None or not row["correct"]
        by_problem[key[0]].append(row)
    assert len(by_problem) == problems
    table = []
    for pid, rows in sorted(by_problem.items()):
        assert {r["sample_idx"] for r in rows} == set(range(draws)), (name, pid)
        boxed = [r["extracted_answer"] for r in rows if r["extracted_answer"] is not None]
        counts = Counter(boxed)
        table.append({
            "dataset": name, "problem_id": pid, "n": draws,
            "correct": sum(r["correct"] for r in rows),
            "no_boxed": draws - len(boxed),
            "length_capped": sum(r["finish_reason"] == "length" for r in rows),
            "token_sum": sum(r["n_tokens"] for r in rows),
            "top_boxed_count": max(counts.values(), default=0),
            "distinct_boxed_strings": len(counts),
        })
    n = len(scored)
    correct = sum(x["correct"] for x in table)
    no_boxed = sum(x["no_boxed"] for x in table)
    capped = sum(x["length_capped"] for x in table)
    mean_tokens = sum(x["token_sum"] for x in table) / n
    pmax = [x["top_boxed_count"] / draws for x in table]
    stored = json.loads(files["original_summary"].read_text())
    assert stored["per_problem"] == {
        a["problem_id"]: {k: a[k] for k in ("n", "correct", "no_boxed")} for a in table
    }
    checks = {"rows": n, "problems_touched": problems, "mean_acc": round(100 * correct / n, 2),
              "no_boxed": no_boxed, "truncated_at_max_tokens": capped,
              "truncated_pct": round(100 * capped / n, 2), "mean_tokens": round(mean_tokens, 1)}
    assert all(stored[k] == v for k, v in checks.items()), (name, checks)
    return table, {
        **checks,
        "samples_per_problem": draws,
        "correct_samples": correct,
        "problems_with_any_correct": sum(x["correct"] > 0 for x in table),
        "problems_with_no_correct": sum(x["correct"] == 0 for x in table),
        "top_boxed_mass_mean": statistics.mean(pmax),
        "top_boxed_mass_median": statistics.median(pmax),
        "problems_with_top_boxed_mass_gt_0p7": sum(10*x["top_boxed_count"] > 7*draws for x in table),
        "local_artifacts": {k: {"name": p.name, "size_bytes": p.stat().st_size, "sha256": digest(p)}
                            for k, p in files.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(exist_ok=True, parents=True)
    table, totals = [], {}
    for name, specs in SPECS.items():
        rows, totals[name] = collect(args.pool_dir, name, specs)
        table.extend(rows)
    with (args.output_dir / "per_problem.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    (args.output_dir / "summary.json").write_text(json.dumps({
        "schema_version": 1, "model": "Qwen2.5-1.5B-Instruct",
        "top_boxed_mass_definition": "Most frequent exact extracted boxed string count / all draws; null is not an answer. No normalization or correctness merging.",
        "datasets": totals,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
