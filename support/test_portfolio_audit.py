"""Regression checks for date-bounded sources and causal security matching."""
import json
import unittest
from urllib.parse import parse_qs, urlsplit

import pandas as pd

from support.collect_portfolios import CUTOFF, filing_hits, match_ipo_issuers, supplied_match_dates
from make_vectors import Data


class PortfolioAudit(unittest.TestCase):
    def test_search_rejects_late_window_and_response(self):
        def fetch(url):
            params = parse_qs(urlsplit(url).query)
            self.assertEqual(params["ciks"], ["0000000123"])
            self.assertEqual(params["enddt"], [CUTOFF])
            return json.dumps({"hits": {"hits": [{"_source": {
                "file_date": "2026-03-03", "ciks": ["0000000123"]
            }}], "total": {"value": 1}}})
        with self.assertRaisesRegex(ValueError, "requested dates"):
            list(filing_hits("13F-HR", "2025-01-01", CUTOFF, 123, fetch=fetch))
        with self.assertRaisesRegex(ValueError, "Invalid SEC filing window"):
            list(filing_hits("13F-HR", "2025-01-01", "2026-03-03", 123, fetch=fetch))

    def test_supplied_match_requires_both_reports_to_be_public(self):
        holdings = pd.DataFrame([["m", "2025-03-31", 123, "2025-05-01"]],
                                columns=["manager_id","quarter_end","value_usd","filing_date"])
        full = pd.DataFrame([["m", "2025-03-31", "cusip", 123, "2025-05-20"]],
                            columns=["manager_id","quarter_end","cusip","value","filing_date"])
        self.assertEqual(supplied_match_dates(full, holdings).at["cusip"], "2025-05-20")

    def test_issuer_match_rejects_old_security_and_ambiguous_name(self):
        full = pd.DataFrame([
            ["old", "Other Company", "2025-02-01", "2024-12-31"],
            ["old", "North Hill Inc", "2025-08-01", "2025-06-30"],
            ["new", "North Hill", "2025-08-01", "2025-06-30"],
            ["alias", "CLAR LTD", "2025-08-01", "2025-06-30"],
            ["alias", "Clear Window Company", "2025-11-01", "2025-09-30"],
            ["ambiguous", "South Hill Corp", "2025-11-01", "2025-09-30"],
            ["shared", "East River Clearing", "2025-11-01", "2025-09-30"],
        ], columns=["cusip","issuer","filing_date","quarter_end"])
        catalog = pd.DataFrame([
            [1, "North Hill Corp", "2025-04-15"],
            [2, "Clear Window LLC", "2025-04-15"],
            [3, "South Hill Partners", "2025-04-15"],
            [4, "South Hill Advisors", "2025-04-15"],
            [5, "East River Pharma", "2025-04-15"],
        ], columns=["cik","name","date"])
        matched = match_ipo_issuers(full,catalog).set_index("cusip")
        self.assertEqual(set(matched.index), {"new","alias"})
        self.assertEqual(matched.at["alias","ipo_match_date"],"2025-11-01")

    def test_holding_cannot_use_an_alias_matched_later(self):
        data = Data.__new__(Data)
        data.ipo_positions = pd.DataFrame([["2025-07-01","2025-09-30","2025-06-30","2025-05-13"]],
                                          columns=["publication_date","ipo_match_date","quarter_end","ipo_date"])
        self.assertTrue(data.recent_ipo_positions("2025-08-29").empty)
        self.assertEqual(len(data.recent_ipo_positions("2025-09-30")),1)
