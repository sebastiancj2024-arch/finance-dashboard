"""Tests for dashboard/data.py."""
from dashboard import data

FACTS = {"facts": {"us-gaap": {
    "Revenues": {"units": {"USD": [
        {"start": "2023-01-01", "end": "2023-12-31", "val": 100, "form": "10-K", "filed": "2024-02-01"},
        {"start": "2023-01-01", "end": "2023-12-31", "val": 105, "form": "10-K", "filed": "2025-02-01"},  # restated
        {"start": "2023-10-01", "end": "2023-12-31", "val": 30, "form": "10-K", "filed": "2024-02-01"},   # a quarter
        {"start": "2024-01-01", "end": "2024-12-31", "val": 120, "form": "10-Q", "filed": "2025-02-01"},  # not annual
    ]}},
    "Assets": {"units": {"USD": [
        {"end": "2023-12-31", "val": 80, "form": "10-K", "filed": "2024-02-01", "accn": "first"},
        {"end": "2023-12-31", "val": 80, "form": "10-K", "filed": "2025-02-01", "accn": "a year later"}]}},
}}}


def test_annual_values_keeps_latest_full_year():
    assert data.annual_values(FACTS, "Revenues") == {"2023-12-31": 105}


def test_missing_concept_is_empty():
    assert data.annual_values(FACTS, "NotAConcept") == {}


def test_there_are_19_companies_with_six_years_each():
    df = data.load()
    assert (df.groupby("ticker").size() == 6).all() and df["ticker"].nunique() == 19


def test_every_balance_sheet_balances():
    """Assets = liabilities + equity. The small gap left is the part of subsidiaries owned by others."""
    df = data.load()
    others = (df["total_assets"] - df["total_liabilities"] - df["equity"]) / df["total_assets"]
    assert others.between(-1e-6, 0.08).all(), df[~others.between(-1e-6, 0.08)][["ticker", "fy"]]


def test_every_row_points_to_its_own_annual_report():
    df = data.load()
    assert df["filing"].str.fullmatch(r"\d{10}-\d{2}-\d{6}").all() and df["filing"].is_unique


def test_a_year_points_to_the_first_report_that_covered_it():
    assert data.filings(FACTS) == {"2023-12-31": "first"}


def test_first_name_wins_over_later_names():
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [
            {"start": "2023-01-01", "end": "2023-12-31", "val": 100, "form": "10-K", "filed": "2024-02-01"}]}},
        "SalesRevenueNet": {"units": {"USD": [
            {"start": "2023-01-01", "end": "2023-12-31", "val": 999, "form": "10-K", "filed": "2024-02-01"},
            {"start": "2022-01-01", "end": "2022-12-31", "val": 90, "form": "10-K", "filed": "2023-02-01"}]}},
    }}}
    # Revenues is listed first, so it wins for 2023; the older name fills the gap in 2022.
    assert data.extract(facts, "revenue") == {"2023-12-31": 100, "2022-12-31": 90}


def test_balance_sheet_items_ignore_entries_with_a_start_date():
    facts = {"facts": {"us-gaap": {"AssetsCurrent": {"units": {"USD": [
        {"end": "2023-12-31", "val": 40, "form": "10-K", "filed": "2024-02-01"},
        {"start": "2023-01-01", "end": "2023-12-31", "val": 999, "form": "10-K", "filed": "2024-02-01"}]}}}}}
    assert data.extract(facts, "current_assets") == {"2023-12-31": 40}


def test_rows_from_facts_has_every_field():
    rows = data.rows_from_facts(FACTS, ["2023-12-31", "2022-12-31"])
    assert rows[0]["revenue"] == 105 and rows[0]["total_assets"] == 80
    assert rows[1]["revenue"] is None  # no report for that year
    assert set(data.CONCEPTS) <= set(rows[0])


def test_company_is_sorted_and_case_insensitive():
    df = data.company(data.load(), "aapl")
    assert df["end"].is_monotonic_increasing
    assert set(df["ticker"]) == {"AAPL"}


def test_unknown_ticker_raises():
    import pytest

    with pytest.raises(KeyError):
        data.company(data.load(), "ZZZZ")


def test_user_agent_is_required(monkeypatch):
    import pytest

    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError):
        data._user_agent()
    monkeypatch.setenv("SEC_USER_AGENT", "Test Person test@example.com")
    assert data._user_agent() == "Test Person test@example.com"


def test_fetch_uses_cache_without_internet(monkeypatch, tmp_path):
    import json

    monkeypatch.setattr(data, "CACHE_DIR", tmp_path)
    (tmp_path / "CIK0000000001.json").write_text(json.dumps(FACTS))
    assert data.fetch_company_facts("1") == FACTS


def annual(end, val, form="10-K"):
    """One yearly number the way the SEC sends it."""
    return {"start": f"{int(end[:4]) - 1}{end[4:]}", "end": end, "val": val, "form": form, "filed": "2099-01-01"}


def on_date(end, val):
    return {"end": end, "val": val, "form": "10-K", "filed": "2099-01-01"}


def facts_of(unit="USD", **concepts):
    return {"facts": {"us-gaap": {name: {"units": {unit: entries}} for name, entries in concepts.items()}}}


def test_refresh_keeps_saved_number_when_sec_has_none():
    aapl = data.company(data.load(), "AAPL")
    latest = aapl["end"].max().strftime("%Y-%m-%d")
    out = data.refresh_company(aapl, facts_of(NetIncomeLoss=[annual(latest, 1.0)]))
    assert out.iloc[-1]["net_income"] == 1.0  # fresh SEC number used
    assert out.iloc[-1]["revenue"] == aapl.iloc[-1]["revenue"]  # kept


def test_refresh_adds_a_new_fiscal_year():
    nvda = data.company(data.load(), "NVDA")
    out = data.refresh_company(nvda, facts_of(Revenues=[annual("2027-01-31", 3e11)]))
    assert len(out) == len(nvda) + 1
    new = out.iloc[-1]
    assert (new["fy"], new["revenue"], new["sector"]) == (2027, 3e11, "Information technology")
    assert new["market_cap"] != new["market_cap"]  # blank, never guessed


def test_refresh_keeps_profit_per_share_adjusted_for_splits():
    nvda = data.company(data.load(), "NVDA")  # split its shares ten for one in 2024
    old = facts_of("USD/shares", EarningsPerShareDiluted=[annual("2023-01-29", 1.74)])
    assert data.refresh_company(nvda, old).set_index("fy")["eps"][2023] == 0.17


def test_canadian_pacific_is_read_in_canadian_dollars():
    cp = data.company(data.load(), "CP")
    out = data.refresh_company(cp, facts_of("CAD", Revenues=[annual("2026-12-31", 1.6e10)]))
    assert out.iloc[-1]["revenue"] == 1.6e10


def test_liabilities_are_worked_out_when_not_reported():
    facts = facts_of(LiabilitiesAndStockholdersEquity=[on_date("2023-12-31", 100)],
                     StockholdersEquity=[on_date("2023-12-31", 30)],
                     StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest=[on_date("2023-12-31", 40)])
    assert data.rows_from_facts(facts, ["2023-12-31"])[0]["total_liabilities"] == 60


def test_refresh_saves_a_file_and_names_missing_market_values(monkeypatch, tmp_path, capsys):
    nvda = data.company(data.load(), "NVDA")
    monkeypatch.setattr(data, "load", lambda: nvda.copy())
    monkeypatch.setattr(data, "CSV", tmp_path / "companies.csv")
    monkeypatch.setattr(data, "fetch_company_facts", lambda cik: facts_of(Revenues=[annual("2027-01-31", 3e11)]))
    out = data.refresh_from_sec()
    assert (tmp_path / "companies.csv").exists()
    assert "market_cap for the newest year of: NVDA" in capsys.readouterr().out
    assert out["updated"].nunique() == 1
