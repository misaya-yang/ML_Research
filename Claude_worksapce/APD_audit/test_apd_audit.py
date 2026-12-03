"""CPU tests of the audit (no GPU, no model, no network). Mock pools only: they check the code, not results."""
import gzip, json, random, sys, tempfile, types, unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import apd_audit as A
import timeout_split as TS


def mock_labels(c, w, tail, T, n, rng):
    labels = ["7", "3"] + [f"{100 + i}" for i in range(T)]
    return rng.choices(labels, weights=[c, w] + [tail / T] * T, k=n)


SHAPES = [(.12, .08, .80, 2000), (.35, .2, .45, 200), (.7, .1, .2, 50), (.25, .4, .35, 200)]


def args(**kw):
    d = dict(budgets="16,64", alpha_grid="2,2.75,4", alpha="11/4", reps=80, wald_reps=60, seed=1,
             min_gap=0.05, workers=1, pool_jsonl=[], pools=[], tag=None, limit=None)
    d.update(kw)
    return types.SimpleNamespace(**d)


class T(unittest.TestCase):
    def test_factorial_matches_repo_at_2_75(self):
        C = np.array([[5., 2., 1., 0.], [1., 1., 1., 1.]])
        W = A.factorial_weights(C, 2.75)
        z = [v * (v - 1) * (v - .5) ** .75 if v >= 2 else 0 for v in C[0]]
        self.assertTrue(np.allclose(W[0], np.array(z) / sum(z)))
        self.assertTrue(np.allclose(W[1], C[1] / C[1].sum()))  # nobody reaches 2: raw counts, as in the repo

    def test_attribution(self):
        a = TS.attribute([True, False, False, True], [1, 1, 0, 0], [0, 0, 0, 1])
        self.assertAlmostEqual(a["delivered_contrib"], (1 - 0 + 0 - 1) / 4)
        self.assertAlmostEqual(a["fallback_contrib"], (1 + 0) / 4)
        self.assertAlmostEqual(a["total"], a["delivered_contrib"] + a["fallback_contrib"])
        # advantage only in the fallback -> no exactness credit
        units = [TS.attribute([True, False], [0.5, 1.0], [0.5, 0.0]) for _ in range(30)]
        p = TS.pooled_attribution(units, n_boot=500)
        self.assertGreater(p["total_lo"], 0)
        self.assertFalse(p["exactness_credit"])
        units = [TS.attribute([True, False], [1.0, 0.0], [0.0, 0.0]) for _ in range(30)]
        self.assertTrue(TS.pooled_attribution(units, n_boot=500)["exactness_credit"])

    def test_stream_oracle_timeout(self):
        o = TS.StreamOracle(list("aab"))
        ok, x, used = TS.run_with_timeout(lambda o, g: (o.draw_one(), o.draw_one(), o.draw_one(), o.draw_one()),
                                          o, random.Random(0))
        self.assertFalse(ok); self.assertEqual(used, 3)

    def test_loaders_exp5_and_bank(self):
        rng = random.Random(3)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            root = d / "pools" / "toy_exp5"; root.mkdir(parents=True)
            for i in range(3):
                pid = f"math500/p{i}"
                labs = mock_labels(*SHAPES[i], 64, rng)
                rows = [{"pid": pid, "idx": j, "label": l} for j, l in enumerate(labs)]
                rows[0]["gold"] = "\\frac{14}{2}"  # normalizes to 7
                A.write_rows_atomic(A.shard_path(root, pid), rows)
            bank = d / "bank.scored.jsonl"
            with open(bank, "w") as f:
                for i in range(2):
                    for j, l in enumerate(mock_labels(*SHAPES[i], 64, rng)):
                        f.write(json.dumps({"pid": f"b{i}", "sample_idx": j, "correct": int(l == "7"),
                                            "extracted_answer": None if l == "3" else l, "n_tokens": 5,
                                            "finish_reason": "stop"}) + "\n")
            raw = A.load_raw([d / "pools"], [str(bank)])
            pools, info = A.build_pools(raw)
            self.assertEqual(len(pools), 5)
            p = pools["toy_exp5|math500/p0"]
            self.assertTrue(p["correct"]["7"]); self.assertFalse(p["correct"]["3"])
            b = [v for k, v in pools.items() if k.endswith("/bank|b1")][0]
            self.assertTrue(b["correct"]["7"]); self.assertFalse(b["correct"][A.NONE])
            self.assertEqual(b["n"], 64)

    def test_analysis_runs_and_wald_is_exact(self):
        rng = random.Random(1)
        pools = {}
        for i in range(40):
            labs = mock_labels(*SHAPES[i % 4], 512, rng)
            cnt = Counter(labs)
            pools[f"mock|q{i:03d}"] = {"counts": dict(cnt), "correct": {k: k == "7" for k in cnt},
                                       "level": None, "n": 512, "tag": "mock", "correct_from": "mock"}
        s = A.run_analysis(pools, args())
        self.assertIn(s["gates"]["verdict"], ("GO", "NO-GO", "KILL-fallback-only"))
        row = s["tables"]["B64/ALL"]
        for k in ("raw", "exact", "A2", "A3", "A3'", "A3*", "F", "F*", "A4cap"):
            self.assertTrue(0.0 <= row[k] <= 1.0, k)
        att = row["attribution_vs_best"]
        self.assertAlmostEqual(att["total"], att["delivered_contrib"] + att["fallback_contrib"], places=9)
        self.assertAlmostEqual(att["total"], row["diff"], places=9)
        per = list(s["per_question"].values())
        mc = sum(r["A4_mc_correct"] for r in per) / len(per)
        an = sum(r["exact_target"] for r in per) / len(per)
        self.assertLess(abs(mc - an), 0.05)

    def test_screen_end_to_end(self):
        rng = random.Random(7)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "toy.jsonl.gz"
            with gzip.open(f, "wt") as h:
                for i in range(24):
                    for l in mock_labels(*SHAPES[i % 4], 64, rng):
                        h.write(json.dumps({"pid": f"p{i}", "label": l, "gold": "7"}) + "\n")
            out = Path(d) / "screen1"
            s = A.cmd_screen(args(pool_jsonl=[str(f)], out=str(out), budgets="8,16", workers=2))
            self.assertTrue((out / "audit_report.md").exists())
            self.assertEqual(s["n_questions"], 24)
            with self.assertRaises(SystemExit):  # never overwrites an earlier screen
                A.cmd_screen(args(pool_jsonl=[str(f)], out=str(out)))


if __name__ == "__main__":
    unittest.main()
