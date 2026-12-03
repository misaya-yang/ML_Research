from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
import random
import tempfile
import unittest
from audit import ALPHA, policy_metrics, vote
from run import Question, assign, case_feature, generate_mock, parse, prompt, score_truth, question_bank

class DecisionTests(unittest.TestCase):
    def test_power_map_identity(self):
        r=random.Random(71)
        for _ in range(300):
            labels=r.choices([None,'a','b','c','d'],k=r.randrange(4,48))
            rows=[(a,int(a=='b'),4,'stop') for a in labels]
            c,b,_=vote(rows)
            if c:
                self.assertEqual(c[b]**ALPHA,max(v**ALPHA for v in c.values()))
                self.assertAlmostEqual(policy_metrics(rows)["power"][str(ALPHA)]["mode"],
                                       c[b]**ALPHA/(sum(v**ALPHA for v in c.values())+labels.count(None)))
            else:
                self.assertIsNone(b)

    def test_binary_rank_no_new_information(self):
        p,q=.53,.71
        m=lambda x:x**ALPHA/(x**ALPHA+(1-x)**ALPHA)
        self.assertLess(m(p),m(q))
        self.assertLess(m(.55),.55**ALPHA/(.55**ALPHA+2*.225**ALPHA))

    def test_parser_charges_invalid(self):
        self.assertEqual(parse("Reason.\n<final>Neutral</final>\n"),"neutral")
        self.assertIsNone(parse("Reason. <final>neutral</final> changed my mind"))
        self.assertIsNone(parse("<final>neutral</final> <final>entailment</final>"))
        self.assertIsNone(parse("The answer is neutral"))
        m=policy_metrics([(None,0,42,"length") for _ in range(4)])
        self.assertFalse(m["delivered"])
        self.assertEqual(m["tokens"],168)
        self.assertEqual(m["power"]["1.0"]["failure"],1.)

    def test_prompt_ignores_ground_truth_and_b(self):
        q=Question("uid","Here is context.","Here is the hypothesis.")
        mock=generate_mock(Question("MOCK-canary-0000", q.premise, q.hypothesis),"A")[0]
        x0=case_feature(q,{"samples":mock})
        x1=case_feature(q,{"samples":mock, "grade_forbidden":1,"B":"bad"})
        self.assertEqual(x0,x1)
        self.assertNotIn("uid",repr(prompt(q)))
        d=score_truth([q.uid],{q.uid:x0["A"]},{"B":{q.uid:{"samples":[{"label":None,"new_tokens":8,"finish":"length"}
                      for _ in range(4)],"prefill_tokens_per_prompt":5}}},{q.uid:x0})[q.uid]
        self.assertEqual((d["A"],d["B"],d["B_alone"],d["B_new"],d["B_prefill_token_replica_charge"]),(1,1,0,32,20))

    def test_equal_budget_and_disjoint(self):
        dev,_=question_bank("dev",True); test,_=question_bank("holdout",True)
        self.assertFalse(set(dev)&set(test))
        vals={q.uid:{m:i for m in ["hash","low_top1","low_margin","high_entropy","learned_error","q_alpha","learned_gain"]}
              for i,q in enumerate(dev)}
        self.assertEqual({len(q) for q in assign(vals).values()},{29})

if __name__=="__main__":
    unittest.main()
