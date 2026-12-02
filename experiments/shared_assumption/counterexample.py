"""Exact finite tables for the local shared-assumption argument. No model calls."""

from collections import defaultdict
from fractions import Fraction as F
import json
from math import comb

from selector import calibrated_policy


def known_law_accuracy(rows, fields):
    cells = defaultdict(lambda: defaultdict(F))
    for row in rows:
        cells[tuple(row[key] for key in fields)][row["h"]] += row["mass"]
    return sum(max(cell.values()) for cell in cells.values())


def enumerate_worlds(law, c, copy_margin=False):
    rows = []
    for h in (-1, 1):
        for t, prob in law:
            x = h*t
            for v in (-1, 1):
                if copy_margin:
                    assert t != 0
                    external_prob = F(v == (1 if t > 0 else -1))
                else:
                    external_prob = (1+v*c)/2
                for first_handle in (-1, 1):
                    w = h*v
                    rows.append(dict(h=h, x=x, w=w, first=first_handle,
                                     second=first_handle*w, mass=prob*external_prob/4))
    assert sum(row["mass"] for row in rows) == 1
    return rows


def majority_error(n, t):
    q = (1+t)/2
    return sum(F(comb(n, i))*q**i*(1-q)**(n-i) for i in range(n//2+1))


def main():
    a, b, c = F(1,2), F(2,5), F(1,2)
    least_self = [(F(4,5), F(5,8)), (F(0), F(3,8))]
    least_joint = [(F(4,5), F(1,2)), (F(2,5), F(3,8)), (-F(2,5), F(1,8))]
    for law in (least_self, least_joint):
        assert sum(p*t for t,p in law) == a and sum(p*t*t for t,p in law) == b
    first = enumerate_worlds(least_self, c)
    second = enumerate_worlds(least_joint, c)
    robust_self = known_law_accuracy(first, ["x"])
    robust_joint = known_law_accuracy(second, ["x", "first", "second"])
    assert robust_self == F(13,16) and robust_joint == F(7,8)
    assert known_law_accuracy(first, ["x", "first"]) == robust_self
    assert known_law_accuracy(first, ["x", "second"]) == robust_self
    assert abs((1+calibrated_policy(float(a),float(b),float(c)).advantage)/2-float(robust_joint)) < 1e-12

    # These two worlds share all three advertised marginal moments. In the
    # second world W is a faithful copy of the limiting majority, even when wrong.
    mirror = [(F(1), F(1,2)), (F(1,2), F(1,4)), (-F(1,2), F(1,4))]
    copied = enumerate_worlds(mirror, c, copy_margin=True)
    assert sum(row["mass"]*row["h"]*row["w"] for row in copied) == c
    copy_bayes = known_law_accuracy(copied, ["x","first","second"])
    iid_guarantee = (1+calibrated_policy(.5,.625,.5).advantage)/2
    assert copy_bayes == F(3,4) and iid_guarantee > float(copy_bayes)

    # Stable wrong premise Z, with nonzero information about H at every horizon.
    delta, vote_error = F(1,5), F(1,10)
    finite = {}
    for n in (1,3,9,31):
        conditional = majority_error(n, 1-2*vote_error)
        finite[n] = float(delta+(1-2*delta)*conditional)
    print(json.dumps({"fixed_pool": 2, "stable_premise_error_limit": str(delta),
                      "finite_majority_error": finite,
                      "self_least_law": {"self": str(robust_self),
                                         "one_record": str(known_law_accuracy(first, ["x","first"])),
                                         "external_pair": str(known_law_accuracy(first, ["x","first","second"]))},
                      "joint_least_law": {"self": str(known_law_accuracy(second, ["x"])),
                                          "external_pair": str(robust_joint)},
                      "minimax_same_moments": {"self": str(robust_self), "with_calibrated_pair": str(robust_joint)},
                      "copied_witness": {"a":"1/2","b":"5/8","c":"1/2",
                                         "best_possible":str(copy_bayes),
                                         "claimed_if_calibration_is_wrong":iid_guarantee}}, indent=2))


if __name__ == "__main__":
    main()
