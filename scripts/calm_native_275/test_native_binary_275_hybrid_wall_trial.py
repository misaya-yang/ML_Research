"""CPU-only tests of first/final service accounting and frozen controls."""
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import native_binary_275_hybrid_wall_trial as t


def source(p):
    return lambda r:([int(r.random()<p) for _ in range(64)],0)


def roster():
    records = []
    for i in range(28):
        prompt = f"CPU-only fixture {i}"
        records.append({"id":f"boolq-validation-{i}","prompt":prompt,
                        "prompt_sha256":t.sha(prompt.encode()),
                        "split":t.SPLITS["preflight" if i<4 else "holdout"]})
    return records


class HybridTiming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.factories = t.prepare_factories()

    def pair(self,p,source_seed,exact_seed,cap=t.CAP):
        return {a:t.request(a,source(p),Random(source_seed),Random(exact_seed),
                            Random(35 if a==t.H else 236),lambda:None,self.factories,cap)
                for a in t.ARMS}

    def test_early_paths_and_actual_repair_have_exact_final_parity(self):
        for p,s,x,route,first,final in (
            (0.,13,314,"certain-unanimous-prefix",128,128),
            (.5,16,317,"checkpoint-192",192,192),
            (.5,14,315,"checkpoint-256",256,256),
            (.5,108,409,"provisional",256,640),
        ):
            d = self.pair(p,s,x)
            t.compare_paths(d)
            for a,r in d.items():
                t.check_record(a,r)
            service = d[t.H]
            self.assertEqual((service["route"],service["first"]["physical"],service["final"]["physical"]),
                             (route,first,final))
            self.assertIsNone(d[t.P]["final"])
            self.assertEqual(d[t.P]["first"]["physical"],256)
            self.assertEqual(service["final"]["marked_sha256"],d[t.X]["final"]["marked_sha256"])

    def test_cap_does_not_erase_provisional_or_invent_an_exact_result(self):
        d = self.pair(.5,108,409,256)
        t.compare_paths(d)
        h,x = d[t.H],d[t.X]
        self.assertEqual(h["terminal"],"paid-cap-abstention")
        self.assertEqual(h["first"]["physical"],256)
        self.assertIsNone(h["final"])
        self.assertIsNone(h["changed_labels"])
        self.assertIsNone(x["first"])
        self.assertIsNone(x["final"])
        self.assertIsNone(d[t.P]["final"])
        self.assertEqual((h["logical"],h["physical"]),(x["logical"],x["physical"]))

    def test_cached_approx_uses_same_integer_rows_order_and_coins(self):
        _,table = self.factories
        for c in (0,1,31,93,127,128,129,205,224,255,256):
            marks=[(i,int(i<c)) for i in range(256)]
            Random(c).shuffle(marks)
            for k in (34,507):
                expected=t.approx.run_marked(iter(marks).__next__,lambda x:x[1],Random(k))
                actual=t.pure_cached(iter(marks).__next__,lambda x:x[1],Random(k),table)
                self.assertEqual(actual,expected)

    def test_suffix_or_final_parity_corruption_fails(self):
        d = self.pair(.5,108,409)
        d[t.X]["paid_prefixes"][-1]="0"*64
        with self.assertRaisesRegex(ValueError,"same paid chronological"):
            t.compare_paths(d)
        d = self.pair(.5,108,409)
        d[t.H]["final"]["marked_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"final marked words differ"):
            t.compare_paths(d)

    def test_cpu_mock_can_never_admit_and_completed_receipts_are_hash_bound(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"cpu"
            t.run(out,roster(),"preflight",t.mock_prep,Random,lambda:None,lambda:None,{},
                  {"holdout_reference_rows_per_context":t.OPTIONAL_REFERENCE_N},True)
            a=t.summary(out)
            self.assertFalse(a["preflight_pass"])
            self.assertIsNone(a["per_arm"][t.P]["final"])
            self.assertEqual(a["evaluator_only_physical_rows"],0)
            self.assertEqual({x["requests"] for x in a["per_arm"].values()},{32})
            f=out/"boolq-validation-0.json"
            q=json.loads(f.read_bytes())
            q["pairs"][0]["arms"][t.P]["ties"][0]=51
            f.write_bytes(t.pack(q))
            with self.assertRaisesRegex(ValueError,"timed context seal"):
                t.summary(out)

    def test_preflight_need_not_observe_a_repair_and_holdout_needs_repair_clusters(self):
        # Exact word/provenance is separate from end-to-end timing. These
        # hand-picked numbers exercise the decision layer only.
        def fake(ms):
            z={"elapsed_ns":ms*1_000_000,"physical":256}
            return {"first":z,"final":z,"terminal":"completed-exact",
                    "physical":256,"route":"checkpoint-256",
                    "changed_labels":0,"changed_marked_positions":0}
        h={"stage":"preflight","mock":False,"inputs":{},"runtime":{}}
        rows=[{"pairs":[{"arms":{t.H:fake(4),t.X:fake(4),t.P:fake(4)}} for _ in range(8)]}
              for _ in range(4)]
        for x in rows:
            for r in x["pairs"]:
                r["arms"][t.P]["final"]=None
                r["arms"][t.P]["terminal"]="approximate-only"
                r["arms"][t.P]["route"]="always-approximate"
        v=t.analyze(h,rows)
        self.assertEqual(v["per_arm"][t.H]["provisional_firsts"],0)
        self.assertTrue(v["preflight_pass"])
        h["stage"]="holdout"
        self.assertFalse(t.analyze(h,rows)["heldout_service_confirmation_pass"])

    def test_optional_evaluator_starts_only_after_all_timed_contexts(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"dependency-injection-only"
            labels=[]
            def evaluator(src,rng):
                f=json.loads((out/"timed-closed.json").read_bytes())
                self.assertEqual(set(f),{x["id"] for x in roster()[4:]})
                labels.append(True)
                return t.OPTIONAL_REFERENCE_N//2,0
            with patch.object(t,"source_reference",side_effect=evaluator):
                t.run(out,roster(),"holdout",t.mock_prep,Random,lambda:None,lambda:None,
                      {"runtime_id":"a"*64},{"anchor_6e_sha256":t.WALL_SHA,
                      "holdout_reference_rows_per_context":t.OPTIONAL_REFERENCE_N},False)
            z=t.summary(out)
            self.assertEqual(len(labels),24)
            self.assertEqual(z["fresh_band_counts_95pct_simultaneous"]["wholly_in_band"],24)
            self.assertEqual(z["evaluator_only_physical_rows"],24*8192)


if __name__=="__main__":
    unittest.main()
