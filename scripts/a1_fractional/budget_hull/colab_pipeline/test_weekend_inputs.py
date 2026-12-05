"""No network or private texts; validate restore, fork-free controls and split isolation."""
import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
from restore_calm_panel import canonical,digest,load_panel
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from high_k_architectures import holdout_paths
class TestWeekend(unittest.TestCase):
    def test_restore_canonical_and_refuse_wrong_source(self):
        raw=canonical({'text':'One river'})+canonical({'text':'Two clouds'})
        items=[dict(id=f'lambada-{j:05d}',prompt_sha256=digest(t.encode())) for j,t in enumerate(('One','Two'))]
        expect=canonical(dict(holdout=[dict(i,prompt=t) for i,t in zip(items,('One','Two'))]))
        idx=dict(dataset_sha256=digest(raw),panels={'holdout':items},panel_sha256=digest(expect))
        self.assertEqual(load_panel(raw,idx),expect)
        with self.assertRaises(ValueError):load_panel(raw+b' ',idx)
        idx['panels']['holdout'][0]=dict(items[0],prompt_sha256='bad reference')
        with self.assertRaises(ValueError):load_panel(raw,idx)
    def test_high_k_never_selects_dev(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for split in ('dev','holdout'):np.savez(root/(split+'.npz'),split=split)
            self.assertEqual([p.stem for p in holdout_paths(root)],['holdout'])
if __name__=='__main__':unittest.main()
