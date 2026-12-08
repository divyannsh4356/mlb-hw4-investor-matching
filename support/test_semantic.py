"""Check frozen semantic features, query independence, and the historical date boundary."""
import unittest

import numpy as np

from make_vectors import CUTOFF, E5_REVISION, Data, fit_vectors


class SemanticDates(unittest.TestCase):
    def test_frozen_embeddings_and_coverage(self):
        d = Data()
        rows = d.external
        self.assertEqual(np.stack(rows.e5_embedding).shape, (197, 1024))
        self.assertTrue(np.isfinite(np.stack(rows.e5_embedding)).all())
        self.assertTrue(rows.e5_revision.eq(E5_REVISION).all())
        self.assertTrue(rows.loc[d.companies.status.eq("ipo_2026"), "e5_usable"].all())

    def test_historical_fit_ignores_features_beyond_the_query_window(self):
        d = Data()
        end = "2025-09-30"
        before = fit_vectors(d, "2025-05-30", through=end)
        for sid in d.companies.index[d.companies.listing_date > end]:
            d.external.at[sid, "e5_embedding"] = np.full(1024, 10.0)
        d.kernels.clear()
        after = fit_vectors(d, "2025-05-30", through=end)
        for a, b in zip(before, after):
            np.testing.assert_allclose(a, b, atol=1e-13, rtol=0)

    def test_each_ipo_embedding_affects_only_its_own_vector(self):
        d = Data()
        a, b = fit_vectors(d, CUTOFF)
        d.external.at[d.ids[-1], "e5_embedding"] = np.ones(1024)
        d.kernels.clear()
        modified_a, modified_b = fit_vectors(d, CUTOFF)
        np.testing.assert_allclose(a, modified_a, atol=1e-13, rtol=0)
        np.testing.assert_allclose(b[:-1], modified_b[:-1], atol=1e-13, rtol=0)
        self.assertGreater(np.max(np.abs(b[-1] - modified_b[-1])), 1e-6)
