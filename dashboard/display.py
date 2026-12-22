"""Names, help text and number formats for the six ratios, shared by the web page,
the charts and the results table so they always match."""
from __future__ import annotations

import pandas as pd

LABELS = {"growth": "Revenue growth", "margin": "Profit margin", "roe": "Return on equity",
          "current": "Current ratio", "de": "Debt-to-equity", "pe": "P/E ratio"}

PERCENT = {"growth", "margin", "roe"}  # shown as %; the others are plain numbers

HELP = {
    "growth": "Sales this year compared with last year.",
    "margin": "Cents of profit kept from each dollar of sales.",
    "roe": "Profit compared with the owners' money in the business.",
    "current": "Assets that turn into cash within a year, divided by bills due within a year.",
    "de": "Everything the company owes (total liabilities), divided by the owners' money.",
    "pe": "Stock market value divided by yearly profit: the price of $1 of profit.",
}


def fmt(value, col: str) -> str:
    """Format one ratio for display: 0.256 -> '26%', 1.53 -> '1.5', 38.2 -> '38', missing -> 'n/a'."""
    if value is None or pd.isna(value):
        return "n/a"
    if col in PERCENT:
        text = f"{value:.0%}"
    elif col in ("current", "de"):
        text = f"{value:.1f}"
    else:
        text = f"{value:.0f}"
    if text.startswith("-") and float(text.rstrip("%")) == 0:
        text = text[1:]  # -0.2% rounds to "-0%"; show "0%"
    return text
