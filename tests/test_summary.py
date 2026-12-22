"""Tests for dashboard/summary.py."""
from dashboard import summary as s
from dashboard.data import company, load
from dashboard.ratios import add_ratios


def summary_of(ticker):
    return s.summarize(add_ratios(company(load(), ticker)))


def row(**changes):
    """A healthy company; change one number to test one rule."""
    base = {"net_income": 10, "equity": 100, "pe": 20, "de": 1, "roe": 0.1, "margin": 0.1,
            "current": 1.5, "growth": 0.08}
    return {**base, **changes}


def test_sales_words():
    assert s.sales_words(0.30) == "sales grew quickly"
    assert s.sales_words(0.08) == "sales grew"
    assert s.sales_words(0.03) == "sales grew slowly"
    assert s.sales_words(0.002) == "sales were about flat"
    assert s.sales_words(-0.10) == "sales fell"


def test_sales_words_mention_a_big_change_in_pace():
    assert "faster than" in s.sales_words(0.15, 0.06)
    assert "more slowly" in s.sales_words(0.05, 0.20)
    assert "not as fast" in s.sales_words(0.65, 1.14)


def test_profit_words():
    assert s.profit_words(-5, 10, -0.1, 0.1) == "it lost money"
    assert s.profit_words(5, -10, 0.1, -0.1) == "it went back to making a profit"
    assert "more of each dollar" in s.profit_words(5, 5, 0.20, 0.10)
    assert "less of each dollar" in s.profit_words(5, 5, 0.10, 0.20)
    assert "same share" in s.profit_words(5, 5, 0.105, 0.10)


def test_watch_picks_the_most_important_rule():
    assert "no profit" in s.watch(row(net_income=-1))
    assert "owes more than it owns" in s.watch(row(equity=-1))
    assert "very high" in s.watch(row(pe=394))
    assert "owes a lot" in s.watch(row(de=5.6))
    assert "equity is small" in s.watch(row(roe=1.18, de=2.6))
    assert "few cents" in s.watch(row(margin=0.03))
    assert "short-term assets" in s.watch(row(current=0.5))
    assert "None of its six" in s.watch(row())


def test_blank_pe_does_not_break_the_rules():
    assert "None of its six" in s.watch(row(pe=float("nan")))


def test_possessive():
    assert summary_of("MCD").startswith("McDonald's sales")
    assert summary_of("AAPL").startswith("Apple's sales")
    assert summary_of("WCN").startswith("Waste Connections' sales")


def test_every_company_gets_two_sentences():
    data = load()
    for t in data["ticker"].unique():
        text = summary_of(t).replace("Intl.", "Intl")
        assert text.count(". ") == 1 and text.endswith("."), text
        assert "nan" not in text.lower(), t
