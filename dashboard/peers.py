"""The typical peer: what the middle company in the same sector looks like."""
from __future__ import annotations

import pandas as pd

from .display import LABELS


def peer_tickers(companies: dict[str, pd.DataFrame], ticker: str) -> tuple[list[str], bool]:
    """Other companies in the same sector, and True. With fewer than two, every other company, and False."""
    sector = companies[ticker]["sector"].iloc[0]
    others = [t for t in companies if t != ticker]
    same = [t for t in others if companies[t]["sector"].iloc[0] == sector]
    return (same, True) if len(same) >= 2 else (others, False)


def typical_peer(companies: dict[str, pd.DataFrame], tickers: list[str]) -> dict[str, float]:
    """The median of each ratio's latest value. Companies where the ratio is n/a are skipped."""
    latest = pd.DataFrame([companies[t].iloc[-1] for t in tickers])
    return {col: latest[col].astype("float64").median() for col in LABELS}
