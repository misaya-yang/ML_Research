import random
import unittest

from calm_exact_shared import ARMS, HORIZON, MICRO, run_one
from replay_early_wald import prove_finite_check
from early_stopped_wald import interleaved_image_wald, lazy_image_wald, prechecked_wald


class Backend:
    def __init__(self):
        self.length = 0
        self.now = 0.

    def ids(self, _):
        return [0] * 4

    def advance(self, ids):
        self.length = len(ids) // 4 - 1
        self.now += .001

    def clock(self):
        return self.now

    def reset(self, _):
        pass

    def batch(self, n):
        self.now += .001
        return [(0,0,0,0)] * n


class TestEarly(unittest.TestCase):
    def test_same_gate_event_and_fewer_draws(self):
        self.assertEqual(prove_finite_check(), 20393)

    def test_prechecked_binary_marginal_smoke(self):
        class Oracle:
            def __init__(self):
                self.rng = random.Random(185)
            def draw_one(self):
                return self.rng.randrange(10) < 3
        for method in (prechecked_wald, lazy_image_wald, interleaved_image_wald):
            oracle=Oracle()
            coins=random.Random(22)
            n=12000
            obs=sum(method(oracle,coins,"2.75") for _ in range(n))/n
            expected=.3**2.75/(.3**2.75+.7**2.75)
            self.assertLess(abs(obs-expected),.012,method.__name__)

    def test_shared_budget_rescues_exact_continuation(self):
        def sampler(o, *_):
            return o.draw_batch(8192 if o.back.length == 0 else 512)[-1]
        row = dict(id="witness", prompt="x")
        fixed = run_one(Backend(), row, 0, "wald_fixed", MICRO, 32768, sampler)
        pooled = run_one(Backend(), row, 0, "wald_pool", MICRO, 32768, sampler)
        self.assertFalse(fixed["delivered"])
        self.assertEqual(fixed["reason"], "raw")
        self.assertTrue(pooled["delivered"])
        self.assertEqual(pooled["paid"], 8192+512*(HORIZON-1))

    def test_no_partial_delivery_and_full_charge_on_crossing(self):
        class Slow(Backend):
            def batch(self, n):
                self.now += 3.02
                return [(0,0,0,0)] * n
        for arm in ARMS:
            row = dict(id="wall", prompt="x")
            v = run_one(Slow(),row,0,arm,MICRO,32768,lambda o,*_:o.draw_one())
            self.assertEqual(v["paid"], MICRO)
            self.assertEqual((v["reason"], v["delivered"], v["used"]), ("wall", False, 0))


if __name__=="__main__":
    unittest.main()
