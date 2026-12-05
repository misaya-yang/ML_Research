"""CPU-only regression of the frozen three-way native trial machinery."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import unittest

import native_binary_275_three_wall_trial as t


def cohort():
    out = []
    for i in range(36):
        text = f"synthetic alpha275-three test context {i}"
        out.append({"id":f"boolq-validation-{i}","prompt":text,
                    "prompt_sha256":t.sha(text.encode()),
                    "split":t.SPLIT["preflight" if i<4 else "holdout"]})
    return out


def bit_source(p):
    return lambda r:([int(r.random()<p) for _ in range(64)],0)


class ThreeTrial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engines = t.engines()

    def test_exact_routes_use_their_actual_paid_shapes(self):
        a = t.ARMS[0]
        paths = ((0,0.,"certain-unanimous-prefix",128,88),
                 (3,.5,"checkpoint-192",192,192),(1,.5,"checkpoint-256",256,256),
                 (95,.5,"exact-repair",640,615))
        for k,p,want,bill,logical in paths:
            r = t.trial(bit_source(p),Random(k+13),self.engines[a],Random(k+314),lambda:None)
            t.check_arm_record(a,r)
            self.assertEqual((r["route"],r["physical"],r["logical"]),(want,bill,logical))
            self.assertTrue(r["final_exact"])
        r["route"] = "checkpoint-192"
        with self.assertRaisesRegex(ValueError,"admissible billed path"):
            t.check_arm_record(a,r)

    def test_all_pairs_checks_suffix_shared_only_by_longer_controls(self):
        d = {"ties":[0,0],"paid_prefixes":["a","b"]}
        e = {"ties":[0,0,0],"paid_prefixes":["a","b","c"]}
        f = {"ties":[0,0,0],"paid_prefixes":["a","b","d"]}
        with self.assertRaisesRegex(ValueError,"same paid chronological"):
            t.all_pairs(dict(zip(t.ARMS,(d,e,f))))

    def test_reference_counts_create_distinct_strata(self):
        at = lambda p:t.stratify(round(t.REF_N*p))
        self.assertTrue(at(.37)["wider_only"])
        self.assertTrue(at(.63)["wider_only"])
        self.assertTrue(at(.5)["within_old"])
        self.assertFalse(at(.425)["wider_only"])
        self.assertEqual(at(.33)["category"],"unresolved-new")
        self.assertEqual(at(.27)["category"],"out-of-new")

    def test_three_comparators_order_is_balanced_at_twelve_reps(self):
        for i in ("boolq-validation-15","boolq-validation-31"):
            schedule=[t.order(i,j) for j in range(12)]
            self.assertEqual(len(set(schedule)),6)
            self.assertTrue(all(schedule.count(k)==2 for k in schedule))

    def test_mock_is_unscored_and_detects_tampering(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"unscored"
            t.run(out,cohort(),"preflight",t.mock_prep,Random,lambda:None,lambda:None,{}, {},True)
            a = t.summary(out)
            self.assertFalse(a["preflight_pass"])
            self.assertEqual({z["requests"] for z in a["scope_reports"]["all"]["per_arm"].values()},{32})
            self.assertFalse(any(out.glob("*.reference.json")))
            with self.assertRaisesRegex(ValueError,"mock may not consume"):
                t.run(Path(tmp)/"no",cohort(),"holdout",t.mock_prep,Random,lambda:None,lambda:None,{}, {},True)
            f = out/"boolq-validation-0.json"
            v = json.loads(f.read_bytes())
            v["pairs"][0]["arms"][t.ARMS[0]]["ties"][0] = 64
            f.write_bytes(t.pack(v))
            with self.assertRaisesRegex(ValueError,"timed outcome seal"):
                t.summary(out)

    def test_independent_references_are_after_every_timed_request(self):
        # This is dependency-injected CPU execution in a temporary folder,
        # not a CLI holdout run or any claim of a native receipt.
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"simulation-only"
            m = {"runtime_id":"a"*64}
            keys = {"anchor_6e_sha256":t.WALL_SHA}
            refs = []
            def evaluator(source,rng):
                z = json.loads((out/"timed-closed.json").read_bytes())
                self.assertEqual(set(z),{r["id"] for r in cohort()[4:]})
                refs.append(True)
                return round(.37*t.REF_N),0
            with patch.object(t,"collect_ref",side_effect=evaluator):
                t.run(out,cohort(),"holdout",t.mock_prep,Random,lambda:None,lambda:None,m,keys,False)
            a = t.summary(out)
            self.assertEqual(len(refs),32)
            self.assertEqual(a["scope_reports"]["in-new"]["contexts"],32)
            self.assertEqual(a["scope_reports"]["wider_only"]["contexts"],32)

    def test_joint_confirmation_requires_both_controls_and_uncensored_means(self):
        names = t.ARMS
        def case(bill,ms,ok=True):
            return {"final_exact":ok,"wall_ns":ms*1_000_000,"physical":bill,
                    "route":"complete" if ok else "paid_cap"}
        # Three-stage wins paid against both, but loses wall to the prefix
        # exact control. A scalar-only win must not become a joint claim.
        r = [{"scope":{"category":"in-new","wider_only":True,"within_old":False},
              "pairs":[{"arms":{names[0]:case(192,5),names[1]:case(256,4),names[2]:case(320,6)}}]}
             for _ in range(12)]
        h = {"stage":"holdout","mock":False,"runtime":{},"inputs":{}}
        s = t.analyze(h,r)
        self.assertTrue(s["paid_beats_both_in_band"])
        self.assertFalse(s["wall_beats_both_in_band"])
        self.assertFalse(s["joint_paid_wall_win_vs_both_in_band"])
        r[0]["pairs"][0]["arms"][names[1]] = case(2048,4,False)
        s = t.analyze(h,r)
        p = s["scope_reports"]["in-new"]
        self.assertIsNone(p["per_arm"][names[1]]["full_mean_paid"])
        self.assertIsNone(p["per_arm"][names[1]]["full_mean_wall_ms"])
        self.assertIsNone(p["candidate_vs_each_control"][names[1]]["paid_ratio"]["value"])
        self.assertIsNone(p["candidate_vs_each_control"][names[1]]["wall_ratio"]["value"])
        self.assertFalse(s["joint_paid_wall_win_vs_both_in_band"])
        self.assertIsNone(t.analyze(h,r[:-1])["joint_paid_wall_win_vs_both_in_band"])


if __name__=="__main__":
    unittest.main()
