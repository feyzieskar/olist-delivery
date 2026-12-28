"""Rebuild embedded Power Query snapshots from the order model and backtest."""

import base64
import json
import re
import sys
import zlib
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import prepare  # noqa: E402


def inputs():
    d = prepare()
    d["post"] = (d.rated.eq(1) & (d.answered >= d.delivered)).astype(int)
    d["post_low"] = d.post * d.low
    d["year"] = d.month.str[:4]
    d["status"] = d.late.map({0: "On time", 1: "Late"})
    d["ordinal"] = d.band.cat.codes + 1
    delivery = (
        d.groupby(
            ["year", "month", "destination", "status", "band", "ordinal"], observed=True
        )
        .agg(
            orders=("late", "size"),
            late_count=("late", "sum"),
            rated=("rated", "sum"),
            low=("low", "sum"),
            post=("post", "sum"),
            post_low=("post_low", "sum"),
            goods=("value_brl", "sum"),
        )
        .reset_index()
    )
    delivery.goods = delivery.goods.round(2)
    assert delivery.orders.sum() == 89852 and delivery.post.sum() == 84763
    assert delivery.loc[delivery.status == "Late", "post_low"].sum() == 342
    b = pd.read_csv("results/backtest.csv")
    q = (
        b[b.period != "overall"]
        .pivot(
            index=["period", "budget"],
            columns="method",
            values=["orders", "late", "flagged", "hits"],
        )
        .reset_index()
    )
    queue = pd.DataFrame(
        {
            "month": q["period"],
            "capacity": q["budget"].map("{:.0%}".format),
            "rank": (100 * q["budget"]).round().astype(int),
            "orders": q.orders.model,
            "late": q.late.model,
            "checks": q.flagged.model,
            "model": q.hits.model,
            "rule": q.hits.shortest,
        }
    )
    assert queue.loc[queue.capacity == "10%", "model"].sum() == 65
    return {"Delivery": delivery, "Queue": queue}


def encode(frame):
    rows = frame.values.tolist()
    raw = json.dumps(rows, separators=(",", ":"), allow_nan=False).encode()
    compressed = zlib.compress(raw, 9)[2:-4]
    assert json.loads(zlib.decompress(compressed, -15)) == rows
    return base64.b64encode(compressed).decode()


if __name__ == "__main__":
    for name, frame in inputs().items():
        file = HERE / "Olist.SemanticModel" / "definition" / "tables" / f"{name}.tmdl"
        text = file.read_text()
        assert re.findall(r"sourceColumn: (\w+)", text) == list(frame.columns)
        text, count = re.subn(
            r'Binary.FromText\("[^"]*"',
            lambda m: 'Binary.FromText("' + encode(frame) + '"',
            text,
        )
        assert count == 1
        file.write_text(text)
        print(name, len(frame))
