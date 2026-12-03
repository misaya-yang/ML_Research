import unittest
import numpy as np
from gapcore import DraftVocab, measure_context
from measure_gap import bootstrap_ci

class TestAudit(unittest.TestCase):
    def test_pruned_branch_cannot_be_silently_dropped_from_upper(self):
        tb = [b'a', b'ab', b'b', b'x']
        p = {b'a': .2, b'ab': .8}
        def draft(ids):
            if not ids: return np.array([.6, 0., 0., .4])
            return np.array([0., 0., .5, .5])
        v = DraftVocab(tb)
        complete = measure_context(p, draft, v, tb, cover=1, prune=0)
        pruned = measure_context(p, draft, v, tb, cover=1, prune=.7)
        self.assertAlmostEqual(pruned['cut'], .6)
        self.assertAlmostEqual(complete['slrsK'], .5)
        self.assertAlmostEqual(pruned['slrsK'], .2)
        self.assertLess(pruned['slrsK']+pruned['tail'], complete['slrsK'])
        self.assertGreaterEqual(pruned['slrs_upper'], complete['slrsK'])
        self.assertGreaterEqual(pruned['alpha_upper'], complete['alphaK'])
        self.assertLessEqual(pruned['alphaK'], complete['alphaK'])

    def test_bootstrap_clusters(self):
        self.assertIsNone(bootstrap_ci([0., 1.], [1,1]))
        self.assertEqual(bootstrap_ci([0., 0., 1., 1.], [1,1,2,2]), [0.,1.])
