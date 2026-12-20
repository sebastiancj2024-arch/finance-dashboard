"""Charts: one ratio over time, or several companies compared."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

PERCENT = {"growth", "margin", "roe"}  # shown as %; the others are plain numbers

LABELS = {"growth": "Revenue growth", "margin": "Profit margin", "roe": "Return on equity",
          "current": "Current ratio", "de": "Debt-to-equity", "pe": "P/E ratio"}


def plot_ratio_history(df: pd.DataFrame, column: str):
    """Line chart of one ratio over the years for ONE company.

    df has columns ticker, fy and the ratio columns from ratios.add_ratios().
    Return the matplotlib Figure. Requirements (the test checks them):
      - one line, x = fiscal year (df["fy"]), y = df[column]
      - title contains the ticker and the label from LABELS, e.g. "AAPL: Profit margin"
      - x-axis label "Fiscal year"
    """
    fig, ax = plt.subplots()
    ax.plot(df["fy"], df[column], marker="o")
    ax.set_title(f"{df['ticker'].iloc[0]}: {LABELS[column]}")
    ax.set_xlabel("Fiscal year")
    if column in PERCENT:
        ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.grid(alpha=0.3)
    return fig


def plot_compare(dfs: dict[str, pd.DataFrame], column: str):
    """One line per company on the same chart, with a legend."""
    fig, ax = plt.subplots()
    for ticker, df in dfs.items():
        ax.plot(df["fy"], df[column], marker="o", label=ticker)
    ax.set_title(f"{LABELS[column]}: " + " vs ".join(dfs))
    ax.set_xlabel("Fiscal year")
    if column in PERCENT:
        ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.grid(alpha=0.3)
    ax.legend()
    return fig
