"""Financial ratios.

Each function takes plain numbers and returns a float, or None when the ratio
doesn't make sense (dividing by zero, negative equity, a loss for P/E).
"""
from __future__ import annotations

import math

import pandas as pd


def _missing(*values) -> bool:
    """True if any value is None or NaN (blank in the CSV). Use it in your functions."""
    return any(v is None or (isinstance(v, float) and math.isnan(v)) for v in values)


def revenue_growth(revenue, prev_revenue):
    """Growth vs last year: revenue / prev_revenue - 1.  0.10 means +10%.
    None if either is missing or prev_revenue is 0."""
    if _missing(revenue, prev_revenue) or prev_revenue == 0:
        return None
    return revenue / prev_revenue - 1


def profit_margin(net_income, revenue):
    """Cents of profit per dollar of sales: net_income / revenue. None if revenue is 0 or missing."""
    if _missing(net_income, revenue) or revenue == 0:
        return None
    return net_income / revenue


def return_on_equity(net_income, equity):
    """ROE: net_income / equity. None if equity is 0 or negative (the ratio means nothing then)."""
    if _missing(net_income, equity) or equity <= 0:
        return None
    return net_income / equity


def current_ratio(current_assets, current_liabilities):
    """Can it pay bills due within a year? current_assets / current_liabilities."""
    if _missing(current_assets, current_liabilities) or current_liabilities == 0:
        return None
    return current_assets / current_liabilities


def debt_to_equity(total_liabilities, equity):
    """total_liabilities / equity. None if equity is 0 or negative."""
    if _missing(total_liabilities, equity) or equity <= 0:
        return None
    return total_liabilities / equity


def pe_ratio(market_cap, net_income):
    """Price you pay per $1 of yearly profit: market_cap / net_income. None if net_income <= 0."""
    if _missing(market_cap, net_income) or net_income <= 0:
        return None
    return market_cap / net_income


def add_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """Add one column per ratio to a single company's rows (oldest year first). Already written."""
    df = df.sort_values("end").reset_index(drop=True).copy()
    prev = df["revenue"].shift(1)
    df["growth"] = [revenue_growth(r, p) for r, p in zip(df["revenue"], prev)]
    df["margin"] = [profit_margin(n, r) for n, r in zip(df["net_income"], df["revenue"])]
    df["roe"] = [return_on_equity(n, e) for n, e in zip(df["net_income"], df["equity"])]
    df["current"] = [current_ratio(a, l) for a, l in zip(df["current_assets"], df["current_liabilities"])]
    df["de"] = [debt_to_equity(l, e) for l, e in zip(df["total_liabilities"], df["equity"])]
    df["pe"] = [pe_ratio(m, n) for m, n in zip(df["market_cap"], df["net_income"])]
    return df
