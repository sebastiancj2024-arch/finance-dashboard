"""Charts: one ratio over time, or several companies compared."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

from .display import LABELS, PERCENT

__all__ = ["LABELS", "PERCENT", "plot_compare", "plot_ratio_history"]


def plot_ratio_history(df: pd.DataFrame, column: str):
    """Line chart of one ratio over the years for ONE company.

    df has columns ticker, fy and the ratio columns from ratios.add_ratios().
    Returns the matplotlib Figure, titled like "AAPL: Profit margin".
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
