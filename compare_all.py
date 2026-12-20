"""Compare all 19 companies on their latest year:  python compare_all.py

Writes docs/results.md (the table in the README) and the charts in docs/.
"""
from pathlib import Path

import pandas as pd

from dashboard.charts import plot_compare, plot_ratio_history
from dashboard.data import company, load
from dashboard.ratios import add_ratios

DOCS = Path("docs")


def fmt(x, kind):
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:.0%}" if kind == "%" else f"{x:.1f}" if kind == "x" else f"{x:.0f}"


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    data = load()
    rows = []
    for ticker in sorted(data["ticker"].unique()):
        last = add_ratios(company(data, ticker)).iloc[-1]
        rows.append({"Company": f"{last['name']} ({ticker})", "FY": int(last["fy"]),
                     "Growth": fmt(last["growth"], "%"), "Margin": fmt(last["margin"], "%"),
                     "ROE": fmt(last["roe"], "%"), "Current ratio": fmt(last["current"], "x"),
                     "Debt/equity": fmt(last["de"], "x"), "P/E": fmt(last["pe"], "n"),
                     "_margin": last["margin"]})
    table = pd.DataFrame(rows).sort_values("_margin", ascending=False).drop(columns="_margin")
    (DOCS / "results.md").write_text(table.to_markdown(index=False))
    print(table.to_string(index=False))

    plot_ratio_history(add_ratios(company(data, "AAPL")), "margin").savefig(
        DOCS / "AAPL_margin.png", dpi=130, bbox_inches="tight")
    trio = {t: add_ratios(company(data, t)) for t in ("AAPL", "MSFT", "GOOGL")}
    plot_compare(trio, "margin").savefig(DOCS / "big_tech_margin.png", dpi=130, bbox_inches="tight")
    print(f"\nSaved {DOCS}/results.md and charts")


if __name__ == "__main__":
    main()
