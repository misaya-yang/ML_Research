"""Reconcile public aggregate definitions. No endpoint contains a benchmark outcome list."""

import argparse
import ast
from fractions import Fraction
import hashlib
import html
from itertools import combinations
import json
from math import comb
from pathlib import Path
import re
from urllib.request import Request, urlopen

from scope_example import inspect
from witnesses import anonymous_panel, extend_to_wide_oracle


CODE_REV = "7c35e1a79f4ebe40f94e5d0052f4daa7681412a5"
ARCHIVE_REV = "592fab009250df780b068ea6523e3c5110c6e76a"
BASE = f"https://raw.githubusercontent.com/ScalingIntelligence/codemonkeys/{CODE_REV}/"
TABLE_CODE = {
    "instructions": "README.md",
    "tables.py": "codemonkeys/figures/tables.py",
    "plots.py": "codemonkeys/figures/plots.py",
    "construction": "codemonkeys/stages/selection_state_machine_with_ensembled_solutions.py",
    "correctness": "codemonkeys/trajectory_data/correctness.py",
    "leaderboard_solutions.py": "codemonkeys/utils/leaderboard_solutions.py",
}
URLS = {name: BASE + path for name, path in TABLE_CODE.items()}
URLS.update({
    "paper": "https://arxiv.org/html/2501.14723v1",
    "paper_v2": "https://arxiv.org/html/2501.14723v2",
    "pr": "https://api.github.com/repos/SWE-bench/experiments/pulls/171",
})
MEMBERS = ("Blackbox AI Agent", "CodeStory", "Learn-by-interact", "devlo")


def get_sources(cache):
    sources = {}
    for name, url in URLS.items():
        if cache:
            sources[name] = (cache / name).read_text()
        else:
            request = Request(url, headers={"User-Agent": "published-candidate-scope-audit"})
            with urlopen(request, timeout=25) as response:
                sources[name] = response.read().decode()
    return sources


def table_scores(document):
    # The table ID and its two-column layout are shared by both arXiv versions.
    table = re.search(r'<table\b[^>]*\bid="S2\.T2\.1"[^>]*>(.*?)</table>', document, re.S)[1]
    scores = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
        name, score = [html.unescape(re.sub("<[^>]+>", "", cell)).strip() for cell in cells]
        if name != "Method":
            scores[name] = score
    return scores


def audit(cache):
    source = get_sources(cache)
    table = table_scores(source["paper"])
    assert table == table_scores(source["paper_v2"])
    for name in ("paper", "paper_v2"):
        prose = html.unescape(re.sub("<[^>]+>", "", source[name]))
        assert re.search(r"randomly selecting from this ensemble yields a score of\s*60.9%", prose)

    pr = json.loads(source["pr"])
    assert pr["head"]["sha"] == ARCHIVE_REV
    assert pr["head"]["repo"]["full_name"] == "Naqu6/swe-bench-experiments"
    assert "Resolved 287 instances (57.4%)" in pr["body"]
    obs_path = Path(__file__).resolve().parents[1] / "edit-history" / "receipt.json"
    known_bytes = obs_path.read_bytes()
    assert hashlib.sha256(known_bytes).hexdigest() == "28f36cbc3edbeb77cc1ea05a511ef07c5a5c2884dbea949d9d0a0f580003fce8"
    known = json.loads(known_bytes)
    assert known["archive_commit"] == ARCHIVE_REV
    known_tasks = known["tasks"]
    assert len(known_tasks) == len({t["id"] for t in known_tasks}) == 13
    assert sorted((t["expanded_good"], t["expanded_distinct"]) for t in known_tasks) == (
        [(0, 4)] * 3 + [(0, 5)] * 3 + [(1, 5), (2, 5), (4, 5)] + [(5, 5)] * 4
    )
    known_counts = known["task_correct_counts"]
    known_uniform = sum(Fraction(t["expanded_good"], t["expanded_distinct"]) for t in known_tasks)

    wide_names = next(ast.literal_eval(node.value) for node in ast.parse(source["tables.py"]).body
                      if isinstance(node, ast.Assign)
                      and any(getattr(t, "id", None) == "LEADERBOARD_SUBMISSIONS" for t in node.targets))
    actual_names = re.search(r"--list leaderboard_names ([a-z_ ]+) list--", source["instructions"])[1].split()
    assert len(actual_names) == 4 and set(actual_names) < set(wide_names)
    assert "if get_coverage_for_problem(config.get_trajectory_store(problem))" in source["tables.py"]
    assert "or any(solution.is_correct for solution in solutions[problem.instance_id])" in source["tables.py"]
    assert "get_leaderboard_solutions(LEADERBOARD_SUBMISSIONS)" in source["tables.py"]
    coverage = source["plots.py"].split("def get_coverage_for_problem", 1)[1].split("\ndef ", 1)[0]
    assert "load_sample_evaluation()" in coverage and "patch_to_results.values()" in coverage
    assert "selection_sm_state_data.get_selected_patch(): selection_machine_correct(" in source["construction"]
    assert 'if not patch or len(patch.split("\\n")) == 1:' in source["construction"]
    assert "trajectory_store.load_ensembled_solutions()" in source["correctness"]
    runs = next(ast.literal_eval(node.value) for node in ast.parse(source["leaderboard_solutions.py"]).body
                if isinstance(node, ast.Assign)
                and any(getattr(t, "id", None) == "NAME_TO_URL" for t in node.targets))
    extra_names = sorted(set(wide_names) - set(actual_names))
    example = inspect(known, {name: runs[name] for name in extra_names}, cache)
    known_wide_only = len(example["verified_wide_only_tasks"])

    def count(name):
        numerator = 500 * Fraction(table[name]) / 100
        assert numerator.denominator == 1
        return int(numerator)

    wide = count("Barrel of Monkeys (Oracle Selection)")
    incumbent = count("CodeMonkeys")
    native = count("CodeMonkeys (Oracle Selection)")
    selected = count("Barrel of Monkeys")
    external = [count(name) for name in MEMBERS]
    inc_rest = incumbent - known_counts["incumbent_08"]
    sel_rest = selected - known_counts["expanded_actual_10"]
    min_oracle = sel_rest + known_counts["expanded_oracle"]
    max_errors = wide - known_wide_only - known_counts["expanded_oracle"] - sel_rest
    assert (inc_rest, sel_rest, min_oracle, max_errors) == (282, 327, 334, 69)

    # The three mixed old rows have respectively 0, 2 and 4 correct external
    # sources. All four homogeneous positive rows contain five distinct patches.
    # The counterexamples allow every assignment of the two unspecified sources.
    assert sorted((t["expanded_good"], t["task_scores"]["incumbent_08"])
                  for t in known_tasks if 0 < t["expanded_good"] < t["expanded_distinct"]) == [
                      (1, True), (2, False), (4, False)]
    witnesses = {}
    for lucky in combinations(range(4), 2):
        residual = [n - 5 - (index in lucky) for index, n in enumerate(external)]
        for high in (False, True):
            panel = anonymous_panel(high, residual, known_wide_only)
            extras = 0 if high else wide - known_wide_only - min_oracle - (native - incumbent)
            assert extend_to_wide_oracle(panel, high, native - incumbent, extras, known_wide_only) == wide
            assert Fraction(panel["uniform_distinct_expected_count"]) + known_uniform == Fraction(1522, 5)
            label = "upper" if high else "lower"
            if label in witnesses:
                assert witnesses[label] == panel
            witnesses[label] = panel

    # Sample visibility only, using archived selection errors under the uniform
    # design. No draw or inference call is made.
    p_max = 1 - Fraction(comb(487 - max_errors, 40), comb(487, 40))
    return {
        "source_code_revision": CODE_REV,
        "archive_head_verified_in_pr171": ARCHIVE_REV,
        "known_13_receipt_sha256": hashlib.sha256(known_bytes).hexdigest(),
        "paper_versions_checked": ["2501.14723v1", "2501.14723v2"],
        "table2_reported_percent": table,
        "wide_oracle_external_names_in_code": wide_names,
        "terminal_pool_external_names_in_instructions": actual_names,
        "published_404_reproduced_from_all_500_rows": False,
        "known_wide_only_example": example,
        "full_panel": {
            "incumbent": incumbent, "native_generation_oracle": native,
            "historical_selection": selected, "best_single_source": max(external),
            "net_gain_over_incumbent": selected - incumbent,
            "net_gain_over_best_single_source": selected - max(external),
            "reported_oracle_count": wide,
            "actual_pool_oracle_bounds_if_reported_wide_union_matches": [min_oracle, wide - known_wide_only],
        },
        "remaining_487_conditional_on_common_run_and_wide_union": {
            "incumbent_correct": inc_rest, "historical_selection_correct": sel_rest,
            "net_gain": sel_rest - inc_rest,
            "actual_pool_oracle": [sel_rest, sel_rest + max_errors],
            "historical_errors_with_correct_candidate": [0, max_errors],
            "historical_errors_recoverable_by_return_to_incumbent": [0, max_errors],
            "minimum_mixed_pools": sel_rest - inc_rest,
            "probability_to_see_at_least_one_historical_recoverable_error_if_sample_size_40":
                [0, float(p_max)],
        },
        "anonymous_synthetic_extremes_on_487": witnesses,
        "countermodel_uniform_distinct_expected_correct_on_500": "1522/5",
        "model_or_new_task_inferences": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="read cached source documents and six-task evidence")
    print(json.dumps(audit(parser.parse_args().cache), ensure_ascii=False, indent=2, sort_keys=True))
