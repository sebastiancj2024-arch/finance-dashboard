"""Plain-English summary of one company's latest year.

Rule-based for now: it turns the six ratios into a few short sentences a
non-finance reader can follow. Later this can be swapped for an AI model.
"""
from __future__ import annotations

import pandas as pd

from .ratios import _missing


def _pct(x) -> str:
    return f"{x:.0%}"


def _poss(name: str) -> str:
    """Possessive form: Apple's, McDonald's, Nike's."""
    if name.endswith("'s"):
        return name
    return name + ("'" if name.endswith("s") else "'s")


def growth_sentence(name, growth, prev_growth=None):
    if _missing(growth):
        return None
    if growth >= 0.20:
        s = f"{name} is growing fast: sales rose {_pct(growth)} last year."
    elif growth >= 0.05:
        s = f"{_poss(name)} sales grew a steady {_pct(growth)} last year."
    elif growth >= 0.02:
        s = f"{_poss(name)} sales grew slowly last year, up {_pct(growth)}."
    elif growth > -0.02:
        points = round(growth * 100)
        change = f"up {points}%" if points > 0 else f"down {-points}%" if points < 0 else "about the same"
        s = f"{_poss(name)} sales were nearly flat last year ({change})."
    else:
        s = f"{_poss(name)} sales fell {_pct(-growth)} last year."
    if not _missing(prev_growth) and growth >= 0 and prev_growth >= 0:
        if growth > prev_growth + 0.05:
            s += " Growth sped up from the year before."
        elif growth < prev_growth - 0.05:
            s += " Growth slowed from the year before."
    return s


def margin_sentence(margin):
    if _missing(margin):
        return None
    cents = round(margin * 100)
    if cents == 0:
        return "It roughly broke even: almost no profit or loss on its sales."
    if margin < 0:
        return f"It lost money: about {-cents} cents for every dollar of sales."
    if margin >= 0.20:
        return f"It is very profitable, keeping {cents} cents of profit from every dollar of sales."
    if margin >= 0.08:
        return f"It keeps {cents} cents of profit from every dollar of sales, a healthy level."
    return f"It keeps only {cents} cents of profit per dollar of sales, a thin margin."


def roe_sentence(roe, equity):
    if not _missing(equity) and equity <= 0:
        return ("Its equity is negative (it has paid out more to shareholders than it kept), "
                "so return on equity can't be measured.")
    if _missing(roe):
        return None
    if roe >= 0.50:
        return (f"Return on equity is {_pct(roe)}, unusually high. That can come from strong profits "
                "or from a small equity base (for example after large stock buybacks), so check both.")
    if roe >= 0.15:
        return f"It turns the owners' money into profit well (return on equity {_pct(roe)})."
    return f"Return on equity is a modest {_pct(roe)}."


def balance_sentence(current, de):
    parts = []
    if not _missing(current):
        if current >= 1.5:
            parts.append(f"has plenty to cover this year's bills (current ratio {current:.2f})")
        elif current >= 1.0:
            parts.append(f"can cover this year's bills (current ratio {current:.2f})")
        else:
            parts.append(f"has fewer short-term assets than bills due this year (current ratio {current:.2f})")
    if not _missing(de):
        if de >= 3:
            parts.append(f"owes a lot compared with the owners' money (debt-to-equity {de:.1f})")
        elif de >= 1:
            parts.append(f"owes a moderate amount compared with the owners' money (debt-to-equity {de:.1f})")
        else:
            parts.append(f"owes little compared with the owners' money (debt-to-equity {de:.1f})")
    if not parts:
        return None
    return "The company " + " and ".join(parts) + "."


def pe_sentence(pe, net_income):
    if not _missing(net_income) and net_income <= 0:
        return "It made a loss, so there is no P/E ratio."
    if _missing(pe):
        return None
    if pe >= 50:
        return f"Investors pay {pe:.0f} times its yearly profit, betting heavily on future growth."
    if pe >= 25:
        return f"Investors pay {pe:.0f} times its yearly profit, expecting it to keep growing."
    return f"Investors pay {pe:.0f} times its yearly profit, a fairly modest price."


def summarize(df: pd.DataFrame) -> str:
    """Summary of the latest year for ONE company. df must already have ratio columns (add_ratios)."""
    df = df.sort_values("end").reset_index(drop=True)
    last = df.iloc[-1]
    prev_growth = df["growth"].iloc[-2] if len(df) > 1 else None
    name = str(last["name"]).split(" (")[0]
    sentences = [
        growth_sentence(name, last["growth"], prev_growth),
        margin_sentence(last["margin"]),
        roe_sentence(last["roe"], last["equity"]),
        balance_sentence(last["current"], last["de"]),
        pe_sentence(last["pe"], last["net_income"]),
    ]
    return " ".join(s for s in sentences if s)
