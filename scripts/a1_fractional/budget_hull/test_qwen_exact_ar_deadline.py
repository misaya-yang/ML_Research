"""CPU regression for native draw admission and charges around the wall deadline."""
import unittest

from qwen_exact_ar_match import B, GPUFIFOOracle, WallCutoff, draw_token


class FakeBatch(list):
    def cpu(self):
        return self

    def tolist(self):
        return list(self)


class FakeTorch:
    def __init__(self):
        self.clock = 0
        self.launches = 0

    def multinomial(self, p, n, *, replacement, generator):
        self.launches += 1
        self.clock += 1
        return FakeBatch([1] * n)


class DeadlineTests(unittest.TestCase):
    def run_draws(self, deadline, draws, *, cap=B, clock=0):
        backend = FakeTorch()
        backend.clock = clock

        def check_wall():
            if backend.clock >= deadline:
                raise WallCutoff

        oracle = GPUFIFOOracle(None, None, backend, cap=cap, prefetch=B,
                               check_batch=check_wall)
        result = draw_token(oracle, lambda stream, *_: stream.draw_batch(draws)[-1],
                            None, "2.75", check_wall)
        return result, (backend.launches, oracle.committed, oracle.used)

    def test_expired_request_starts_no_batch(self):
        self.assertEqual(self.run_draws(1, 1, clock=1), ((None, "wall_deadline"), (0, 0, 0)))

    def test_inflight_charged_once_not_delivered(self):
        self.assertEqual(self.run_draws(1, B + 1, cap=2 * B),
                         ((None, "wall_deadline"), (1, B, 0)))

    def test_raw_abstention_distinct(self):
        self.assertEqual(self.run_draws(3, B + 1), ((None, "raw_deadline"), (1, B, B)))

    def test_success(self):
        self.assertEqual(self.run_draws(3, 1), ((1, "complete"), (1, B, 1)))


if __name__ == "__main__":
    unittest.main()
