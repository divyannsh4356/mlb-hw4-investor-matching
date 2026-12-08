"""Data invariants and adversarial checks for chronology and query independence."""
from pathlib import Path
import unittest

from support.evaluate import FOLDS
from make_vectors import CUTOFF, Data, FINAL, fit_vectors, unit
import numpy as np
import pandas as pd


class Dates(unittest.TestCase):
    def setUp(self):
        self.data = Data()

    def test_cold_issuer_coverage_and_scores(self):
        d = self.data
        listings = d.companies.status == "ipo_2026"
        docs = d.external.reindex(d.ids).loc[listings]
        self.assertEqual(len(docs),44)
        self.assertTrue(docs.sic.str.fullmatch(r"\d{4}").all())
        self.assertTrue((docs.text.str.split().str.len() >= 100).all())
        if "business" in docs:
            self.assertTrue((docs.business.str.len()>100).all())
            from support.encode_filings import MODELS
            for name,(_,revision) in MODELS.items():
                self.assertTrue(docs[name+"_revision"].eq(revision).all())
                self.assertTrue(np.isfinite(np.stack(docs[name])).all())
        held,_,_ = d.snapshot(CUTOFF)
        recent = (d.companies.status == "ipo_2025H2").to_numpy() & ~held.any(0)
        self.assertGreater(recent.sum(),0)
        a,b = fit_vectors(d,CUTOFF,FINAL)
        cold = recent | listings.to_numpy()
        self.assertTrue(np.isfinite(b[cold]).all())
        self.assertTrue((np.linalg.norm(b[cold],axis=1)>0).all())
        scores=unit(a) @ unit(b[cold]).T
        self.assertTrue((np.ptp(scores,axis=0)>1e-10).all())
        self.assertEqual(len(np.unique(b[recent],axis=0)),recent.sum())
        self.assertEqual(len(np.unique(b[listings.to_numpy()],axis=0)),listings.sum())

    def test_source_keys_and_cutoffs(self):
        d = self.data
        self.assertTrue((d.f.filing_date > d.f.quarter_end).all())
        joined = d.h.merge(d.f, on=["manager_id","quarter_end","filing_date"], validate="many_to_one")
        self.assertEqual(len(joined),len(d.h))
        self.assertTrue((d.h.quarter_end <= "2025-12-31").all())
        self.assertFalse(d.h.stock_id.isin(d.ids[d.listed > CUTOFF]).any())
        self.assertTrue((d.f.filing_date <= CUTOFF).all())
        self.assertEqual(len(d.external),len(d.ids))
        self.assertLess(Path("external.parquet").stat().st_size,100_000_000)
        if not d.covers.empty:
            c = d.covers.merge(d.f, on=["manager_id","quarter_end"], validate="many_to_one")
            self.assertEqual(len(c),len(d.covers))
            self.assertTrue((c.publication_date == c.filing_date).all())
            self.assertTrue((c.quarter_end <= "2025-09-30").all())
            self.assertTrue(c.source.str.endswith("/primary_doc.xml").all())
            self.assertFalse(c.duplicated(["manager_id","quarter_end"]).any())

    def test_later_filings_and_out_of_window_text_cannot_change_scores(self):
        d = self.data
        fold = FOLDS[0]
        def scores():
            a,b = fit_vectors(d, fold.date, FINAL, fold.end)
            return unit(a) @ unit(b).T
        expected = scores()
        d.h = d.h[d.h.filing_date <= fold.date]
        d.f = d.f[d.f.filing_date <= fold.date]
        late = d.companies.listing_date > fold.end
        d.external.loc[late, ["text","sic","office","form"]] = "altered future data"
        d.dec.loc[:, "total_value_usd_dec2025"] = 1
        if not d.covers.empty:
            d.covers = d.covers[d.covers.publication_date <= fold.date]
        d.kernels.clear()
        np.testing.assert_allclose(scores(),expected, atol=1e-14,rtol=0)

    def test_query_independence(self):
        d = self.data
        a,b = fit_vectors(d,CUTOFF,FINAL)
        j = d.ids[-1]
        d.external.loc[j,["text","sic","office","form"]] = "unrelated test input"
        d.kernels.clear()
        c,e = fit_vectors(d,CUTOFF,FINAL)
        np.testing.assert_allclose(a,c,rtol=0,atol=1e-13)
        np.testing.assert_allclose(b[:-1],e[:-1],rtol=0,atol=1e-13)

    def test_full_13f_reports_after_decision_date_are_ignored(self):
        d = self.data
        fold = FOLDS[0]
        def scores():
            a,b = fit_vectors(d, fold.date, FINAL, fold.end)
            return unit(a) @ unit(b).T
        expected = scores()
        for name in ("positions", "ipo_positions"):
            frame = getattr(d, name)
            late = frame.publication_date > fold.date
            self.assertTrue(late.any())
            frame.loc[late, "cusip"] = "ALTERED"
            frame.loc[late, "manager_id"] = d.managers[0]
        d.kernels.clear()
        np.testing.assert_allclose(scores(), expected, atol=1e-14, rtol=0)
        self.assertTrue((d.ipo_positions.ipo_date <= d.ipo_positions.quarter_end).any())


    def test_manager_without_full_report_gets_average_ipo_appetite(self):
        d = self.data
        missing = ~d.reported(CUTOFF)
        self.assertTrue(missing.any())
        history = d.ipo_history(CUTOFF)
        self.assertTrue((history[missing] == 0).all())
        self.assertAlmostEqual(history[~missing].mean(), 0, places=6)
        self.assertTrue((d.other_holdings(CUTOFF)[missing] == 0).all())

    def test_exact_prospectus_provenance_and_no_target_issuers(self):
        d = self.data
        prior = d.ipo_positions
        self.assertTrue(prior.ipo_accession.str.fullmatch(r"\d{10}-\d{2}-\d{6}").all())
        self.assertTrue(prior.header_source.str.startswith("https://www.sec.gov/Archives/edgar/data/").all())
        self.assertTrue(all(accession.replace("-", "") in url
                            for accession,url in zip(prior.ipo_accession,prior.header_source)))
        self.assertTrue((prior.ipo_date <= prior.quarter_end).all())
        self.assertTrue((prior.ipo_match_date <= CUTOFF).all())
        for fold in FOLDS:
            held_out = d.companies[d.companies.listing_date.between(fold.start,fold.end)]
            self.assertFalse(d.recent_ipo_positions(fold.date).ipo_cik.isin(held_out.sec_cik).any())
        target = d.companies[d.companies.status == "ipo_2026"]
        self.assertFalse(prior.ipo_cik.isin(target.sec_cik).any())


if __name__ == "__main__":
    unittest.main()

