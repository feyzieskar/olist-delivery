from pathlib import Path

import pandas as pd


def render():
    page = Path("template.html").read_text()
    for name in ["cube", "backtest", "sensitivity"]:
        frame = pd.read_csv(f"results/{name}.csv")
        page = page.replace(f"__{name}__", frame.to_json(orient="records"))
    Path("docs").mkdir(exist_ok=True)
    Path("docs/index.html").write_text(page)


if __name__ == "__main__":
    render()
