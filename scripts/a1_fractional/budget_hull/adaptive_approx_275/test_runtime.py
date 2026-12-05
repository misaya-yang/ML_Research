"""Small marked and capped runtime invariants for the registered fixture."""
import random
import unittest

from runtime import M, STAGES, load, run_marked


class AdaptiveComparator(unittest.TestCase):
    def test_uses_only_paid_original_marks_and_returns_by_cap(self):
        reached = set()
        for i in range(1000):
            money = {"draws": 0}
            g = random.Random(i)
            p = (i % 101) / 100
            def source():
                count = money["draws"]
                money["draws"] += 1
                return count, int(g.random() < p)
            stats = {}
            word = run_marked(source, lambda x: x[1], random.Random(i+10_000), stats)
            self.assertEqual(M, len({j for j,_ in word}))
            self.assertLess(max(j for j,_ in word), money["draws"])
            self.assertEqual(stats["logical"], money["draws"])
            self.assertEqual(stats["physical"], money["draws"])
            reached.add(money["draws"])
        self.assertEqual(reached, set(STAGES))

    def test_all_certified_rows_checked_on_load(self):
        self.assertEqual(set(STAGES), load()[1].keys())


if __name__ == "__main__":
    unittest.main()
