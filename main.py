"""Run the dashboard for one company:  python main.py AAPL

Prints the ratios table and saves a chart of each ratio to output/.
"""
import sys
from pathlib import Path

from dashboard.charts import LABELS, plot_ratio_history
from dashboard.data import company, load
from dashboard.display import fmt
from dashboard.ratios import add_ratios
from dashboard.summary import summarize


def main(ticker: str = "AAPL") -> None:
    df = add_ratios(company(load(), ticker))
    print(f"\n{df['name'].iloc[0]} ({ticker})\n")
    table = df[["fy"]].astype(int).copy()
    for col in LABELS:
        table[LABELS[col]] = [fmt(v, col) for v in df[col]]
    print(table.to_string(index=False))
    print("\n" + summarize(df))

    out = Path("output")
    out.mkdir(exist_ok=True)
    for col in LABELS:
        plot_ratio_history(df, col).savefig(out / f"{ticker}_{col}.png", dpi=150, bbox_inches="tight")
    print(f"\nCharts saved in {out}/")


if __name__ == "__main__":
    main(sys.argv[1].upper() if len(sys.argv) > 1 else "AAPL")
