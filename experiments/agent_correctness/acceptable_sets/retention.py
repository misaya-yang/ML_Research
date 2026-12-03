"""Retrospective on four already-scored patch pools. No model or hidden test runner."""

import argparse
import ast
from decimal import Decimal
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
MAIN = HERE.parent / "ICML_2027"
COHORT = MAIN / "results/local_runs/agent-prospective-cohort-20261202"
FOCAL = "astropy__astropy-14508"


def load(path):
    return json.loads(path.read_text())


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def card_patterns(base):
    """Load only the eight frozen regex definitions needed for a value field."""
    card = next(n for n in ast.parse(base.read_text()).body if isinstance(n, ast.ClassDef) and n.name == "Card")
    names = {"_digits_FSC", "_digits_NFSC", "_numr_FSC", "_numr_NFSC",
             "_strg", "_comm_field", "_value_FSC_RE", "_value_NFSC_RE"}
    definitions = [n for n in card.body if isinstance(n, ast.Assign)
                   and isinstance(n.targets[0], ast.Name) and n.targets[0].id in names]
    assert len(definitions) == len(names)
    rules = {"re": re, "__builtins__": {}}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), str(base), "exec"), rules)
    return rules["_value_FSC_RE"], rules["_value_NFSC_RE"]


def score_archived_cards(patterns, log, probe):
    """Read actual 80-column images from the second archived probe."""
    strict_rule, permissive_rule = patterns
    issue = "HIERARCH ESO IFM CL RADIUS"
    example = next(ast.literal_eval(n) for n in ast.walk(ast.parse(probe.read_text()))
                   if isinstance(n, ast.Tuple) and len(n.elts) == 3
                   and isinstance(n.elts[0], ast.Constant) and n.elts[0].value == issue)
    sections = re.split(r"^## (Original|[A-E]) \(exit_code=(\d+), timed_out=False\)\s*$",
                        log.read_text(), flags=re.M)
    observations = {}
    for name, status, body in zip(sections[1::3], sections[2::3], sections[3::3]):
        images = [ast.literal_eval(line[len("Card image: "):]) for line in body.splitlines()
                  if line.startswith("Card image: ")]
        assert images and all(len(line) == 80 for line in images)
        issue_card = next(line for line in images if line.startswith(issue))
        token, comment = issue_card.split("=", 1)[1].split("/", 1)
        report_ok = (token.strip(), comment.strip()) == (str(example[1]), example[2])
        field = next(line for line in images if line.startswith("TEST2 ")).split("=", 1)[1]
        strict = strict_rule.match(field)
        loose = permissive_rule.match(field)
        observations[name] = {"round2_exit": int(status), "reported_example_matches": report_ok,
                              "TEST2_token": field.split("/", 1)[0].strip(),
                              "strict_numeric": bool(strict and strict.group("numr")),
                              "permissive_numeric": bool(loose and loose.group("numr"))}
    assert set(observations) == set("ABCDE") | {"Original"}
    return observations


def metrics(labels, correct, retained, k):
    total = comb(len(labels), k)
    available = retained_correct = F(0)
    submitted_correct = F(0)
    for subpool in combinations(sorted(labels), k):
        subpool = set(subpool)
        remaining = retained & subpool
        choices = remaining or subpool
        available += bool(subpool & correct)
        retained_correct += bool(remaining & correct)
        submitted_correct += F(len(choices & correct), len(choices))
    available /= total
    retained_correct /= total
    submitted_correct /= total
    n, n_good, n_keep, kept_good = len(labels), len(correct), len(retained), len(retained & correct)
    no_kept = F(comb(n - n_keep, k), total)
    predicted = ((1 - no_kept) * F(kept_good, n_keep) if n_keep else 0)
    predicted += no_kept * F(n_good - kept_good, n - n_keep) if n_keep < n else 0
    assert available == 1 - F(comb(n - n_good, k), total)
    assert retained_correct == 1 - F(comb(n - kept_good, k), total)
    assert submitted_correct == predicted
    return {"k": k, "subpools": total, "oracle_before": str(available),
            "oracle_after": str(retained_correct), "oracle_lost": str(available - retained_correct),
            "uniform_retained_else_uniform_subpool_success": str(submitted_correct)}


def run():
    witness = COHORT / "witness-choices.lock.json"
    supplement = COHORT / "witness-supplement.lock.json"
    scored = COHORT / "official-score-receipt.json"
    replay = HERE.parent / "ICML_2027-agent-selector-ready-20261202/replay.scores.json"
    narrow = HERE / "CASE14508.receipt.json"
    reader = COHORT / FOCAL / "reader"
    base = reader / "base/astropy/io/fits/card.py"
    log = reader / "probes/round-2-outputs.txt"
    probe = reader / "probes/round-2.py"
    sources = [witness, supplement, scored, replay, narrow, base, log, probe]
    official = load(scored)
    narrow_log = load(narrow)
    original = load(witness)["cases"]
    extra = load(supplement)
    replayed = load(replay)["cases"]
    patterns = card_patterns(base)
    token_evidence = score_archived_cards(patterns, log, probe)
    strict = {a for a in "ABCDE" if token_evidence[a]["strict_numeric"]
              and token_evidence[a]["reported_example_matches"]}
    assert strict == set(narrow_log["evidence_only_strict_TEST2_with_report_issue_control"])
    assert hash_file(log) == narrow_log["input_material"]["round_2_outputs_sha256"]
    # This input and candidate outputs were locked before the official scores.
    # The augmented endpoint and the comparison below were defined after scoring.
    extreme = set()
    for a, detail in original[FOCAL]["outcomes"].items():
        token = detail["runtime_rows"][0]["observed"][1]
        assert token == narrow_log["candidate_observations"][a]["old_probe_1e_17"]
        match = patterns[0].match(token) if isinstance(token, str) else None
        if match and match.group("numr") and Decimal(token.replace("D", "E")) == Decimal("1e-17"):
            extreme.add(a)
    output = []
    retained_counts = {"original": [0, 0], "archived_grammar": [0, 0]}
    for case in official["cases"]:
        key = case["case"]
        grades = case["patch_to_grade_by_alias"]
        assert grades == replayed[key]["grades"]
        labels = set(grades)
        correct = {a for a, passes in grades.items() if passes}
        old = set(original[key]["survivors"])
        if key == extra["case"]:
            assert extra["disposition"] == "keep"
            old.add(extra["candidate"])
        new = strict if key == FOCAL else old
        variants = {}
        for name, keep in (("original", old), ("archived_grammar", new)):
            assert keep <= labels
            retained_counts[name][0] += len(keep & correct)
            retained_counts[name][1] += len(keep - correct)
            variants[name] = {"survivors": sorted(keep), "subpool_results": [
                metrics(labels, correct, keep, k) for k in range(1, len(labels) + 1)]}
        item = {"case": key, "official_good": sorted(correct), "filters": variants,
                "actual_full_pool_scores": case["scores"]}
        if key == FOCAL:
            augmented = correct & extreme
            item["secondary_target_sensitivity"] = {
                "target": "Official pass AND archived 1e-17 probe emits a valid faithful FITS number",
                "status": "post-score chosen endpoint, same original candidates, decisions and fallback",
                "good": sorted(augmented),
                "subpool_results": {name: [metrics(labels, augmented, keep, k)
                                             for k in range(1, len(labels) + 1)]
                                    for name, keep in (("original", old), ("archived_grammar", new))}}
        output.append(item)
    return {"scope": "Four opened tasks. Strict grammar on 14508 chosen after opening scores.",
            "fallback": "Uniform among retained; if empty, uniform among the presented subpool.",
            "input_sha256": {str(p.relative_to(HERE.parent)): hash_file(p) for p in sources},
            "focal_evidence_before_joining_scores": token_evidence,
            "actual_full_pool_counts": official["summary"]["correct_counts"],
            "retained_official_pass_and_fail": retained_counts, "cases": output}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", help="Optional new file; defaults to stdout")
    args = p.parse_args()
    data = json.dumps(run(), indent=2) + "\n"
    if args.out:
        with open(args.out, "x") as f:
            f.write(data)
    else:
        print(data, end="")
