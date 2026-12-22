"""Turn each ratio into a rating, a one-line reading and an overall score out of 10.

The cut-offs are simple rules of thumb, the same for every company:
a strong ratio gets 2 points, an okay one 1 and a weak one 0.
P/E is left out of the score because it describes the price of the stock, not the business.
"""
from __future__ import annotations

from .ratios import _missing

STRONG, OKAY, WEAK = 2, 1, 0
SCORED = ["growth", "margin", "roe", "current", "de"]

# (cut-off for okay, cut-off for strong). For "de" and "pe", lower is better.
CUTOFFS = {"growth": (0.0, 0.10), "margin": (0.05, 0.15), "roe": (0.08, 0.15),
           "current": (1.0, 1.5), "de": (2.0, 1.0), "pe": (30.0, 15.0)}
LOWER_IS_BETTER = {"de", "pe"}

WORDS = {"growth": ("Shrinking", "Steady", "Fast"), "margin": ("Thin", "Okay", "High"),
         "roe": ("Low", "Okay", "High"), "current": ("Tight", "Okay", "Strong"),
         "de": ("Heavy", "Moderate", "Light"), "pe": ("High", "Typical", "Low")}

READINGS = {
    "growth": ("Sales went down this year.", "Sales grew, but not quickly.", "Sales are growing fast."),
    "margin": ("Little is left from each dollar of sales after costs.",
               "It keeps a normal share of each dollar of sales.",
               "It keeps a large share of each dollar of sales."),
    "roe": ("It earns a low return on the owners' money.", "It earns a fair return on the owners' money.",
            "It earns a high return on the owners' money."),
    "current": ("Its bills for the year are bigger than its short-term assets.",
                "It can cover a year of bills.",
                "It can easily cover a year of bills."),
    "de": ("It owes more than twice the owners' money.",
           "It owes up to twice the owners' money.",
           "It owes no more than the owners' money."),
    "pe": ("Investors pay a high price for each $1 of profit, so they expect growth.",
           "Investors pay a typical price for each $1 of profit.",
           "Investors pay a low price for each $1 of profit."),
}


def rate(value, col: str):
    """STRONG, OKAY or WEAK for one ratio. None when the ratio is missing."""
    if _missing(value):
        return None
    okay, strong = CUTOFFS[col]
    if col in LOWER_IS_BETTER:
        return STRONG if value <= strong else OKAY if value <= okay else WEAK
    return STRONG if value >= strong else OKAY if value >= okay else WEAK


def describe(value, col: str) -> tuple[str, str]:
    """A one-word label and a one-line reading for a ratio that has a value."""
    if col in ("margin", "roe") and value < 0:
        return "Loss", "It lost money this year."
    points = rate(value, col)
    return WORDS[col][points], READINGS[col][points]


def score(row) -> int:
    """Points earned out of the points possible, scaled to 10. Missing ratios don't count."""
    points = [p for p in (rate(row[c], c) for c in SCORED) if p is not None]
    return int(sum(points) / (2 * len(points)) * 10 + 0.5) if points else 0


def verdict(row) -> str:
    """One line that sums up the business and its price."""
    if row["net_income"] <= 0:
        return "It lost money this year, even though sales grew." if row["growth"] > 0 else "It lost money this year."
    total = score(row)
    business = "A strong business" if total >= 8 else "A solid business" if total >= 5 else "A mixed picture"
    price = {STRONG: ", at a low price for its profit.", OKAY: ", at a typical price.",
             WEAK: ", priced for growth."}.get(rate(row["pe"], "pe"), ".")
    return business + price
