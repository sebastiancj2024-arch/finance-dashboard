"""Tests for dashboard/summary.py."""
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


def test_flat_growth_never_says_fell_zero():
    text = s.growth_sentence("Nike", -0.002)
    assert "nearly flat" in text and "fell" not in text


def test_break_even():
    assert "broke even" in s.margin_sentence(-0.001)


def test_debt_words():
    assert "owes a lot" in s.balance_sentence(None, 5.6)
    assert "owes little" in s.balance_sentence(None, 0.3)
    assert s.balance_sentence(None, None) is None
