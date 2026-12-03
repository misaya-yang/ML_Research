import math
from pathlib import Path
import random
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from dataset import visible_word,mock_public
from protocol import MICRO,SCORED,ALPHA,MOCK_REPS,load
from samplers import Oracle,suggest
from run import run
from analyze import evaluate

class Tiny:
    def __init__(self):self.r=random.Random(49681)
    def clock(self):return 0.0
    def batch(self,n):
        ans=[]
        for _ in range(n):
            u=self.r.randrange(20)
            # 1/10 invalid. Of valid, A has p=2/3 with four modes, B p=1/3
            # with only one; p(chunk=Bt)>p(any At). Sharpens different ways.
            if u<2:x=(0,0,0,0)
            elif u<14:x=(1,(u-2)%4,0,0)
            else:x=(2,0,0,0)
            ans.append(x)
        return ans
    def words(self,xs):return [{0:None,1:'river',2:'oak'}[x[0]] for x in xs]

class Tests(unittest.TestCase):
    def test_word(self):
        good={' River, here':'river',' "River"':'river',' LONE-SOME!':'lone-some'," oak's crown":"oak's",'“river”.':'river'}
        bad=[' river',' ri',' river-blue',' river9 here',' riveré.',' river- than',' river é',' example_.',' .Oak,']
        for x,w in good.items():self.assertEqual(visible_word(x),w)
        for x in bad:
            if x==' river é':continue # Unicode whitespace is a true boundary.
            self.assertIsNone(visible_word(x),x)
        self.assertEqual(visible_word(' Po',closed_by_eos=True),'po')
        self.assertEqual(visible_word(' river é'),'river')

    def test_valid_iid_fifo(self):
        b=Tiny();o=Oracle(b,'word',MICRO,0)
        x=suggest(o,random.Random(6),'empirical',70,2.75)
        self.assertIn(x,('oak','river'));self.assertEqual(o.physical,2*MICRO)
        self.assertEqual(o.raw,70);self.assertGreaterEqual(o.valid,1)
        self.assertGreaterEqual(o.valid_generated,o.valid)
        self.assertEqual(o.words[x],x)

    def test_action_flip_and_mark(self):
        N=6500;a=float(ALPHA)
        back=Tiny();r=random.Random(529)
        obs={};tags=Counter()
        for m in ('chunk','word'):
            counts=Counter()
            for _ in range(N):
                o=Oracle(back,m,MICRO,0)
                x=suggest(o,r,'stopped',MICRO,None)
                counts[o.words[x]]+=1
                if m=='word' and x=='river':tags[o.marks[x][1]]+=1
            obs[m]=counts['river']/N
        ideal_word=2**a/(1+2**a)
        ideal_chunk=4/(4+2**a)
        self.assertAlmostEqual(obs['word'],ideal_word,delta=.027)
        self.assertAlmostEqual(obs['chunk'],ideal_chunk,delta=.030)
        self.assertGreater(obs['word']-obs['chunk'],.4)
        self.assertEqual(set(tags),set(range(4)))
        for h in tags.values():self.assertAlmostEqual(h/sum(tags.values()),.25,delta=.025)

    def test_end_to_end_resume_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as s,redirect_stdout(StringIO()):
            d=Path(s)
            for stage,expected in [('canary',16),('dev',392),('holdout',192)]:
                part=run(d,stage,'L',True,limit=1)
                self.assertLess(part['n'],expected)
                self.assertFalse((d/f'{stage}-complete.json').exists())
                actual=run(d,stage,'L',True)
                self.assertEqual(actual['n'],expected)
            payload=evaluate(d,repeats=200)
            self.assertFalse(payload['decision']['expand_xl'])
            self.assertTrue((d/'REPORT.md').is_file())
            self.assertEqual(payload['rows'],192)
            # Verify files and integrity on resumes, not merely count them.
            f=next((d/'cells').glob('holdout-*.json'))
            data=load(f); f.write_text(f.read_text().replace(data['runtime_id'],'CORRUPTED'))
            with self.assertRaisesRegex(ValueError,'corrupt receipt'):
                run(d,'holdout','L',True)
if __name__=='__main__':
    unittest.main()
