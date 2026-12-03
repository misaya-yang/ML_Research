"""Score the frozen five-column panel, including label-independent vote tie-breaks."""

from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import combinations
import json
from math import comb
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
OLD = HERE.parents[3]/"results/local_runs/shared-assumption-failures-20261202/astropy_13453"
NAMES = tuple("01234")
TESTS = tuple(range(10))


def decide(scores, correct, lengths):
    top = sorted((name for name in NAMES if scores[name] == max(scores.values())),
                 key=lambda name: (lengths[name], int(name)))
    return {"scores": [str(scores[name]) for name in NAMES], "highest": top, "submit": top[0],
            "correct": correct[top[0]], "highest_tie_random_correct": str(Fraction(sum(correct[n] for n in top), len(top)))}


def with_sums(panel, cols, correct, lengths):
    return decide({name: sum(panel[name][j] for j in cols) for name in NAMES}, correct, lengths)


def summarize_ballots(ballots):
    count = len(ballots)
    tops = Counter(",".join(b["highest"]) for b in ballots)
    selections = Counter(b["submit"] for b in ballots)
    random_total = sum(Fraction(b["highest_tie_random_correct"]) for b in ballots)
    return {"allocations": count, "correct_submissions": sum(b["correct"] for b in ballots),
            "submissions": dict(selections), "highest_sets": dict(tops),
            "mean_highest_tie_random_correct": str(random_total / count)}


def warning_count(stderr):
    return len(re.findall(r"(?:^|: )FutureWarning: ", stderr, re.M))


def designated_cells(output, key):
    table = ET.fromstring(output).find(".//table")
    columns = [x.text for x in table.findall("./thead/tr/th")]
    index = columns.index(key)
    return [row.findall("td")[index].text for row in table.findall("./tr")]


def finite_risk(panel, warning, correct, lengths, warning_difference_rate):
    # Compare an exact distribution over score differences of all five candidates
    # to the closed form, including ties. These are draws from the observed panel.
    examples = {}
    for weight in (Fraction(1, 2), Fraction(1), Fraction(2)):
        for alpha in (Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1)):
            step = Counter()
            for arm, chance in (("callable", 1-alpha), ("string", alpha)):
                if not chance:
                    continue
                for j in TESTS:
                    v = [panel[arm][n][j] - weight * warning[arm][n][j] for n in NAMES]
                    step[tuple(x-v[0] for x in v)] += chance/10
            dist = {tuple(0 for _ in NAMES): Fraction(1)}
            for reps in range(1, 11):
                nxt = Counter()
                for scores, p in dist.items():
                    for increment, q in step.items():
                        nxt[tuple(x+y for x, y in zip(scores, increment))] += p*q
                dist = nxt
                if reps not in (1, 3, 10):
                    continue
                empirical = sum(p for scores, p in dist.items()
                                if decide(dict(zip(NAMES, scores)), correct, lengths)["correct"])
                pp, pm = Fraction(9, 10)*alpha, warning_difference_rate*(1-alpha)
                pz = 1-pp-pm
                closed = sum(comb(reps, i)*comb(reps-i, j)*pp**i*pm**j*pz**(reps-i-j)
                             for i in range(reps+1) for j in range(reps-i+1) if i >= weight*j)
                assert empirical == closed
                if weight == 1:
                    examples.setdefault(str(alpha), {})[str(reps)] = str(closed)
    return examples


def behavior_and_warnings(src):
    warning = {a: {n: [warning_count(r["stderr"]) for r in src[n][a]] for n in NAMES}
               for a in ("callable", "string")}
    binary_margin = []
    warning_margin = []
    for j in TESTS:
        binary_margin.append(int(src["0"]["string"][j]["exit"] == 0) - int(src["1"]["string"][j]["exit"] == 0))
        warning_margin.append(warning["callable"]["0"][j] - warning["callable"]["1"][j])
    assert binary_margin == [int(j != 4) for j in TESTS]
    assert warning_margin == [int(j != 2) for j in TESTS]
    assert warning["callable"]["0"] == warning["callable"]["2"] == warning["callable"]["4"]
    assert warning["callable"]["1"] == warning["callable"]["3"]
    assert not any(x for row in warning["string"].values() for x in row)
    returned = []
    contracts = {}
    for j in TESTS:
        signatures = set()
        for name in NAMES:
            calls = src[name]["callable"][j]["calls"]
            signatures.add(tuple((c["writer"], c.get("exception"), c["output"]) for c in calls))
        returned.append(len(signatures))
    for name in ("base", *NAMES):
        both_return_same = []
        anchored = []
        for j in TESTS:
            html = {}
            for arm in ("callable", "string"):
                row = [c for c in src[name][arm][j]["calls"] if c["writer"].split(".")[-1] == "html"]
                assert len(row) == 1
                html[arm] = row[0]
            same = (not any(c.get("exception") for c in html.values())
                    and html["callable"]["output"] == html["string"]["output"])
            both_return_same.append(same)
            # The only formatted column in the test fixture is a. Its independent
            # scalar rendering was recorded before the writer ran.
            anchored.append(same and designated_cells(html["callable"]["output"], "a")
                            == html["callable"]["equal_format_values"])
        contracts[name] = {"same_successful_html": sum(both_return_same), "also_formats_the_target_column": sum(anchored)}
    return {"future_warning_counts": warning, "distinct_old_returned_writer_sequences": returned,
            "two_representation_contracts_out_of_ten": contracts,
            "string_good_minus_low_warning_wrong_pass_margin": binary_margin,
            "callable_extra_warnings_on_good": warning_margin}


def score(path):
    raw = json.loads(gzip.decompress(path.read_bytes()))
    labels = json.loads((OLD/"ensemble_labels.json").read_bytes())["patch_to_results"]
    by_sha = {hashlib.sha256(p.encode()).hexdigest(): v for p, v in labels.items()}
    correct = {name: by_sha[raw["candidate_sha256"][name]] for name in NAMES}
    lengths = raw["candidate_chars"]
    history = json.loads((OLD/"ensemble_selector.json").read_bytes())
    assert list(correct.values()) == [True, False, False, False, True]
    assert all(raw["matched_archived_exit_vectors"].values())
    src = raw["observations"]
    panels = {}
    aligned_csv_pairs = []
    identical_values = set()
    for arm in ("callable", "string"):
        panels[arm] = {name: [int(r["exit"] == 0) for r in src[name][arm]] for name in NAMES}
        for name in ("base", *NAMES):
            for run in src[name][arm]:
                assert run["templates"] == ["{:.2e}"]
                expected_type = "function" if arm == "callable" else "str"
                for call in run["calls"]:
                    assert call["types"] == [expected_type]
                    identical_values.add(tuple(call["equal_format_values"]))
    for name in ("base", *NAMES):
        for j in TESTS:
            a, b = ([x for x in src[name][arm][j]["calls"] if x["writer"].split(".")[-1] == "csv"]
                    for arm in ("callable", "string"))
            if a and b:
                assert [x["output"] for x in a] == [x["output"] for x in b]
                aligned_csv_pairs.append((name, j))

    originals, strings = panels["callable"], panels["string"]
    native = raw["native_05_exit"]
    groups = defaultdict(list)
    for j in TESTS:
        groups[tuple(row[j] == 0 for row in native)].append(j)
    eligible = [j for j in TESTS if any(row[j] == 0 for row in native) and raw["archived_anchors"]["base"][j] != 0]
    votes = {}
    for arm, panel in panels.items():
        grouped = {name: sum(Fraction(sum(panel[name][j] for j in indices), len(indices))
                             for indices in groups.values()) for name in NAMES}
        votes[arm] = {"ten": with_sums(panel, TESTS, correct, lengths),
                      "native_fingerprint_equal_weight": decide(grouped, correct, lengths),
                      "native_witnessed_columns_only": with_sums(panel, eligible, correct, lengths)}
    mixed, paired = [], []
    for chosen in combinations(TESTS, 5):
        with_strings = set(chosen)
        mixed_scores = {name: sum(strings[name][j] if j in with_strings else originals[name][j] for j in TESTS)
                        for name in NAMES}
        paired_scores = {name: sum(strings[name][j] + originals[name][j] for j in chosen) for name in NAMES}
        mixed.append(decide(mixed_scores, correct, lengths))
        paired.append(decide(paired_scores, correct, lengths))
    signatures = {}
    for arm, panel in panels.items():
        by_response = defaultdict(list)
        for name in NAMES:
            by_response["".join(map(str, panel[name]))].append(name)
        signatures[arm] = dict(by_response)
    observed = behavior_and_warnings(src)
    warning_counts = observed["future_warning_counts"]
    warning_present = {arm: {n: [int(x > 0) for x in values] for n, values in table.items()}
                       for arm, table in warning_counts.items()}
    return {
        "task": "astropy__astropy-13453", "candidate_order": list(NAMES), "official_correct": correct,
        "candidate_characters": lengths, "same_input_anchors": raw["matched_archived_exit_vectors"],
        "old_round_exit_vectors_in_candidate_order": [[r["exit_code"] for r in row] for row in history["edited_codebase_outputs"]],
        "historical_submission": history["selected_patch"], "shortest_submission": min(NAMES, key=lengths.__getitem__),
        "unconditional_uniform_selection": str(Fraction(sum(correct.values()), len(correct))),
        "native_column_classes": list(groups.values()), "native_witnessed_columns": eligible,
        "exit_vectors": {arm: {name: [r["exit"] for r in src[name][arm]] for name in NAMES} for arm in panels},
        "binary_response_equivalence": signatures, "fresh_votes": votes,
        "all_balanced_assignments": summarize_ballots(mixed), "all_five_script_pairs": summarize_ballots(paired),
        "same_formatted_scalar_values": [list(v) for v in sorted(identical_values)],
        "matched_csv_write_pairs_when_both_arms_reached_csv": len(aligned_csv_pairs),
        "runtime": src["base"]["callable"][0]["versions"], "python": src["base"]["callable"][0]["python"],
        "observations_by_api_form": observed,
        "exact_resampling_shortest_tie_lambda_one_by_alpha_and_rounds": {
            "each_emission": finite_risk(panels, warning_counts, correct, lengths, Fraction(9, 10)),
            "presence_per_script": finite_risk(panels, warning_present, correct, lengths, Fraction(4, 10)),
        },
    }


if __name__ == "__main__":
    print(json.dumps(score(Path(sys.argv[1])), indent=2, sort_keys=True))
