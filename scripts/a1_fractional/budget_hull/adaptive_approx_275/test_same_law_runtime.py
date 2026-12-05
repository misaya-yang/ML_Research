from random import Random
from unittest import TestCase, main
from same_law_runtime import SameLawRequest
from joint_runtime import ThreeCheckpointExact275
from verify_same_law import certificate


class SameLawTest(TestCase):
    def test_verified_table(self):
        _, early, late = certificate()
        self.assertEqual(len(early), 193)
        self.assertEqual(sum(map(len, late)), 8481)

    def test_final_and_paid_path_on_matched_tapes(self):
        exact = ThreeCheckpointExact275()
        counts = set()
        for j in range(768):
            p = (j % 129) / 128
            def tape():
                r = Random(309+j*101)
                ids = iter(range(1 << 30))
                return lambda: (next(ids), int(r.random()<p))
            stats = {}
            expected = exact.run_marked(tape(), lambda x:x[1], Random(j+17), stats)
            obj = SameLawRequest(tape(),lambda x:x[1],Random(j+17),Random(j+503))
            self.assertEqual(len(obj.first), len(set(obj.first)))
            self.assertLessEqual(obj.fc,64*((stats["logical"]+63)//64))
            self.assertEqual(obj.finalize(),expected)
            self.assertEqual(obj.finalize(),expected)
            self.assertEqual(obj.used,stats["logical"])
            counts.add(obj.fc)
        self.assertEqual(counts, {128,192,256})


if __name__ == "__main__":
    main()
