import unittest

import numpy as np
from support.metrics import auc, listing_tests, new_holdings


class Metrics(unittest.TestCase):
    def test_auc_tie_and_monotonicity(self):
        x = np.array([3, 2, 2, 1.])
        y = np.array([1, 0, 1, 0], bool)
        self.assertEqual(auc(x, y), .875)
        self.assertEqual(auc(x**3, y), .875)
        self.assertTrue(np.isnan(auc(x, y | True)))

    def test_listing_threshold_pair_intersection_and_ties(self):
        ha = np.array([1, 1, 1, 0, 0, 0, 1], bool)
        hb = np.array([0, 0, 0, 1, 1, 1, 0], bool)
        filed = np.ones(7, bool)
        fb = filed.copy()
        fb[-1] = False
        labels = {0: (ha, filed), 1: (hb, fb), 2: (ha, hb)}
        x = np.stack([ha, hb, ha], axis=1).astype(float)
        x[-1, 0] = -10
        one, two = listing_tests(x, labels)
        self.assertEqual(one, {0: .75, 1: 1.})
        self.assertEqual(two, {(0, 1): 1.})
        self.assertEqual(listing_tests(x * 0, labels)[1], {(0, 1): .5})
        self.assertEqual(listing_tests(-x, labels)[1], {(0, 1): 0.})

    def test_new_holders_exclusions_quartiles_minimum_and_weighting(self):
        # First 16 stocks pass. Last three fail action, listing and holder count.
        n = 19
        before = np.zeros((9, n), bool)
        after = before.copy()
        after[1:4] = True
        after[0, [0, 4, 9, 13, 16, 17, 18]] = True
        before[0, 14:16] = True
        after[3, 18] = False
        after[0, 18] = False
        after[8] = True
        filed = np.arange(9) < 8
        traded = np.arange(n) != 17
        actions = np.arange(n) == 16
        scores = np.tile(-np.arange(n), (9, 1))
        result, cells = new_holdings(scores, before, after, filed, traded, actions)
        self.assertEqual(set(cells), {(0, 0), (0, 1), (0, 2)})
        self.assertAlmostEqual(result[0], (1 + 1 + 2/3) / 3)

    def test_pair_macro_average_matches_manual_enumeration(self):
        owned = np.array([[1,1,0], [1,0,1], [1,0,0], [0,1,0],
                          [0,0,1], [0,0,1], [0,1,1], [0,0,0]],bool)
        scores = np.arange(24).reshape(8,3) % 5
        reports = np.ones_like(owned)
        reports[2,2] = False
        outcomes = {j:(owned[:,j],reports[:,j]) for j in range(3)}
        singles,pairs = listing_tests(scores,outcomes)
        self.assertEqual(len(singles),3)
        for (a,b), result in pairs.items():
            credit = []
            for i in range(8):
                for j in range(8):
                    if (reports[[i,j]][:,[a,b]].all() and owned[i,a] and not owned[i,b]
                            and owned[j,b] and not owned[j,a]):
                        diff = scores[i,a]+scores[j,b]-scores[i,b]-scores[j,a]
                        credit.append(1 if diff > 0 else .5 if diff == 0 else 0)
            self.assertEqual(result,np.mean(credit))

    def test_averaging_groups_then_investors(self):
        x = np.tile(np.arange(16), (6, 1))
        before = np.zeros_like(x, dtype=bool)
        after = before.copy()
        after[2:5] = True
        after[0, [3, 4]] = True
        after[1, 3] = True
        r, _ = new_holdings(x, before, after, np.ones(6, bool),
                            np.ones(16, bool), np.zeros(16, bool))
        self.assertEqual(r, {0: .5, 1: 1.})
        self.assertEqual(np.mean(list(r.values())), .75)


if __name__ == "__main__":
    unittest.main()

