"""Warm-score adjustments preserve the IPO geometry and respect filing availability."""
import unittest
from unittest.mock import patch
import numpy as np

import make_vectors as mv


class WarmScore(unittest.TestCase):
    def test_only_ownerful_stock_vectors_change(self):
        data = mv.Data()
        held, _, _ = data.snapshot(mv.CUTOFF)
        fit = (data.listed <= mv.CUTOFF) & held.any(0)
        with patch.object(mv, "blend_warm_holdings"):
            ref_managers, ref_stock = mv.fit_vectors(data, mv.CUTOFF)
        managers, stocks = mv.fit_vectors(data, mv.CUTOFF)
        np.testing.assert_array_equal(managers, ref_managers)
        np.testing.assert_array_equal(stocks[~fit], ref_stock[~fit])
        np.testing.assert_allclose(np.linalg.norm(stocks, axis=1), 1., atol=1e-14)
        self.assertGreater(np.linalg.norm(stocks[fit] - ref_stock[fit]), 0.1)

    def test_arrivals_require_a_prior_report_and_departures_require_prior_ownership(self):
        old = np.array([[1, 0, 0], [0, 0, 0]], dtype=bool)
        later = np.array([[0, 1, 0], [0, 1, 0]], dtype=bool)
        history = [(old, None, np.array([True, False])),
                   (later, None, np.array([True, True]))]
        v = mv.trading_history_signal(later, history, np.ones(3, dtype=bool))
        expected = np.array([[.45, 1.25, 0.], [0., 1., 0.]])
        expected /= np.sqrt(expected.sum(axis=1, keepdims=True))
        np.testing.assert_allclose(v, expected)
