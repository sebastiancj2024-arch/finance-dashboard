"""Tests for dashboard/display.py."""
import math

from dashboard.data import company, load
from dashboard.display import (
    HELP,
    LABELS,
    PERCENT,
    calculations,
    fmt,
    money,
)
from dashboard.ratios import add_ratios


def results(ticker):
    return {r["Ratio"]: r["Result"] for r in calculations(add_ratios(company(load(), ticker)))}


def test_percent_columns():
    assert fmt(0.256, "margin") == "26%"
    assert fmt(-0.10, "growth") == "−10%"


def test_plain_numbers():
    assert fmt(0.9546, "current") == "0.95"
    assert fmt(2.609, "de") == "2.6"
    assert fmt(38.4, "pe") == "38"


def test_missing_shows_na():
    assert fmt(None, "roe") == "n/a"
    assert fmt(math.nan, "de") == "n/a"


def test_no_negative_zero():
    assert fmt(-0.002, "growth") == "0%"
    assert fmt(-0.004, "current") == "0.00"


def test_every_ratio_has_a_label_and_help():
    assert set(LABELS) == set(HELP)
    assert PERCENT <= set(LABELS)


def test_money():
    assert money(478_834_000_000) == "$478.8B"
    assert money(-3_460_000_000) == "−$3.5B"
    assert money(14_969_000_000, "CAD") == "C$15.0B"
    assert money(None) == "n/a"


def test_calculations_show_the_real_numbers():
    apple = calculations(add_ratios(company(load(), "AAPL")))
    margin = next(r for r in apple if r["Ratio"] == "Profit margin")
    assert margin["Calculation"] == "Net profit $132.2B ÷ revenue $478.8B"
    assert margin["Result"] == "28%"


def test_missing_ratios_say_why():
    assert "equity is negative" in results("MCD")["Return on equity"]


def test_market_value_is_converted_to_the_reporting_currency():
    cp = {r["Ratio"]: r for r in calculations(add_ratios(company(load(), "CP")))}
    assert cp["P/E at year-end"]["Calculation"] == "Market value C$91.0B ÷ net profit C$4.1B"
