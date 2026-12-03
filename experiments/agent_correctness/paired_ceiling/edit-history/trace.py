"""Read the already-opened CodeMonkeys runs; never execute a patch or call a model."""

import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pool-lineage"))
from audit import old_frame, TRAJS, PIN


def sha(raw):
    return sha256(raw).hexdigest()


def patch_id(patch):
    return sha(patch.encode())


def grades(table, allow_null=False):
    result = {}
    for patch, evaluation in table["patch_to_results"].items():
        if allow_null and patch == "null":
            assert evaluation["resolved"] is False and not evaluation["report"] and not evaluation["log_dir"]
            continue
        assert patch.startswith("diff --git ") and type(evaluation["resolved"]) is bool
        assert evaluation["report"]["resolved"] == evaluation["resolved"]
        assert evaluation["report"]["patch_successfully_applied"] and evaluation["report"]["tests_status"]
        result[patch] = evaluation["resolved"]
    return result


def selected(record):
    idx = record["selected_patch"]
    assert idx is None or (type(idx) is int and 0 <= idx < len(record["candidates"]))
    return record["candidates"][0 if idx is None else idx]


def transitions(pairs):
    counts = Counter((int(before), int(after)) for before, after in pairs)
    return {f"{before}_to_{after}": counts[before, after] for before in (0, 1) for after in (0, 1)}


def task(cache, ident, old, next_dev):
    files = {}
    def read(name):
        f = cache / ident / name
        if not f.is_file():
            f.parent.mkdir(parents=True, exist_ok=True)
            with urlopen(Request(f"{TRAJS}/{ident}/{name}", headers={"User-Agent": "research-trace-audit"}),
                         timeout=45) as response:
                data = response.read()
            f.write_bytes(data)
        raw = f.read_bytes()
        files[name] = sha(raw)
        return json.loads(raw)

    ends = grades(read("06_sample_evaluation.json"))
    earlier_raw = read("06_sample_evaluation_intermediate_edits.json")
    earlier = grades(earlier_raw, allow_null=True)
    assert ends.keys() <= earlier.keys() and all(v == earlier[k] for k, v in ends.items())
    small = read("08_selection_state_machine/0.json")
    direct = read("07_model_selection/0.json")
    broad = read("10_selection_state_machine_with_ensembled_solutions/0.json")
    ensemble = read("09_solution_ensemble.json")["patch_to_results"]
    size, successes, expected = old[ident]
    assert len(ensemble) == size and sum(ensemble.values()) == successes
    if expected:
        assert files["09_solution_ensemble.json"] == expected
    else:
        assert ensemble == next_dev

    end_panel = read("05_generated_test_execution.json")
    vote_pairs = sorted(zip(end_panel["patch_data"], end_panel["test_outputs_per_edit"], strict=True),
                        key=lambda pair: (-sum(t["exit_code"] == 0 for t in pair[1]), len(pair[0]["patch"])))
    voted, seen = [], set()
    for row, _ in vote_pairs:
        if row["patch"] not in seen:
            voted.append(row)
            seen.add(row["patch"])
    assert seen == ends.keys() and voted[:3] == small["candidates"] == direct["candidates"]
    assert [q["patch"] for q in broad["candidates"]] == sorted(ensemble, key=len)
    own = selected(small)
    original, actual = own["patch"], selected(broad)["patch"]
    assert original in ensemble and ensemble[original] == ends[original]

    # Each matrix is an archive evaluation at an attempt limit. Compare candidates
    # against their *own* tester at that checkpoint, keyed by sample index.
    # Equal hashes of the whole test slate are not assumed across attempts.
    rounds = read("05_generated_test_execution_intermediate_edits.json")["generated_test_executions"]
    assert rounds[-1]["patch_data"] == end_panel["patch_data"]
    final = {s["sample_index"]: s["patch"] for s in end_panel["patch_data"]}
    roster = [s["sample_index"] for s in end_panel["test_data"]]
    assert sorted(roster) == list(range(10)) and set(final) <= set(roster)
    history = {i: [] for i in roster}
    for at, round_ in enumerate(rounds, 1):
        testers = {q["sample_index"]: j for j, q in enumerate(round_["test_data"])}
        assert len(testers) == len(round_["test_data"]) and set(testers) == set(roster)
        patch_ids = [q["sample_index"] for q in round_["patch_data"]]
        assert len(set(patch_ids)) == len(patch_ids)
        for q, outcomes in zip(round_["patch_data"], round_["test_outputs_per_edit"], strict=True):
            i = q["sample_index"]
            assert q["patch"] in earlier and len(outcomes) == len(testers)
            o = outcomes[testers[i]]
            history[i].append((at, q["patch"], o["exit_code"] == 0 and not o["timed_out"]))
    assert {p for seq in history.values() for _, p, _ in seq} == earlier.keys()
    sample_results = []
    for idx in roster:
        tail = final.get(idx)
        seq = history[idx]
        hits = [p for _, p, passed in seq if passed]
        first = hits[0] if hits else tail
        last = hits[-1] if hits else tail
        score = lambda p: earlier[p] if p is not None else False
        grading = {k: score(v) for k, v in (("final", tail), ("first_self_pass", first), ("last_self_pass", last))}
        sample_results.append({"sample": idx, "unsubmitted_final": tail is None,
                               "tested_pass_observed": bool(hits), "any_graded_correct": any(earlier[p] for _,p,_ in seq),
                               "grade": grading,
                               "chosen_patch": {k: patch_id(v) if v is not None else None for k,v in (
                                   ("final", tail), ("first_self_pass", first), ("last_self_pass", last))}})
    chosen = next(row for row in sample_results if row["sample"] == own["sample_index"])
    assert chosen["grade"]["final"] == ends[original]
    task_scores = {"any_intermediate": any(earlier.values()), "any_final": any(ends.values()),
                   "any_shortlisted": any(ends[x["patch"]] for x in small["candidates"]),
                   "upstream_vote_rank_1": ends[voted[0]["patch"]],
                   "direct_selection_07": ends[selected(direct)["patch"]],
                   "incumbent_08": ends[original], "expanded_oracle": any(ensemble.values()),
                   "expanded_shortest": ensemble[broad["candidates"][0]["patch"]], "expanded_actual_10": ensemble[actual],
                   "incumbent_sample_first_self_pass": chosen["grade"]["first_self_pass"],
                   "incumbent_sample_last_self_pass": chosen["grade"]["last_self_pass"]}
    return {"id": ident, "files_at_fixed_revision": files, "intermediate_distinct": len(earlier),
            "intermediate_good": sum(earlier.values()), "null_placeholder": "null" in earlier_raw["patch_to_results"],
            "final_distinct": len(ends), "final_good": sum(ends.values()), "shortlisted": len(small["candidates"]),
            "shortlisted_good": sum(ends[r["patch"]] for r in small["candidates"]),
            "expanded_distinct": len(ensemble), "expanded_good": sum(ensemble.values()),
            "intermediate_only_correct": sorted(patch_id(k) for k in earlier.keys() - ends.keys() if earlier[k]),
            "incumbent_sha256": patch_id(original), "ensemble_submission_sha256": patch_id(actual),
            "same_final_choice": original == actual, "attempt_limits": len(rounds),
            "incumbent_sample_index": own["sample_index"],
            "incumbent_index_in_expanded": next(i for i,r in enumerate(broad["candidates"]) if r["patch"] == original),
            "selected_expanded_index": broad["selected_patch"] if broad["selected_patch"] is not None else 0,
            "task_scores": task_scores, "sample_results": sample_results}


def main(cache):
    old, hashes, next_dev = old_frame()
    tasks = [task(cache, ident, old, next_dev) for ident in sorted(old)]
    samples = [x for t in tasks for x in t["sample_results"]]
    score = {k: sum(t["task_scores"][k] for t in tasks) for k in tasks[0]["task_scores"]}
    wrong = [t for t in tasks if not t["task_scores"]["expanded_oracle"]]
    can_repair = [t for t in tasks if not t["task_scores"]["incumbent_08"] and t["expanded_good"]]
    can_harm = [t for t in tasks if t["task_scores"]["incumbent_08"] and t["expanded_good"] < t["expanded_distinct"]]
    pairs = {k: transitions((x["grade"]["final"], x["grade"][k]) for x in samples)
             for k in ("first_self_pass", "last_self_pass")}
    return {"archive_commit": PIN, "case_url_template": TRAJS + "/{id}/{file}",
            "old_frame_sha256": hashes, "task_count": len(tasks), "editing_samples": len(samples),
            "distinct_patches_per_task_sum": {k:sum(x[k] for x in tasks) for k in (
                "intermediate_distinct","intermediate_good","final_distinct","final_good","expanded_distinct","expanded_good")},
            "all_wrong_final_ensemble": {"tasks": len(wrong), "scored_intermediate_diffs": sum(t["intermediate_distinct"] for t in wrong),
                                         "correct_intermediate_diffs": sum(t["intermediate_good"] for t in wrong)},
            "task_correct_counts":score,
            "incumbent_to_ensemble":transitions((t["task_scores"]["incumbent_08"],t["task_scores"]["expanded_actual_10"]) for t in tasks),
            "incumbent_or_shortest_oracle":sum(t["task_scores"]["incumbent_08"] or t["task_scores"]["expanded_shortest"] for t in tasks),
            "uniform_expected_correct_tasks": {pool: str(sum(Fraction(t[numerator], t[denominator]) for t in tasks))
                for pool, numerator, denominator in (("original_shortlist","shortlisted_good","shortlisted"),
                                                     ("expanded_pool","expanded_good","expanded_distinct"))},
            "mixed_shortlists": sum(0 < t["shortlisted_good"] < t["shortlisted"] for t in tasks),
            "mixed_expanded_pools": sum(0 < t["expanded_good"] < t["expanded_distinct"] for t in tasks),
            "recoverable_relative_to_incumbent": [t["id"] for t in can_repair],
            "breakable_relative_to_incumbent": [t["id"] for t in can_harm],
            "sample_correct_counts":{k:sum(x["grade"][k] for x in samples) for k in samples[0]["grade"]},
            "samples_ever_correct":sum(x["any_graded_correct"] for x in samples),
            "sample_transitions_vs_final":pairs,"tasks":tasks}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path)
    p.add_argument("--out", type=Path, help="New output file. Defaults to stdout.")
    args = p.parse_args()
    with TemporaryDirectory(prefix="codemonkeys-edit-reading-") as tmp:
        result = main(args.cache or Path(tmp))
    data = json.dumps(result, indent=2) + "\n"
    if args.out:
        with args.out.open("x") as f:
            f.write(data)
    else:
        print(data, end="")
