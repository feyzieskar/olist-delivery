"""Run from the repository root. No order-level results leave data/."""

import hashlib
import io
import subprocess
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

OUT = Path("results")
OUT.mkdir(exist_ok=True)
URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"


def acquire():
    Path("data").mkdir(exist_ok=True)
    archive = None
    for line in Path("checksums.txt").read_text().splitlines():
        digest, name = line.split()
        path = Path(name)
        if not path.exists():
            if archive is None:
                archive = zipfile.ZipFile(
                    io.BytesIO(
                        subprocess.check_output(["curl", "-fsSL", "--retry", "3", URL])
                    )
                )
            path.write_bytes(archive.read(path.name))
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(
                f"Source changed: {name}. Check Kaggle version before proceeding."
            )


def save(name, frame):
    frame.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6f")


def prepare():
    acquire()
    db = duckdb.connect()
    db.execute(Path("orders.sql").read_text())
    raw = db.sql("SELECT * FROM orders ORDER BY order_id").df()
    assert len(raw) == 99441 and raw.order_id.is_unique
    save("audit", raw.groupby("cohort").size().reset_index(name="orders"))
    d = raw.loc[raw.cohort.eq("05 Included")].copy()
    assert d.score.dropna().between(1, 5).all()
    assert (
        d[["items", "freight", "source_state", "value_brl", "buyer"]]
        .notna()
        .all()
        .all()
    )
    d["late"] = d.delay.gt(0).astype(int)
    d["low"] = d.score.le(2).fillna(False).astype(int)
    d["rated"] = d.score.notna().astype(int)
    d["post"] = (d.rated.eq(1) & (d.answered >= d.delivered)).astype(int)
    d["post_low"] = d.post * d.low
    d["month"] = d.purchased.dt.strftime("%Y-%m")
    d["band"] = pd.cut(
        d.delay,
        [-np.inf, -1, 0, 2, 5, 10, np.inf],
        labels=["Early", "On date", "1–2", "3–5", "6–10", "11+"],
    )
    return d


def summarize(d, keys):
    g = (
        d.groupby(keys, observed=True)
        .agg(
            orders=("late", "size"),
            late_count=("late", "sum"),
            rated=("rated", "sum"),
            low=("low", "sum"),
            goods_brl=("value_brl", "sum"),
            post=("post", "sum"),
            post_low=("post_low", "sum"),
        )
        .reset_index()
    )
    if "destination" not in keys or "band" not in keys:
        g = g.drop(columns=["post", "post_low"])
    g["late_rate"] = g.late_count / g.orders
    g["low_rate"] = g.low / g.rated
    return g


def sensitivity(d):
    r = d[d.rated.eq(1)]
    rows = []
    for label, f in [
        ("All rated", r),
        ("Answered on or after receipt", r[r.answered >= r.delivered]),
        ("Single response", r[r.responses.eq(1)]),
        (
            "One order per buyer",
            r.sort_values(["purchased", "order_id"]).drop_duplicates("buyer"),
        ),
    ]:
        a, b = [f.loc[f.late.eq(i), "low"] for i in [0, 1]]
        gap = b.mean() - a.mean()
        se = np.sqrt(a.var() / len(a) + b.var() / len(b))
        rows.append(
            [
                label,
                len(a),
                len(b),
                a.mean(),
                b.mean(),
                gap,
                gap - 1.96 * se,
                gap + 1.96 * se,
            ]
        )
    save(
        "sensitivity",
        pd.DataFrame(
            rows,
            columns=[
                "sample",
                "on_time_n",
                "late_n",
                "on_time_low",
                "late_low",
                "gap",
                "lower",
                "upper",
            ],
        ),
    )
    # Compare within exact elapsed calendar days and purchase quarter.
    cells = (
        r.groupby([r.purchased.dt.to_period("Q"), "duration", "late"])
        .low.agg(["size", "mean"])
        .unstack()
    )
    cells = cells[cells["size"].min(axis=1, skipna=False) >= 10]
    w = cells["size"][1]
    rates = cells["mean"].mul(w, axis=0).sum() / w.sum()
    save(
        "matched",
        pd.DataFrame(
            [
                {
                    "cells": len(w),
                    "late_n": w.sum(),
                    "coverage": w.sum() / r.late.sum(),
                    "on_time": rates[0],
                    "late": rates[1],
                    "gap": rates[1] - rates[0],
                }
            ]
        ),
    )


def backtest(d):
    # Freeze labels before the test starts. Leave May as a maturation buffer.
    train = d[(d.purchased < "2018-05-01") & (d.delivered < "2018-06-01")]
    test = d[d.purchased >= "2018-06-01"].copy()

    def features(f):
        x = f[
            [
                "items",
                "sellers",
                "value_brl",
                "freight",
                "allowance",
                "source_state",
                "destination",
            ]
        ].copy()
        x["weekday"] = f.purchased.dt.weekday
        x["interstate"] = x.source_state.ne(x.destination).astype(int)
        return pd.get_dummies(x, dtype=int)

    x = features(train)
    model = HistGradientBoostingClassifier(
        max_iter=100,
        max_leaf_nodes=15,
        learning_rate=0.07,
        early_stopping=False,
        random_state=42,
    )
    model.fit(x, train.late)
    test["model"] = model.predict_proba(
        features(test).reindex(columns=x.columns, fill_value=0)
    )[:, 1]
    test["shortest"] = -test.allowance
    test["day"] = test.purchased.dt.date
    rows = []
    for method in ["model", "shortest"]:
        ranked = test.sort_values([method, "order_id"], ascending=[False, True])
        daily = ranked.groupby("day")
        for budget in [0.05, 0.10, 0.20]:
            selected = ranked[
                daily.cumcount() < np.ceil(daily.late.transform("size") * budget)
            ]
            for period in ["overall", *sorted(test.month.unique())]:
                t, s = [
                    f if period == "overall" else f[f.month == period]
                    for f in [test, selected]
                ]
                rows.append(
                    {
                        "method": method,
                        "budget": budget,
                        "period": period,
                        "train_n": len(train),
                        "orders": len(t),
                        "late": t.late.sum(),
                        "flagged": len(s),
                        "hits": s.late.sum(),
                        "precision": s.late.mean(),
                        "recall": s.late.sum() / t.late.sum(),
                        "lift": s.late.mean() / t.late.mean(),
                        "auroc": roc_auc_score(t.late, t[method]),
                        "average_precision": average_precision_score(t.late, t[method]),
                    }
                )
    save("backtest", pd.DataFrame(rows))


if __name__ == "__main__":
    d = prepare()
    for name, keys in {
        "timing": ["late"],
        "delay": ["band"],
        "months": ["month"],
        "states": ["destination"],
        "cube": ["month", "destination", "band"],
    }.items():
        save(name, summarize(d, keys))
    sensitivity(d)
    backtest(d)
    from report import render

    render()
