"""Tests for dashboard/rating.py."""
import pytest

from dashboard.data import company, load
from dashboard.rating import (
    OKAY,
    READINGS,
    STRONG,
    WEAK,
    WORDS,
    describe,
    rate,
    score,
    verdict,
)
from dashboard.ratios import add_ratios


def latest(ticker):
    return add_ratios(company(load(), ticker)).iloc[-1]


@pytest.mark.parametrize(("value", "col", "expected"), [
    (0.10, "growth", STRONG), (0.0, "growth", OKAY), (-0.01, "growth", WEAK),
    (1.0, "de", STRONG), (2.0, "de", OKAY), (2.1, "de", WEAK),  # lower is better
    (15, "pe", STRONG), (30, "pe", OKAY), (31, "pe", WEAK), (float("nan"), "roe", None)])
def test_cutoffs(value, col, expected):
    assert rate(value, col) == expected


def test_score_is_points_out_of_ten():
    assert score(latest("AAPL")) == 7  # strong, strong, strong, okay, weak = 7 points of 10
    assert score(latest("NVDA")) == 10


def test_missing_ratios_do_not_count_against_a_company():
    assert score(latest("MCD")) == 5  # 3 points of a possible 6


def test_verdicts():
    assert verdict(latest("AAPL")) == "A solid business, priced for growth."
    shopify = add_ratios(company(load(), "SHOP"))
    assert "lost money" in verdict(shopify[shopify["fy"] == 2022].iloc[0])


def test_every_rating_has_words():
    assert all(len(WORDS[c]) == len(READINGS[c]) == 3 for c in WORDS)


def test_a_loss_is_called_a_loss():
    assert describe(-0.62, "margin") == ("Loss", "It lost money this year.")
    assert describe(0.03, "margin")[0] == "Thin"
