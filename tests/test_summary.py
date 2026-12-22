"""Tests for dashboard/summary.py."""
import pandas as pd

from dashboard import summary as s
from dashboard.data import company, load_sample
from dashboard.ratios import add_ratios


def test_growth_words():
    assert "growing fast" in s.growth_sentence("X", 0.30)
    assert "fell 10%" in s.growth_sentence("X", -0.10)
    assert s.growth_sentence("X", None) is None


def test_margin_words():
    assert "56 cents" in s.margin_sentence(0.56)
    assert "lost money" in s.margin_sentence(-0.05)
    assert "thin margin" in s.margin_sentence(0.03)


def test_possessive():
    assert "McDonald's sales" in s.growth_sentence("McDonald's", 0.04)
    assert "Apple's sales" in s.growth_sentence("Apple", 0.10)


def test_negative_equity_explained():
    assert "negative" in s.roe_sentence(None, -100)


def test_loss_has_no_pe():
    assert "no P/E" in s.pe_sentence(None, -5)


def test_every_company_gets_a_summary():
    data = load_sample()
    for t in data["ticker"].unique():
        text = s.summarize(add_ratios(company(data, t)))
        assert len(text) > 80, t
        assert "nan" not in text.lower(), t


def test_nvidia_summary_mentions_growth_and_margin():
    text = s.summarize(add_ratios(company(load_sample(), "NVDA")))
    assert "65%" in text and "56 cents" in text
