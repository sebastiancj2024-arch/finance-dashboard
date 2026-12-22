"""Tests for dashboard/data.py."""
from dashboard import data

FACTS = {"facts": {"us-gaap": {
    "Revenues": {"units": {"USD": [
        {"start": "2023-01-01", "end": "2023-12-31", "val": 100, "form": "10-K", "filed": "2024-02-01"},
        {"start": "2023-01-01", "end": "2023-12-31", "val": 105, "form": "10-K", "filed": "2025-02-01"},  # restated
        {"start": "2023-10-01", "end": "2023-12-31", "val": 30, "form": "10-K", "filed": "2024-02-01"},   # a quarter
        {"start": "2024-01-01", "end": "2024-12-31", "val": 120, "form": "10-Q", "filed": "2025-02-01"},  # not annual
    ]}},
    "LongTermDebtNoncurrent": {"units": {"USD": [{"end": "2023-12-31", "val": 70, "form": "10-K", "filed": "2024-02-01"}]}},
    "CommercialPaper": {"units": {"USD": [{"end": "2023-12-31", "val": 10, "form": "10-K", "filed": "2024-02-01"}]}},
}}}


def test_annual_values_keeps_latest_full_year():
    assert data.annual_values(FACTS, "Revenues") == {"2023-12-31": 105}


def test_debt_adds_parts():
    assert data.extract(FACTS, "debt") == {"2023-12-31": 80}


def test_missing_concept_is_empty():
    assert data.annual_values(FACTS, "NotAConcept") == {}


def test_sample_has_19_companies():
    df = data.load_sample()
    assert df["ticker"].nunique() == 19
    assert {"revenue", "net_income", "market_cap", "debt"} <= set(df.columns)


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


def test_debt_fallback_when_no_parts():
    facts = {"facts": {"us-gaap": {"LongTermDebt": {"units": {"USD": [
        {"end": "2023-12-31", "val": 50, "form": "10-K", "filed": "2024-02-01"}]}}}}}
    assert data.extract(facts, "debt") == {"2023-12-31": 50}


def test_balance_sheet_items_ignore_entries_with_a_start_date():
    facts = {"facts": {"us-gaap": {"AssetsCurrent": {"units": {"USD": [
        {"end": "2023-12-31", "val": 40, "form": "10-K", "filed": "2024-02-01"},
        {"start": "2023-01-01", "end": "2023-12-31", "val": 999, "form": "10-K", "filed": "2024-02-01"}]}}}}}
    assert data.extract(facts, "current_assets") == {"2023-12-31": 40}


def test_rows_from_facts_has_every_field():
    rows = data.rows_from_facts(FACTS, ["2023-12-31", "2022-12-31"])
    assert rows[0]["revenue"] == 105 and rows[0]["debt"] == 80
    assert rows[1]["revenue"] is None  # no report for that year
    assert set(data.CONCEPTS) <= set(rows[0])


def test_company_is_sorted_and_case_insensitive():
    df = data.company(data.load_sample(), "aapl")
    assert df["end"].is_monotonic_increasing
    assert set(df["ticker"]) == {"AAPL"}


def test_unknown_ticker_raises():
    import pytest

    with pytest.raises(KeyError):
        data.company(data.load_sample(), "ZZZZ")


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


def test_refresh_keeps_sample_value_when_sec_has_none(monkeypatch, tmp_path):
    sample = data.load_sample()
    aapl = sample[sample["ticker"] == "AAPL"]
    monkeypatch.setattr(data, "load_sample", lambda: aapl.copy())
    monkeypatch.setattr(data, "LIVE_CSV", tmp_path / "companies.csv")
    latest = aapl["end"].max().strftime("%Y-%m-%d")
    facts = {"facts": {"us-gaap": {"NetIncomeLoss": {"units": {"USD": [
        {"start": f"{int(latest[:4]) - 1}{latest[4:]}", "end": latest, "val": 1.0, "form": "10-K",
         "filed": "2099-01-01"}]}}}}}
    monkeypatch.setattr(data, "fetch_company_facts", lambda cik: facts)
    out = data.refresh_from_sec()
    assert (tmp_path / "companies.csv").exists()
    newest = out.sort_values("end").iloc[-1]
    assert newest["net_income"] == 1.0  # fresh SEC number used
    assert newest["revenue"] == aapl.sort_values("end").iloc[-1]["revenue"]  # kept from the sample
