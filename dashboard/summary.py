"""Two plain-English sentences about a company's latest year.

The first says what changed. The second gives one thing to watch. Both come from simple
rules on the ratios, so every sentence can be traced back to a number.
"""
from __future__ import annotations

import pandas as pd

from .ratios import _missing


def _poss(name: str) -> str:
    """Possessive form: Apple's, McDonald's, Nike's."""
    if name.endswith("'s"):
        return name
    return name + ("'" if name.endswith("s") else "'s")


def sales_words(growth, prev_growth=None) -> str:
    """'sales fell', 'sales grew slowly', and whether growth sped up or slowed down."""
    if growth <= -0.01:
        return "sales fell"
    if growth < 0.01:
        return "sales were about flat"
    sped_up = not _missing(prev_growth) and growth > prev_growth + 0.05
    slowed = not _missing(prev_growth) and growth < prev_growth - 0.05
    if growth >= 0.20:
        return "sales grew quickly, though not as fast as the year before" if slowed else "sales grew quickly"
    if sped_up:
        return "sales grew faster than the year before"
    if slowed:
        return "sales grew more slowly than the year before"
    return "sales grew" if growth >= 0.05 else "sales grew slowly"


def profit_words(net_income, prev_net_income, margin, prev_margin) -> str:
    """What happened to profit, judged by how much of each sales dollar was kept."""
    if net_income <= 0:
        return "it lost money"
    if _missing(prev_net_income, prev_margin):
        return "it made a profit"
    if prev_net_income <= 0:
        return "it went back to making a profit"
    if margin > prev_margin + 0.01:
        return "it kept more of each dollar as profit"
    if margin < prev_margin - 0.01:
        return "it kept less of each dollar as profit"
    return "it kept about the same share of each dollar as profit"


def watch(row, prev_growth=None) -> str:
    """The one thing most worth knowing about this company. The first rule that fits wins."""
    if row["net_income"] <= 0:
        return "With no profit, there is no P/E ratio to judge its price by."
    if row["equity"] <= 0:
        return "It owes more than it owns, so return on equity can't be worked out."
    if row["pe"] >= 100:
        return "Its price is very high next to its profit, so investors are counting on much bigger profits later."
    if row["de"] >= 3:
        return "It owes a lot compared with the owners' money in the business."
    if row["roe"] >= 0.50 and row["de"] >= 1.5:
        return "Its return on equity looks very high partly because its equity is small next to what it owes."
    if row["margin"] < 0.05:
        return "It keeps only a few cents of each dollar, so small changes in costs matter a lot."
    if row["pe"] >= 40:
        return "Investors pay a high price for each dollar of its profit, so they expect it to grow."
    if row["current"] < 1:
        return "Its bills due within a year are bigger than its short-term assets."
    if row["growth"] < 0.01:
        return "Sales have stopped growing, so that is the number to follow next year."
    if not _missing(prev_growth) and row["growth"] < prev_growth - 0.05:
        return "Growth has slowed down, so that is the number to follow next year."
    if row["margin"] >= 0.30:
        return "It keeps an unusually large share of each dollar, so the question is whether that lasts."
    return "None of its six ratios stands out as a problem on its own."


def summarize(df: pd.DataFrame) -> str:
    """Two sentences about ONE company's latest year. df must already have ratio columns (add_ratios)."""
    df = df.sort_values("end").reset_index(drop=True)
    last, prev = df.iloc[-1], df.iloc[-2]
    name = str(last["name"]).split(" (")[0]
    sales = sales_words(last["growth"], prev["growth"])
    profit = profit_words(last["net_income"], prev["net_income"], last["margin"], prev["margin"])
    return f"{_poss(name)} {sales}, and {profit}. {watch(last, prev['growth'])}"
