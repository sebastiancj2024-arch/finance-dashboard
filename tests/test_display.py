"""Tests for dashboard/display.py."""
import math

from dashboard.display import HELP, LABELS, PERCENT, fmt


def test_percent_columns():
    assert fmt(0.256, "margin") == "26%"
    assert fmt(-0.10, "growth") == "-10%"


def test_plain_numbers():
    assert fmt(1.53, "current") == "1.5"
    assert fmt(38.4, "pe") == "38"


def test_missing_shows_na():
    assert fmt(None, "roe") == "n/a"
    assert fmt(math.nan, "de") == "n/a"


def test_no_negative_zero():
    assert fmt(-0.002, "growth") == "0%"
    assert fmt(-0.04, "current") == "0.0"


def test_every_ratio_has_a_label_and_help():
    assert set(LABELS) == set(HELP)
    assert PERCENT <= set(LABELS)
