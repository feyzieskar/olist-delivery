from pathlib import Path

import pandas as pd


def render():
    page = Path("template.html").read_text()
    dashboard = Path("dashboard.html").read_text()
    for name in ["cube", "backtest", "sensitivity"]:
        frame = pd.read_csv(f"results/{name}.csv")
        dashboard = dashboard.replace(f"__{name}__", frame.to_json(orient="records"))
        frame = frame.drop(columns=["post", "post_low"], errors="ignore")
        page = page.replace(f"__{name}__", frame.to_json(orient="records"))
    Path("docs").mkdir(exist_ok=True)
    Path("docs/brief.html").write_text(page)
    Path("docs/index.html").write_text(dashboard)


if __name__ == "__main__":
    render()
