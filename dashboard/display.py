"""Names, help text, number formats and calculations shown to the reader."""
from __future__ import annotations

import pandas as pd

LABELS = {"growth": "Revenue growth", "margin": "Profit margin", "roe": "Return on equity",
          "current": "Current ratio", "de": "Liabilities to equity", "pe": "P/E at year-end"}

PERCENT = {"growth", "margin", "roe"}  # shown as %; the others are plain numbers
DECIMALS = {"current": 2, "de": 1, "pe": 0}

HELP = {
    "growth": "Sales this year compared with last year.",
    "margin": "Cents of profit kept from each dollar of sales.",
    "roe": "Profit compared with the owners' money in the business.",
    "current": "Assets that turn into cash within a year, divided by bills due within a year.",
    "de": "Everything the company owes, divided by the owners' money.",
    "pe": "Market value on the last day of the fiscal year, divided by that year's profit.",
}

SYMBOLS = {"USD": "$", "CAD": "C$"}


def fmt(value, col: str) -> str:
    """Format one ratio for display: 0.256 -> '26%', 1.53 -> '1.53', 38.2 -> '38', missing -> 'n/a'."""
    if value is None or pd.isna(value):
        return "n/a"
    text = f"{value:.0%}" if col in PERCENT else f"{value:.{DECIMALS[col]}f}"
    if text.startswith("-") and float(text.rstrip("%")) == 0:
        text = text[1:]  # -0.2% rounds to "-0%"; show "0%"
    return text.replace("-", "−")


def money(value, currency: str = "USD") -> str:
    """Format an amount in billions: 478834000000 -> '$478.8B', a loss -> '−$3.5B'."""
    if value is None or pd.isna(value):
        return "n/a"
    sign = "−" if value < 0 else ""
    return f"{sign}{SYMBOLS[currency]}{abs(value) / 1e9:,.1f}B"


def why_missing(row, col: str) -> str:
    """The reason a ratio is n/a for this company and year."""
    if col in ("roe", "de") and row["equity"] <= 0:
        return "n/a: equity is negative"
    if col == "pe" and row["net_income"] <= 0:
        return "n/a: the company made a loss"
    if col == "pe" and pd.isna(row["market_cap"]):
        return "n/a: no market value for this year yet"
    return "n/a: a number is missing"


def calculations(df: pd.DataFrame) -> list[dict]:
    """How each ratio was worked out for one company's latest year, with the real numbers."""
    last = df.iloc[-1]
    prev_revenue = df["revenue"].iloc[-2] if len(df) > 1 else None

    def amount(value, currency=last["currency"]):
        return money(value, currency)

    parts = {
        "growth": f"Revenue {amount(last['revenue'])} ÷ year before {amount(prev_revenue)} − 1",
        "margin": f"Net profit {amount(last['net_income'])} ÷ revenue {amount(last['revenue'])}",
        "roe": f"Net profit {amount(last['net_income'])} ÷ equity {amount(last['equity'])}",
        "current": f"Current assets {amount(last['current_assets'])} ÷ "
                   f"current liabilities {amount(last['current_liabilities'])}",
        "de": f"Total liabilities {amount(last['total_liabilities'])} ÷ equity {amount(last['equity'])}",
        "pe": f"Market value {amount(last['market_cap'] * last['usd_rate'])} ÷ net profit {amount(last['net_income'])}",
    }
    return [{"Ratio": LABELS[c], "Calculation": parts[c],
             "Result": why_missing(last, c) if pd.isna(last[c]) else fmt(last[c], c)} for c in LABELS]
