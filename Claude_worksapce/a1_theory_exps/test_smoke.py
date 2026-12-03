"""Fast correctness checks (about a minute on CPU). Run before any long job: python test_smoke.py"""
import random
import math

import numpy as np

from answer_label import label, NONE
from common import (F_k, chi2_gof, chi2_sf, family, functionals, measure, mu, q_alpha, run_method, summarize_costs,
                    tiers_of, wald_identity, Categorical)
from exp3_k_dependence import two_label_cftp_exact


def close(a, b, rel):
    assert abs(a - b) <= rel * abs(b), (a, b)


def main():
    # closed forms
    M, C = tiers_of(family("uniform", 10000, 0))
    close(mu(2, M, C), math.sqrt(math.pi * 10000 / 2) + 2 / 3, 1e-3)
    close(F_k(2, [0.5], [2]), 2 * 2 / (2 ** 0.5 - 1), 1e-12)
    for k, v in {2: 5.0, 3: 16.5, 4: 46.5}.items():  # ICLR'27 App B.1 exact fair-coin CFTP costs
        close(two_label_cftp_exact(k, 0.5)[0], v, 1e-12)
    assert abs(chi2_sf(3.841458820694124, 1) - 0.05) < 1e-6
    # Monte Carlo vs exact formulas
    r = measure("cftp", lambda s: family("fair_coin", 2, s), "4", 4000, 1)
    s = summarize_costs(r["costs"])
    assert abs(s["mean"] - 46.5) < 4 * s["se"], s
    fac = lambda s_: family("two_heads_tail", 16, s_, d=4)
    fx = functionals("5/2", *tiers_of(fac(0)))
    r = measure("rejection", fac, "5/2", 3000, 2)
    s = summarize_costs(r["costs"])
    assert abs(s["mean"] - fx["rejection_exact"]) < 4 * s["se"], (s, fx["rejection_exact"])
    et = summarize_costs(measure("cftp", fac, "2", 3000, 3)["costs"])["mean"]
    for meth, rr in (("wald", 2), ("two_stage", 1)):
        s = summarize_costs(measure(meth, fac, "5/2", 3000, 4)["costs"])
        close(s["mean"], wald_identity("5/2", rr, *tiers_of(fac(0)), et), 0.12)
    # exactness on a 3-label law, all exact methods, sequential stream
    p = np.array([0.5, 1 / 3, 1 / 6])
    for alpha, meths in (("2", ["cftp", "batch", "batch_ref", "rejection"]),
                         ("5/2", ["wald", "two_stage", "calibrated", "rejection"])):
        q = q_alpha(alpha, p)
        for m in meths:
            o, rng = Categorical(p, 7), random.Random(7)
            labs = [run_method(m, o, rng, alpha) for _ in range(6000)]
            g = chi2_gof(labs, [0, 1, 2], q)
            assert g["p"] > 1e-4, (alpha, m, g)
    # the biased control must fail
    o, rng = Categorical(p, 8), random.Random(8)
    labs = [run_method("first_collision", o, rng, "2") for _ in range(6000)]
    assert chi2_gof(labs, [0, 1, 2], q_alpha("2", p))["p"] < 1e-6
    assert label(r"\boxed{\dfrac{2}{4}}", "stop") == "1/2" and label("x", "stop") == NONE
    print("smoke tests passed")


if __name__ == "__main__":
    main()
