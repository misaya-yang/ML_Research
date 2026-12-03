import gzip, json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import common
import exp5_llm_generate as generate
import exp5_llm_replay as replay

class Integration(unittest.TestCase):
    def test_resume_after_torn_line(self):
        with tempfile.TemporaryDirectory() as d:
            s=common.Store(d,"smoke")
            s.put("first",{"n":1})
            with s.path.open("ab") as f: f.write(b'{"torn:')
            r=common.Store(d,"smoke")
            self.assertEqual(set(r.done),{"first"})
            r.put("second",{"n":2})
            self.assertEqual(set(common.Store(d,"smoke").done),{"first","second"})

    def test_manifests_and_smoke_passthrough(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            for tier, count in [("paper",7),("extreme",160)]:
                a=SimpleNamespace(plan=tier,out=d,include_gpqa=False)
                generate.plan(a)
                m=path/f"manifest_{tier}.json"
                j=json.loads(m.read_text())
                self.assertEqual(len(j["jobs"]),count)
                self.assertFalse(any("gpqa" in r["job"] for r in j["jobs"]))
            a=SimpleNamespace(manifest=m,out=d,include_gpqa=False,worker=0,workers=1,
                              gpu_mem=.9,requests_per_call=512,limit=4,keep_text=False)
            with patch.object(generate.subprocess,"run",return_value=SimpleNamespace(returncode=0)) as sub:
                generate.run_manifest(a)
                self.assertTrue(all("--limit" in c.args[0] and c.args[0][-1]=="4" for c in sub.call_args_list))

    def test_reject_incomplete_and_duplicate_indices(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"qwen7b/math500"
            path.mkdir(parents=True)
            f=path/"q.jsonl.gz"
            for indices, regex in [(range(86),"contiguous"), ([0,0],"duplicate")]:
                with gzip.open(f,"wt") as h:
                    for i in indices:h.write(json.dumps({"pid":"q","idx":i,"label":"a"})+"\n")
                with self.assertRaisesRegex(ValueError,regex): replay.load_pools([d],[],"paper")
            with gzip.open(f,"wt") as h:
                for i in range(128):h.write(json.dumps({"pid":"q","idx":i,"label":"a"})+"\n")
            pools=replay.load_pools([d],[],"paper")
            self.assertEqual(len(pools["qwen7b_math500"]["q"]),87)
            with self.assertRaisesRegex(ValueError,"complete pools"):replay.validate_table3_pools(pools)
if __name__=="__main__": unittest.main()
