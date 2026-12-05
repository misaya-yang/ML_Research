"""CPU audit only; run with python3 -B test_universal_one_log_reference.py."""
from collections import Counter
from itertools import product
import math
from random import Random
import unittest

if __package__:
    from . import universal_one_log_reference as ref
else:
    import universal_one_log_reference as ref


class Tape:
    def __init__(self, *xs):
        self.xs = iter(xs)
        self.paid = 0

    def __call__(self):
        self.paid += 1
        return next(self.xs)


class AuxTape:
    def __init__(self, *xs):
        self.xs = iter(xs)

    def randrange(self, upper):
        assert upper >= 1
        return 0

    def random(self):
        return next(self.xs)


class Opaque:
    def __init__(self, i):
        self.i = i

    def __hash__(self):
        return hash(self.i)

    def __eq__(self, other):
        return type(other) is Opaque and self.i == other.i

    def __repr__(self):
        raise AssertionError("opaque label repr is not algorithm input")

    def __lt__(self, other):
        raise AssertionError("opaque labels must not be ordered")


class ReferenceTest(unittest.TestCase):

    def test_wald_attempts_exclude_integer_rejections_and_scale_collision(self):
        # First integer candidate: collision at 3, no tuple in fresh batch.
        # Second integer candidate: collision at 2, fresh batch contains a
        # valid tuple labelled None, and the first fresh Wald coin succeeds.
        tape = Tape("a","b","a", 10,11,12, "z","z", None,None, None,None)
        bill = ref._Bill(tape,ref.AuditLimits())
        x,a = ref._wald(bill,AuxTape(),2,.75)
        self.assertIsNone(x)
        self.assertEqual(a,1)
        self.assertEqual(bill.stages,{"wald_integer_collision":5,"wald_integer_batch":5,"wald_power_coin":2})
        self.assertEqual(tape.paid,bill.raw)

        tape = Tape("candidate","miss", -1,-1)
        bill = ref._Bill(tape,ref.AuditLimits())
        self.assertEqual(ref._wald(bill,AuxTape(.2),1,.5),(-1,2))
        self.assertEqual(tape.paid,bill.raw)
        self.assertEqual(bill.stages,{"wald_integer_batch":2,"wald_power_coin":2})

    def test_phase_two_charges_alias_failure_and_does_not_retry_that_row(self):
        # Five paid: the first alias candidate's fractional gate fails, row 2
        # takes a NEW candidate and succeeds, and an unrelated bucket is paid.
        tape = Tape(None,-1,"miss",-1,-1)
        bill = ref._Bill(tape,ref.AuditLimits())
        hashed = lambda x: 1 if x == "miss" else 0
        got = ref._verify(bill,hashed,[(0,0),(2,0)],1,.5,AuxTape(.25))
        self.assertEqual(got,(-1,))
        self.assertEqual(tape.paid,5)

    def test_phase_two_returns_index_order_not_fastest(self):
        x,y = Opaque(120),Opaque(124)
        tape = Tape(y,y,x,x)
        bill = ref._Bill(tape,ref.AuditLimits())
        got = ref._verify(bill,{x:3,y:4}.__getitem__,[(0,3),(1,4)],1,.5,AuxTape())
        self.assertTrue(got[0] is x and got[1] is y)
        self.assertEqual(tape.paid,4)

    def test_zero_bulk_state_before_and_after_side_one_failures(self):
        # β=.5, P(K>2)=.375. A survival uniform below that value leaves the
        # old side-1 gate active; a subsequent side-1 bit then completes it.
        f = ref._Bits(1,.5,3,AuxTape(.2))
        f.one(); f.zeros(2)
        self.assertEqual((f.finished,f.side,f.fails),(0,1,2))
        f.one()
        self.assertEqual((f.finished,f.side,f.ones),(1,-1,[0]))
        f.zeros(8)
        self.assertEqual((f.finished,f.side,f.ones),(3,-1,[0]))

        # U=.8 rejects on zero number 1. Remaining five zeros complete two
        # fresh all-zero bits and select side zero for the still-open third.
        f = ref._Bits(1,.5,4,AuxTape(.8))
        f.one(); f.zeros(6)
        self.assertEqual((f.finished,f.side,f.left,f.ones),(2,0,0,[]))

    def test_clock_does_not_buy_a_mark_after_final_endpoint(self):
        class FakeZeros:
            star = 1.
            def count(self, _j, t):
                assert 0 < t <= self.star
                # The touched bucket was already done when its first raw bit
                # arrived; the lazy method may nonetheless charge it.
                return 2
        tape = Tape(None)
        bill = ref._Bill(tape,ref.AuditLimits())
        u = 1.-math.exp(-.6)  # marks at .6, 1.2; only first is in the window.
        rows,touched,checkpoints = ref._mask(bill, lambda _x:0, 1,.5,1,FakeZeros(),AuxTape(u,u),Random(3))
        self.assertEqual((rows,touched,checkpoints),([],1,1))
        self.assertEqual(tape.paid,1)

    def test_completed_cycles_use_only_observed_calibration_and_pay_whole_final_packet(self):
        rng_source = Random(10291)
        n = 0
        def draw():
            nonlocal n
            n += 1
            return None if rng_source.random() < .62 else -1
        alpha,m = 3.5,2
        got = ref.sample_group(draw,alpha,m,Random(901))
        self.assertEqual(got.termination,"complete")
        self.assertEqual(got.raw,n)
        self.assertEqual(sum(got.stages.values()),n)
        self.assertEqual(len(got.outputs),m)
        self.assertGreaterEqual(len(got.cycles),1)
        self.assertEqual(got.stages["cycle_collision"],sum(c.collision_t for c in got.cycles))
        self.assertGreater(got.stages["phase1_marks"],0)
        for c in got.cycles:
            self.assertGreaterEqual(c.collision_t,3)
            self.assertGreaterEqual(c.wald_attempts,1)
            self.assertAlmostEqual(c.b,1/(c.collision_t*c.wald_attempts**(1/alpha)))
            self.assertGreater(c.width_power,4*alpha)
            self.assertEqual(c.virtual_width,((m+2)*c.collision_t*c.wald_attempts)**c.width_power)
            self.assertLessEqual(c.touched_factories,2)
            self.assertLessEqual(c.packet_successes,c.singletons)
            self.assertLessEqual(c.singletons,m)
        self.assertGreater(got.cycles[0].virtual_width,2**60)  # never enumerated
        self.assertIsNone(got.single_wald_attempts)

    def test_one_output_uses_only_wald_and_limits_do_not_return_pilot_output(self):
        src = Random(4817)
        j = ref.sample_group(lambda: None if src.random()<.56 else -1,1.5,1,Random(835))
        self.assertEqual(j.termination,"complete")
        self.assertEqual(len(j.outputs),1)
        self.assertGreaterEqual(j.single_wald_attempts,1)
        self.assertFalse(j.cycles)
        self.assertEqual(set(j.stages),{"wald_integer_batch","wald_power_coin"})

        for max_draws in (1,3,31):
            src = Random(10291)
            n = 0
            def draw():
                nonlocal n
                n += 1
                return None if src.random()<.62 else -1
            y = ref.sample_group(draw,2.75,3,Random(901),limits=ref.AuditLimits(max_draws=max_draws))
            self.assertEqual((y.outputs,y.termination,y.raw,n),(None,"raw_cap",max_draws,max_draws))
            self.assertEqual(sum(y.stages.values()),n)
        self.assertGreater(y.stages.get("phase1_marks",0),0)
        b = ref.sample_group(lambda:None,2.0001,3,Random(4))
        self.assertIsNone(b.outputs)
        self.assertEqual(b.termination,"virtual_width_precision_cap")
        self.assertGreater(b.raw,0)
        self.assertNotIn("phase1_marks",b.stages)

    def test_inputs_and_callback_faults(self):
        for alpha,m in ((1,3),(2,3),(math.inf,1),(float("nan"),4),(1.5,0)):
            with self.assertRaises(ValueError):
                ref.sample_group(lambda:None,alpha,m)
        def failed():
            raise FileNotFoundError("synthetic oracle transport error")
        with self.assertRaises(FileNotFoundError):
            ref.sample_group(failed,1.5,3,Random(3))

    def test_ordered_product_tensors_from_public_callback(self):
        # Numeric bug checks, not exactness proofs; no completed-only
        # statistics are allowed here. Every mock draw is actually debited.
        for alpha,m,p,ns in ((1.5,3,.58,2600),(2.75,2,.59,2300)):
            oracle_rng,aux = Random(848492),Random(587133)
            n = 0
            def callback():
                nonlocal n
                n += 1
                return None if oracle_rng.random() < p else -1
            counts = Counter(); total = 0; any_packet = 0
            for _ in range(ns):
                r = ref.sample_group(callback,alpha,m,aux)
                self.assertEqual(r.termination,"complete")
                self.assertIsNotNone(r.outputs)
                counts[r.outputs] += 1
                total += r.raw
                any_packet += any(c.packet_successes for c in r.cycles)
            self.assertEqual(n,total)
            self.assertGreater(any_packet,ns/2)
            q = p**alpha/(p**alpha+(1-p)**alpha)
            for x in product((None,-1),repeat=m):
                pr = math.prod(q if z is None else 1-q for z in x)
                z = abs(counts[x]-ns*pr)/math.sqrt(ns*pr*(1-pr))
                self.assertLess(z,5.2,(alpha,m,counts[x],ns*pr,z))


if __name__ == "__main__":
    unittest.main(verbosity=2)
