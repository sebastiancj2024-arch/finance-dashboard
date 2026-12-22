"""Tests for the results table in compare_all.py."""
from compare_all import results_table
from dashboard.data import load_sample


def test_results_table_has_every_company_sorted_by_margin():
    table = results_table(load_sample())
    assert len(table) == 19
    margins = [float(m.rstrip("%")) for m in table["Margin"] if m != "n/a"]
    assert margins == sorted(margins, reverse=True)
    assert table.iloc[0]["Company"] == "NVIDIA (NVDA)"


def test_results_table_keeps_one_decimal():
    table = results_table(load_sample())
    assert all("." in v for v in table["Current ratio"] if v != "n/a")
