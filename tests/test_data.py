"""Tests for dashboard/data.py (already written, these should pass from day one)."""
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
