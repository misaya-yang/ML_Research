import argparse,json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import long_run as l

class LongTests(unittest.TestCase):
    def test_phase_requires_durable_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch.object(l,'run',return_value=0):
                self.assertFalse(l.phase(sys.executable,root,'decisions','dev',time.time()+30,True))
            wrapper=root/'queue/decisions-dev.json'
            self.assertEqual(l.load(wrapper)['state'],'incomplete')
            receipt=root/'decisions/dev/stage_done.json'
            def fresh(*a,**k):
                l.save(receipt,{'stage':'dev','expected':2})
                return 0
            with patch.object(l,'run',side_effect=fresh) as r:
                self.assertTrue(l.phase(sys.executable,root,'decisions','dev',time.time()+30,True))
                self.assertTrue(l.phase(sys.executable,root,'decisions','dev',time.time()+30,True))
                self.assertEqual(r.call_count,1)
    def test_cutoff(self):
        with tempfile.TemporaryDirectory() as d, patch.object(l,'run') as r:
            self.assertFalse(l.phase(sys.executable,Path(d),'calm_quality','canary',time.time()-1,True))
            r.assert_not_called()
    def test_receipt_has_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            l.save(root/'dev-complete.json',{'stage':'holdout','n':3})
            self.assertIsNone(l.find_receipt(root,'dev'))
if __name__=='__main__':unittest.main()
