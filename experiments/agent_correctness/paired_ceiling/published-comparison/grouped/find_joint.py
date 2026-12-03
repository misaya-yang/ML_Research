"""Anonymous source patterns with fixed, unlabelled repository-by-year cell sizes."""

from fractions import Fraction
import json
from pathlib import Path
import sys
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from analysis import PATTERNS, SOURCES, check_certificate, check_population, residual


def find(counts, known, pop, target):
    groups, _ = residual(counts, known)
    ns = {r: dict(row) for r, row in pop["cell_sizes"].items()}
    for t in known["known"]:
        ns["astropy/astropy"][t["year"]] -= 1
    triples = [(r, y, b) for r in sorted(ns) for y, n in sorted(ns[r].items()) if n for b in PATTERNS]
    merge = [("merge", str(k), "") for k in (1, 2, 3)]
    ids = {v:i for i, v in enumerate(triples + merge)}
    rr, cc, aa, lo, hi = [], [], [], [], []

    def rule(terms, low, high=None):
        for key, value in terms:
            rr.append(len(lo))
            cc.append(ids[key])
            aa.append(value)
        lo.append(low)
        hi.append(low if high is None else high)

    for r, cells in ns.items():
        for y, n in cells.items():
            if n:
                rule(((x, 1) for x in triples if x[:2] == (r, y)), n)
    for axis, position in (("repo", 0), ("year", 1)):
        for g, row in groups[axis].items():
            for j, source in enumerate(SOURCES):
                rule(((x, 1) for x in triples if x[position]==g and x[2][j]=="1"), row["sources"][source])
    rule(((x, 1) for x in triples if x[2]!="00000"), target)
    rule(((x, 1) for x in triples if x[2][0]=="1" and "0" in x[2]), target-327, 487)
    baseline = sum(Fraction(t["offered_correct_count"], t["distinct_offered"]) for t in known["known"])
    baseline += Fraction(sum(sum(g["sources"].values()) for g in groups["repo"].values()), 5)
    delta = 20*(Fraction(1522, 5)-baseline)
    assert delta.denominator == 1
    for k, v in enumerate(merge, 1):
        rule([*((x, 1) for x in triples if x[2].count("1")==k), (v, -1)], 0, 487)
    rule(((v, k) for k, v in enumerate(merge, 1)), int(delta))
    if target==396:
        primary = {r: SOURCES.index(max(SOURCES, key=g["sources"].__getitem__)) for r,g in counts["grouped"]["repo"].items()}
        rule(((x, 1) for x in triples if x[2].count("1")==3 and x[2][0]=="1" and x[2][primary[x[0]]]=="0"), 3, 487)
        rule([(merge[2], 1)], 3, 487)
    matrix = coo_matrix((aa, (rr, cc)), shape=(len(lo), len(ids))).tocsc()
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected")
        solution = milp(np.zeros(len(ids)), integrality=np.ones(len(ids)),
                        bounds=Bounds(np.zeros(len(ids)), np.full(len(ids), 487)),
                        constraints=LinearConstraint(matrix, lo, hi),
                        options={"time_limit": 40, "threads": 1, "random_seed": 1})
    if solution.x is None:
        raise RuntimeError(solution.message)
    values = np.rint(solution.x).astype(int)
    by_group = {a:{g:{} for g in gg} for a,gg in groups.items()}
    by_cell = {r:{} for r in ns}
    for v in triples:
        r, y, b = v
        n = int(values[ids[v]])
        if n:
            by_cell[r].setdefault(y,{})[b] = n
            for a, g in (("repo",r), ("year",y)):
                panel = by_group[a][g]
                panel[b] = panel.get(b,0)+n
    cert = {"type":"synthetic integer counts", "source_bit_order":list(SOURCES), "remaining_actual_oracle":target,
            "patterns_by_group":by_group, "patterns_by_cell":by_cell,
            "merge_two_wrong_slots":{str(k):int(values[ids[v]]) for k,v in enumerate(merge,1)}}
    check_certificate(counts, known, cert)
    check_population(pop, known, cert)
    return cert


if __name__ == "__main__":
    root = Path(sys.argv[1])
    docs = [json.loads((root/name).read_text()) for name in ("counts.json","known.json","population.json")]
    print(json.dumps(find(*docs, int(sys.argv[2])), indent=2, sort_keys=True))
