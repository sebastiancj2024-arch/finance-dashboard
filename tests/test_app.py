"""Runs the web app headless and checks every tab draws without errors."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def run_app():
    return AppTest.from_file(APP, default_timeout=60).run()


def test_one_company_tab():
    at = run_app()
    assert not at.exception
    assert len(at.metric) == 6
    at.selectbox[0].set_value("NVDA").run()
    assert not at.exception
    assert "NVIDIA" in at.subheader[0].value


def test_compare_and_all_companies_tabs():
    at = run_app()
    at.multiselect[0].set_value(["AAPL", "MCD"]).run()
    assert not at.exception
    table = at.dataframe[0].value
    assert len(table) == 19
    assert table["Profit margin"].dtype == "float64"  # numbers, so the table sorts correctly
    assert table.iloc[0]["Company"] == "NVIDIA (NVDA)"
