"""Trace exactly the six already-opened all-failing Astropy pools through the author archives."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from urllib.request import Request, urlopen


PROJECTS = Path(__file__).resolve().parents[2]
ROOT = PROJECTS / "ICML_2027"
RUNS = ROOT / "results/local_runs"
PIN = "592fab009250df780b068ea6523e3c5110c6e76a"
TRAJS = f"https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/{PIN}/evaluation/verified/20250126_codemonkeys/trajs"
IDS = [13033, 13398, 13977, 14182, 14365, 14369]


def digest(raw):
    return sha256(raw).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def old_frame():
    files = [RUNS / "shared-assumption-failures-20261202/screen.json",
             RUNS / "shared-assumption-root-20261202/pi_next_dev/official_scores.json",
             RUNS / "agent-prospective-cohort-20261202/official-score-receipt.json",
             PROJECTS / "selector_replay/seen-known.json"]
    rows = {r["instance_id"]: (r["distinct"], r["passing"], r["sha256"])
            for r in read_json(files[0])["rows"]}
    next_dev = read_json(files[1])["patch_to_results"]
    rows["astropy__astropy-14182"] = len(next_dev), sum(next_dev.values()), None
    for r in read_json(files[2])["cases"]:
        rows[r["case"]] = r["pool_size"], r["passing_count"], r["official_sha256"]
    assert set(rows) == set(read_json(files[3])) and len(rows) == 13
    zero = sorted(int(key.rsplit("-", 1)[1]) for key, (_, good, _) in rows.items() if good == 0)
    assert zero == IDS
    return rows, {f.name: digest(f.read_bytes()) for f in files}, next_dev


def acquire(cache, number, filename, url):
    dest = cache / str(number) / filename
    if not dest.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(Request(url, headers={"User-Agent": "Research-receipt"}), timeout=30) as response:
            raw = response.read()
        dest.write_bytes(raw)
    return dest.read_bytes()


def check_task(cache, number, old, next_dev):
    ident = f"astropy__astropy-{number}"
    sources = {}
    tables = []
    for name in ("06_sample_evaluation.json", "09_solution_ensemble.json"):
        url = f"{TRAJS}/{ident}/{name}"
        raw = acquire(cache, number, name, url)
        sources[name] = {"url": url, "sha256": digest(raw)}
        tables.append(json.loads(raw)["patch_to_results"])
    upstream, downstream = tables
    pool_size, passing, expected_hash = old[ident]
    assert len(downstream) == pool_size and sum(downstream.values()) == passing == 0
    assert all(type(v) is bool for v in downstream.values())
    if expected_hash is not None:
        assert expected_hash == sources["09_solution_ensemble.json"]["sha256"]
    else:
        assert downstream == next_dev
    statuses, failures, domains = {}, {}, {}
    for patch, assessment in upstream.items():
        key = digest(patch.encode())
        report = assessment["report"]
        status = assessment["resolved"]
        assert patch.strip() and type(status) is bool and report["resolved"] is status
        assert report["patch_exists"] and not report["patch_is_None"] and report["patch_successfully_applied"]
        recorded = report["tests_status"]
        good = {(role, test) for role, val in recorded.items() for test in val["success"]}
        bad = {(role, test) for role, val in recorded.items() for test in val["failure"]}
        assert not good & bad and good | bad
        assert status == (not any(role in ("FAIL_TO_PASS", "PASS_TO_PASS") for role, _ in bad))
        statuses[key] = status
        failures[key] = bad
        domains[key] = good | bad
    assert len(statuses) == len(upstream) and upstream
    # The per-test oracle comparison needs the identical recorded tests for every patch.
    assert len({frozenset(x) for x in domains.values()}) == 1
    overlap = sorted(digest(p.encode()) for p in upstream.keys() & downstream.keys())
    assert all(upstream[p]["resolved"] == downstream[p] for p in upstream.keys() & downstream.keys())
    shared_failed = sorted(set.intersection(*failures.values()))
    complementary = [list(pair) for pair in combinations(sorted(failures), 2)
                     if not failures[pair[0]] & failures[pair[1]]]
    profiles = {k: {"resolved": statuses[k], "failures_by_role": dict(sorted(Counter(g for g, _ in v).items()))}
                for k, v in sorted(failures.items())}
    return {"id": ident, "sources": sources, "upstream_distinct_applied_scored": len(upstream),
            "upstream_pass": sum(statuses.values()), "ensemble_distinct": len(downstream),
            "ensemble_pass": sum(downstream.values()), "exact_diff_sha256_in_both": overlap,
            "upstream_test_domain": len(next(iter(domains.values()))),
            "failed_on_every_upstream_patch": shared_failed,
            "upstream_pairs_covering_every_recorded_test": complementary,
            "upstream_profiles_by_patch_sha256": profiles}, failures


def focal_check(cache, failures, shared):
    ident = "astropy__astropy-13977"
    row_url = "https://datasets-server.huggingface.co/filter?" + urlencode({
        "dataset": "princeton-nlp/SWE-bench_Verified", "config": "default", "split": "test",
        "where": f"\"instance_id\" = '{ident}'", "length": 1})
    row_result = json.loads(acquire(cache, 13977, "benchmark-row.json", row_url))
    assert row_result["num_rows_total"] == len(row_result["rows"]) == 1
    row = row_result["rows"][0]["row"]
    assert row["instance_id"] == ident
    name = "astropy/units/tests/test_quantity_ufuncs.py"
    base_url = f"https://raw.githubusercontent.com/astropy/astropy/{row['base_commit']}/{name}"
    base = acquire(cache, 13977, "base-test.py", base_url)
    missing_class = "class TestUfuncReturnsNotImplemented:"
    assert missing_class.encode() not in base and ("+" + missing_class) in row["test_patch"].splitlines()
    key, = shared
    two = sorted(failures[key])
    assert len(two) == 2 and all(role == "PASS_TO_PASS" and "TestUfuncReturnsNotImplemented::" in test for role, test in two)
    return {"candidate_sha256": key, "its_failed_evaluations": two, "benchmark_row": row_url,
            "base_commit": row["base_commit"], "base_test_source": base_url,
            "base_file_sha256": digest(base), "author_test_patch_sha256": digest(row["test_patch"].encode()),
            "class_absent_at_base_and_added_by_author_test_patch": True,
            "inference": "The exact two failing assertions were unavailable in the issue-time checkout."}


def audit(cache):
    frame, frame_sha, next_dev = old_frame()
    tasks = []
    for num in IDS:
        task, fail = check_task(cache, num, frame, next_dev)
        if num == 13977:
            task["post_score_test_provenance"] = focal_check(cache, fail, task["exact_diff_sha256_in_both"])
        tasks.append(task)
    return {"archive_commit": PIN, "known_frame_sha256": frame_sha, "all_known_ids": len(frame),
            "known_all_wrong_ensembles": len(tasks),
            "upstream_pass_in_all_wrong_ensembles": sum(t["upstream_pass"] > 0 for t in tasks),
            "upstream_distinct_per_task_sum": sum(t["upstream_distinct_applied_scored"] for t in tasks),
            "ensemble_distinct_per_task_sum": sum(t["ensemble_distinct"] for t in tasks),
            "at_least_one_same_failed_test_in_every_upstream_patch": sum(bool(t["failed_on_every_upstream_patch"]) for t in tasks),
            "tasks": tasks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Optional pinned archive cache")
    parser.add_argument("--out", type=Path, help="Write only to a new file; default stdout")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="agent-pool-lineage-") as tmp:
        data = json.dumps(audit(args.cache or Path(tmp)), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        with args.out.open("x") as output:
            output.write(data)
    else:
        print(data, end="")
