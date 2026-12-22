"""Compare all 19 companies on their latest year:  python compare_all.py

Writes docs/results.md (the table in the README) and the charts in docs/.
"""
from pathlib import Path

import pandas as pd

from dashboard.charts import plot_compare, plot_ratio_history
from dashboard.data import company, load
from dashboard.display import fmt
from dashboard.ratios import add_ratios

DOCS = Path("docs")
COLUMNS = {"growth": "Growth", "margin": "Margin", "roe": "ROE", "current": "Current ratio",
           "de": "Debt/equity", "pe": "P/E"}


def results_table(data: pd.DataFrame) -> pd.DataFrame:
    """Latest year of every company, formatted, sorted by profit margin (highest first)."""
    rows = []
    for ticker in sorted(data["ticker"].unique()):
        last = add_ratios(company(data, ticker)).iloc[-1]
        rows.append({"Company": f"{last['name']} ({ticker})", "FY": str(int(last["fy"])),
                     **{title: fmt(last[col], col) for col, title in COLUMNS.items()},
                     "_margin": last["margin"]})
    return (pd.DataFrame(rows).sort_values("_margin", ascending=False, na_position="last")
            .drop(columns="_margin").reset_index(drop=True))


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    data = load()
    table = results_table(data)
    # disable_numparse keeps "1.0" as written instead of turning it into "1"
    align = ["left"] + ["right"] * (table.shape[1] - 1)
    markdown = table.to_markdown(index=False, disable_numparse=True, colalign=align)
    (DOCS / "results.md").write_text(markdown + "\n")
    print(table.to_string(index=False))

    plot_ratio_history(add_ratios(company(data, "AAPL")), "margin").savefig(
        DOCS / "AAPL_margin.png", dpi=130, bbox_inches="tight")
    trio = {t: add_ratios(company(data, t)) for t in ("AAPL", "MSFT", "GOOGL")}
    plot_compare(trio, "margin").savefig(DOCS / "big_tech_margin.png", dpi=130, bbox_inches="tight")
    print(f"\nSaved {DOCS}/results.md and charts")


if __name__ == "__main__":
    main()
