"""Exp 4 - exactness tests (mirrors ICLR'27 App E, extended to fractional alpha and our samplers).

For each small law and alpha, draw a long *sequential* stream of outputs from one oracle and one RNG (state carried
across outputs exactly as in deployment), then test
  (i)  goodness of fit to q_alpha  (Pearson chi-square, small expected cells pooled), and
  (ii) lag-1 independence of consecutive outputs (chi-square contingency on non-overlapping pairs).
All exact methods are tested together with a Holm correction at 0.05. Two biased controls must FAIL:
  first_collision (the first k-fold collision label: biased for k >= 2) and empirical_power_16
  (raise the empirical frequencies of 16 draws to alpha, a plug-in estimate). A control that passes means the
test has no power at this n; raise --n.
Kill: any exact method rejected after Holm at n = 1e6 (the paper's size), reproducibly across seeds.
"""
import math
import random
from collections import Counter

import numpy as np

from common import (BudgetExceeded, Categorical, Clock, Geometric, Store, base_args, cell_seed, chi2_sf, chi2_gof,
                    holm, md_table, q_alpha, run_method, split_alpha, write_text, git_rev)

EXP = "exp4_exactness"
ALPHAS = ["3/2", "2", "5/2", "11/4", "3", "7/2"]
ALPHAS_EXTREME = ALPHAS + ["4", "17/4", "9/2", "5", "21/4", "6"]  # their App E goes to k = 8 on small laws


def laws():
    z = 1.0 / np.arange(1, 9)
    return {"third_sixth": lambda s: Categorical([1 / 2, 1 / 3, 1 / 6], s),
            "zipf8": lambda s: Categorical(z / z.sum(), s),
            "geometric0.6": lambda s: Geometric(0.6, s),
            "coin0.9": lambda s: Categorical([0.9, 0.1], s),
            "uniform4": lambda s: Categorical([0.25] * 4, s)}

BASE_LAWS = ["third_sixth", "zipf8", "geometric0.6"]


def target(law, alpha):
    a = float(split_alpha(alpha)[0])
    if law.startswith("geometric"):
        q = 0.6 ** a
        xs = np.arange(60)
        return list(xs), (1 - q) * q ** xs
    p = laws()[law](0).probs()
    t = q_alpha(alpha, p)
    order = np.argsort(-t)
    return [int(i) for i in order], t[order]


def methods(alpha):
    _, k, b = split_alpha(alpha)
    exact = ["wald", "two_stage", "calibrated", "rejection"] if b else ["cftp", "batch", "rejection"]
    controls = (["first_collision"] if not b and k >= 2 else []) + ["empirical_power_16"]
    return exact, controls


def one_chunk(job):
    key, law, alpha, meth, n, seed, control = job
    o = laws()[law](seed)
    rng = random.Random(seed)
    labels = []
    for _ in range(n):
        o.start_output(None)
        labels.append(int(run_method(meth, o, rng, alpha)))
    hist = Counter(labels)
    pairs = Counter(f"{labels[i]},{labels[i + 1]}" for i in range(0, len(labels) - 1, 2))
    return key, {"law": law, "alpha": alpha, "method": meth, "n": len(labels), "draws": o.n,
                 "hist": {str(k): v for k, v in hist.items()}, "pairs": dict(pairs), "control": control}


def run(args):
    n_total = args.n or (3000 if args.quick else 1000000 if args.extreme else 100000)
    chunk = min(n_total, 20000)
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    jobs = []
    for law in (list(laws()) if args.extreme else BASE_LAWS):
        for alpha in (ALPHAS_EXTREME if args.extreme else ALPHAS):
            exact, controls = methods(alpha)
            for meth in exact + controls:
                for c in range(math.ceil(n_total / chunk)):
                    key = f"{law}|{alpha}|{meth}|n={n_total}|chunk={c}"
                    if not store.has(key):
                        jobs.append((key, law, alpha, meth, min(chunk, n_total - c * chunk),
                                     cell_seed(key, args.seed), meth in controls))
    print(f"{len(jobs)} chunks to run on {args.workers} workers", flush=True)
    from multiprocessing import Pool
    with Pool(args.workers) as pool:  # chunks are independent streams; each is sequential inside
        for key, rec in pool.imap_unordered(one_chunk, jobs):
            store.put(key, dict(rec, chunk=int(key.rsplit("=", 1)[1]), git=git_rev()))
            print(key, f"draws/output={rec['draws'] / rec['n']:.1f}", flush=True)
            if clock.over():
                print("time limit reached; rerun to resume")
                pool.terminate()
                return


def indep_from_pairs(pairs, top=8, min_expected=5.0):
    """Contingency chi-square; categories are merged into 'other' until every expected cell >= min_expected
    (sparse tables otherwise inflate the statistic and reject exact samplers spuriously)."""
    marg = Counter()
    for kxy, v in pairs.items():
        x, y = kxy.split(",")
        marg[x] += v
        marg[y] += v
    n = sum(pairs.values())
    common = marg.most_common()
    while top > 1:
        rest = sum(v for _, v in common[top:])
        rows = [v / 2 for _, v in common[:top]] + ([rest / 2] if rest else [])
        if min(rows) ** 2 / max(n, 1) >= min_expected:
            break
        top -= 1
    cats = [x for x, _ in common[:top]]
    idx = {x: i for i, x in enumerate(cats)}
    K = len(cats) + 1
    tab = np.zeros((K, K))
    for kxy, v in pairs.items():
        x, y = kxy.split(",")
        tab[idx.get(x, K - 1), idx.get(y, K - 1)] += v
    tab = tab[tab.sum(1) > 0][:, tab.sum(0) > 0]
    if min(tab.shape) < 2:
        return 1.0
    exp = np.outer(tab.sum(1), tab.sum(0)) / tab.sum()
    stat = float(((tab - exp) ** 2 / exp).sum())
    return chi2_sf(stat, (tab.shape[0] - 1) * (tab.shape[1] - 1))


def summarize(args):
    store = Store(args.out, EXP)
    groups = {}
    for r in store.records():
        g = groups.setdefault((r["law"], r["alpha"], r["method"], r["control"], r["key"].split("|")[3]),
                              {"hist": Counter(), "pairs": Counter(), "n": 0, "draws": 0})
        g["hist"].update({int(k): v for k, v in r["hist"].items()})
        g["pairs"].update(r["pairs"])
        g["n"] += r["n"]
        g["draws"] += r["draws"]
    rows = []
    for (law, alpha, meth, ctrl, _n), g in sorted(groups.items()):
        support, q = target(law, alpha)
        labels = [x for x, v in g["hist"].items() for _ in range(v)]
        gof = chi2_gof(labels, support, q)
        tv = 0.5 * sum(abs(g["hist"].get(x, 0) / g["n"] - qq) for x, qq in zip(support, q))
        rows.append({"law": law, "alpha": alpha, "method": meth, "control": ctrl, "n": g["n"],
                     "draws/output": g["draws"] / g["n"], "gof_p": gof["p"], "indep_p": indep_from_pairs(g["pairs"]),
                     "TV(emp,target)": tv})
    ex = [r for r in rows if not r["control"]]
    pv = [r["gof_p"] for r in ex] + [r["indep_p"] for r in ex]
    rej = holm(pv) if pv else []
    for i, r in enumerate(ex):
        r["holm_reject"] = rej[i] or rej[i + len(ex)]
    for r in rows:
        if r["control"]:
            r["holm_reject"] = "control: should be rejected" if r["gof_p"] < 1e-3 else "CONTROL PASSED (no power)"
    n_rej = sum(1 for r in ex if r["holm_reject"])
    text = ["# Exp 4: exactness", "",
            f"exact cells: {len(ex)}, rejected after Holm (0.05, {len(pv)} tests): {n_rej}. "
            f"Controls rejected: {sum(1 for r in rows if r['control'] and r['gof_p'] < 1e-3)}/"
            f"{sum(1 for r in rows if r['control'])}.", "",
            md_table(rows, ["law", "alpha", "method", "control", "n", "draws/output", "gof_p", "indep_p",
                            "TV(emp,target)", "holm_reject"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    ap = base_args(__doc__)
    ap.add_argument("--n", type=int, default=None, help="outputs per (law, alpha, method); paper used 1e6")
    a = ap.parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
