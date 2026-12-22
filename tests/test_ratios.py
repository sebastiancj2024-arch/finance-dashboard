"""Tests for dashboard/ratios.py. Run: python -m pytest tests/test_ratios.py -v"""
import math

import pytest

from dashboard import ratios as r
from dashboard.data import company, load

NAN = float("nan")


def test_revenue_growth():
    assert r.revenue_growth(110, 100) == pytest.approx(0.10)
    assert r.revenue_growth(90, 100) == pytest.approx(-0.10)
    assert r.revenue_growth(100, 0) is None
    assert r.revenue_growth(100, None) is None
    assert r.revenue_growth(NAN, 100) is None


def test_profit_margin():
    assert r.profit_margin(25, 100) == pytest.approx(0.25)
    assert r.profit_margin(-5, 100) == pytest.approx(-0.05)  # a loss is still a real margin
    assert r.profit_margin(10, 0) is None


def test_return_on_equity():
    assert r.return_on_equity(20, 100) == pytest.approx(0.20)
    assert r.return_on_equity(20, 0) is None
    assert r.return_on_equity(20, -50) is None  # negative equity: ROE means nothing


def test_current_ratio():
    assert r.current_ratio(150, 100) == pytest.approx(1.5)
    assert r.current_ratio(150, 0) is None


def test_debt_to_equity():
    assert r.debt_to_equity(300, 100) == pytest.approx(3.0)
    assert r.debt_to_equity(300, -10) is None


def test_pe_ratio():
    assert r.pe_ratio(2500, 100) == pytest.approx(25.0)
    assert r.pe_ratio(2500, -100) is None  # no P/E for a loss
    assert r.pe_ratio(None, 100) is None


def test_real_company_apple_fy2025():
    """Checks the ratios against Apple's real fiscal 2025 numbers (SEC filing)."""
    aapl = r.add_ratios(company(load(), "AAPL"))
    fy25 = aapl[aapl["fy"] == 2025].iloc[0]
    assert fy25["margin"] == pytest.approx(fy25["net_income"] / fy25["revenue"])
    assert 0.20 < fy25["margin"] < 0.30
    assert fy25["current"] < 1.5
    assert math.isnan(aapl["growth"].iloc[0]) or aapl["growth"].iloc[0] is None  # no year before the first


def test_ratio_columns_are_numbers():
    """Missing ratios are NaN in a float column, so tables and charts can sort and round them."""
    mcd = r.add_ratios(company(load(), "MCD"))
    for col in ("growth", "margin", "roe", "current", "de", "pe"):
        assert mcd[col].dtype == "float64", col
    assert mcd["roe"].isna().all()  # McDonald's equity is negative every year


def test_canadian_pacific_pe_uses_one_currency():
    """Profit is in CAD and market value in USD. stockanalysis.com publishes 21.98 for 2025."""
    cp = r.add_ratios(company(load(), "CP"))
    assert cp["pe"].iloc[-1] == pytest.approx(21.98, abs=0.05)


def test_free_cash_flow():
    assert r.free_cash_flow(100, 30) == 70
    assert r.free_cash_flow(20, 30) == -10  # spent more than it brought in
    assert r.free_cash_flow(100, None) is None
