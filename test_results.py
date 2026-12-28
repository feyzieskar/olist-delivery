"""Regression checks for the published snapshot, using aggregate files only."""

import unittest
from pathlib import Path

import pandas as pd


def read(name):
    return pd.read_csv(f"results/{name}.csv")


class AnalysisTests(unittest.TestCase):
    def test_audit(self):
        audit = read("audit")
        self.assertEqual(audit.orders.sum(), 99441)
        self.assertEqual(audit.iloc[-1].orders, 89852)

    def test_reconciliation(self):
        for name in ["timing", "delay", "months", "states", "cube"]:
            d = read(name)
            self.assertEqual(d.orders.sum(), 89852)
            self.assertEqual(d.rated.sum(), 89230)
            self.assertEqual(d.late_count.sum(), 6138)
            self.assertEqual(d.low.sum(), 11624)
            self.assertTrue((d.low <= d.rated).all())
            self.assertTrue((d.rated <= d.orders).all())
            self.assertAlmostEqual(d.goods_brl.sum(), 12341201.31, places=2)

    def test_timing(self):
        s = read("sensitivity")
        self.assertEqual(s.late_n[0] - s.late_n[1], 4291)
        self.assertTrue((s.lower < s.gap).all() and (s.gap < s.upper).all())

    def test_capacity(self):
        d = read("backtest")
        self.assertEqual(d.groupby(["period", "budget"]).flagged.nunique().max(), 1)
        for _, g in d.groupby(["method", "budget"]):
            for k in ["orders", "late", "flagged", "hits"]:
                self.assertEqual(g.iloc[0][k], g.iloc[1:][k].sum())
        self.assertTrue((d.hits <= d.late).all())

    def test_dashboard(self):
        page = Path("docs/index.html").read_text()
        for key in ["cube", "backtest", "sensitivity"]:
            self.assertNotIn(f"__{key}__", page)
        self.assertNotIn("order_id", page)
