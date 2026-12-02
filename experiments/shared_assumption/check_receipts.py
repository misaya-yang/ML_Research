"""Recompute result counts from the published table and local panel receipts."""

import json
import re
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1] / "results/local_runs"
ROOT_RUN = RUNS / "shared-assumption-root-20261202"


def read(path):
    return json.loads(path.read_text())


def public_ceiling():
    html = (ROOT_RUN / "testgrad_v1.html").read_text()
    tr = re.search(r'<tr id="Sx5\.T3\.3\.5".*?</tr>', html, re.S).group()
    cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[hd]\b[^>]*>(.*?)</t[hd]>', tr, re.S)]
    assert cells[:2] == ["+Trae_doubao", "4"]
    assert re.search(r'500 (human-validated|real-world)', html)
    n = 500
    oracle, selected = [Fraction(x)*n/100 for x in cells[-2:]]
    assert oracle.denominator == selected.denominator == 1
    return {"N": n, "in_pool_correct": int(oracle), "selected_correct": int(selected),
            "no_correct_candidate": int(n-oracle), "wrong_despite_correct_candidate": int(oracle-selected)}


def panel():
    test_s = (ROOT_RUN / "cpython310_testsentinel.py.txt").read_text()
    test_t = (ROOT_RUN / "cpython314_test_itertools.py.txt").read_text()
    assert "self.assertIs(copy.copy(sentinel.whatever), sentinel.whatever)" in test_s
    assert "self.assertTrue(len({a, b, c, d, e, f}) == 6)" in test_t
    gold = {"S": "B", "T": "A"}
    failure = read(RUNS / "shared-assumption-failures-20261202/panel_ballot.json")
    outputs = {"failure_first": failure["initial_before_bank"], "failure_final": failure["final_after_bank"]}
    for reader, folder in (("prior", "prior"), ("theory", "theory_branch")):
        for stage in ("first", "final"):
            ballot = read(HERE / folder / f"panel_{stage}.json")
            outputs[f"{reader}_{stage}"] = {key: ballot[key]["choice"] for key in gold}
    finals = [v for k, v in outputs.items() if k.endswith("_final")]
    outputs["majority"] = {key: max(("A", "B"), key=lambda option: sum(v[key] == option for v in finals)) for key in gold}
    controls = read(ROOT_RUN / "panel_comparison.json")
    for arm in ("paired", "generic_two_step", "generic_full_version_space", "blue_only"):
        selected = {}
        for task, row in controls.items():
            val = row[arm]
            if isinstance(val, list):
                assert len(val) == 1
                val = val[0]
            selected[task] = val["selected"] if isinstance(val, dict) else val
        outputs[arm] = selected
    return {"labels": gold, "choices": outputs,
            "correct_out_of_two": {k: sum(v[t] == gold[t] for t in gold) for k, v in outputs.items()}}


if __name__ == "__main__":
    print(json.dumps({"testgrad_four_patch_pool": public_ceiling(), "cpython": panel()}, indent=2))
