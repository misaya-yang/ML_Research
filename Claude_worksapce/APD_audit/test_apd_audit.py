"""CPU mock test of the analysis path (no GPU, no model, no network)."""
import random, sys, types, unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import apd_audit as A


def mock_pool(c, w, tail, T, n, rng):
    labels = ["gold", "wrong"] + [f"t{i}" for i in range(T)]
    probs = [c, w] + [tail / T] * T
    keys = rng.choices(labels, weights=probs, k=n)
    cnt = Counter(keys)
    return {"counts": dict(cnt), "correct": {k: k == "gold" for k in cnt}, "level": "Level 5", "n": n}


class T(unittest.TestCase):
    def test_extract_helpers(self):
        self.assertEqual(A.last_boxed(r"so \boxed{\frac{1}{2}} and \boxed{3}"), "3")
        self.assertEqual(A.last_boxed(r"x \boxed{\frac{a}{b}}"), r"\frac{a}{b}")
        self.assertIsNone(A.last_boxed("no box"))
        self.assertEqual(A.normalize(r" \dfrac{1}{2}. "), r"\frac{1}{2}")

    def test_analysis_runs_and_verdict(self):
        rng = random.Random(1)
        pools = {}
        for i in range(40):
            shape = [(.12, .08, .80, 2000), (.35, .2, .45, 200), (.7, .1, .2, 50), (.25, .4, .35, 200)][i % 4]
            pools[f"q{i:03d}"] = mock_pool(*shape, 512, rng)
        args = types.SimpleNamespace(out="/nonexistent", pools_override=pools, budgets="16,64",
                                     alpha_grid="2.75,3,4", alpha="11/4", reps=100, wald_reps=40, seed=1)
        s = A.cmd_analyze(args)
        self.assertIn("verdict", s)
        row = s["tables"]["B64/ALL"]
        for k in ("raw", "exact", "A2", "A3", "A3p", "A4cap"):
            self.assertTrue(0.0 <= row[k] <= 1.0, k)
        # exact Wald MC must agree with analytic q_alpha correct mass on average
        per = s["per_question"].values()
        mc = sum(r["A4_mc_correct"] for r in per) / len(per)
        an = sum(r["exact_target"] for r in per) / len(per)
        self.assertLess(abs(mc - an), 0.05)


if __name__ == "__main__":
    unittest.main()
