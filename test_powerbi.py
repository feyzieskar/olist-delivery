"""Offline checks of the embedded snapshots, page layouts and field references."""

import base64
import json
import re
import unittest
import zlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent / "powerbi"
PAGES = ROOT / "Olist.Report/definition/pages"
TABLES = ROOT / "Olist.SemanticModel/definition/tables"


def snapshot(name):
    text = (TABLES / f"{name}.tmdl").read_text()
    payload = re.search(r'Binary.FromText\("([^"]+)', text)[1]
    rows = json.loads(zlib.decompress(base64.b64decode(payload), -15))
    return pd.DataFrame(rows, columns=re.findall(r"sourceColumn: (\w+)", text))


class PowerBITests(unittest.TestCase):
    def test_delivery(self):
        d = snapshot("Delivery")
        reference = pd.read_csv(ROOT.parent / "results/cube.csv")
        keys = ["month", "destination", "band"]
        self.assertEqual(len(d), len(reference))
        check = reference.merge(d, on=keys, validate="1:1", suffixes=("_csv", ""))
        self.assertEqual(len(check), len(reference))
        for c in ("orders", "late_count", "rated", "low", "post", "post_low"):
            self.assertTrue(check[c].eq(check[c + "_csv"]).all())
        self.assertTrue((check.goods - check.goods_brl).abs().lt(0.005).all())
        self.assertEqual(d.post.sum(), 84763)
        self.assertEqual(d.loc[d.status == "Late", "post"].sum(), 1702)
        self.assertEqual(d.loc[d.status == "Late", "post_low"].sum(), 342)

    def test_queue(self):
        q = snapshot("Queue")
        reference = pd.read_csv(ROOT.parent / "results/backtest.csv")
        self.assertEqual(len(q), 6)
        for row in reference.itertuples():
            selected = q[q.capacity == f"{row.budget:.0%}"]
            if row.period != "overall":
                selected = selected[selected.month == row.period]
            for field, value in [
                ("checks", row.flagged),
                ("orders", row.orders),
                ("late", row.late),
                (row.method if row.method == "model" else "rule", row.hits),
            ]:
                self.assertEqual(selected[field].sum(), value)

    def test_layout_and_bindings(self):
        pages = json.loads((PAGES / "pages.json").read_text())["pageOrder"]
        self.assertEqual(len(set(pages)), 4)
        for page, expected in zip(pages, [13, 12, 13, 13], strict=True):
            bounds = json.loads((PAGES / page / "page.json").read_text())
            boxes = []
            for file in (PAGES / page).glob("visuals/*/visual.json"):
                item = json.loads(file.read_text())
                self.assertEqual(item["name"], file.parent.name)
                p = item["position"]
                x, y = p["x"], p["y"]
                right, bottom = x + p["width"], y + p["height"]
                self.assertTrue(
                    0 <= x < right <= bounds["width"]
                    and 0 <= y < bottom <= bounds["height"]
                )
                for a, b, c, d in boxes:
                    self.assertTrue(right <= a or bottom <= b or c <= x or d <= y)
                boxes.append((x, y, right, bottom))
                query = item["visual"].get("query", {})
                for role in query.get("queryState", {}).values():
                    for projection in role["projections"]:
                        ((kind, field),) = projection["field"].items()
                        table = field["Expression"]["SourceRef"]["Entity"]
                        name = field["Property"]
                        self.assertEqual(projection["queryRef"], f"{table}.{name}")
                        self.assertIn(
                            f"{kind.lower()} '{name}'",
                            (TABLES / f"{table}.tmdl").read_text(),
                        )
            self.assertEqual(len(boxes), expected)
