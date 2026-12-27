"""Tests for dashboard/grocers.py. Every figure here is made up."""
import datetime as dt

import pytest
from openpyxl import Workbook

from dashboard import grocers

MADE_UP = {  # weeks, sales, profit, adjusted profit, EPS, adjusted EPS for three years, latest first
    5: [[53, 10600, 318, 330, 2.0, 2.1], [52, 10000, 290, 300, 1.8, 1.9], [52, 9600, 270, 285, 1.65, 1.75]],
    13: [[52, 5250, 210, 215, 4.2, 4.3], [52, 5000, 200, 200, 3.9, 3.9], [52, 4900, 190, 195, 3.6, 3.7]],
    21: [[52, 7000, 140, 150, 1.4, 1.5], [52, 7100, 150, 150, 1.45, 1.45], [52, 6900, 130, 145, 1.2, 1.35]]}


def workbook(folder, changes=None, name="Grocery-company-comparison-template (1).xlsx"):
    """A finished workbook with made-up figures. changes = {(tab, cell): value}."""
    book = Workbook()
    data = book.create_sheet("Data")
    start = book.create_sheet("Start here")
    book.create_sheet("Conclusion")
    for company, (first, report, _) in grocers.COMPANIES.items():
        data[f"A{first - 1}"] = company
        start[report].hyperlink = "https://example.com/report.pdf"
    for first, years in MADE_UP.items():
        for col, figures in zip("BCD", years):
            for i, value in enumerate(figures):
                data[f"{col}{first + i}"] = value
        for i in range(6):
            data[f"E{first + i}"] = 15
    data["B29"], data["C29"], data["D29"], data["B30"] = 40, 84, 21, dt.date(2026, 12, 1)
    for cell in grocers.ANSWERS.values():
        book["Conclusion"][cell] = "Made-up answer."
    for (tab, cell), value in (changes or {}).items():
        book[tab][cell] = value
    book.save(folder / name)
    return grocers.load(folder)


def test_results_by_hand(tmp_path):
    loblaw = grocers.results(workbook(tmp_path)["companies"][0])
    assert loblaw["growth"] == pytest.approx(0.06)
    assert loblaw["growth_per_week"] == pytest.approx((10600 / 53) / (10000 / 52) - 1)
    assert loblaw["growth_average"] == pytest.approx((10600 / 9600) ** 0.5 - 1)
    assert loblaw["margins"][0] == pytest.approx(0.03) and loblaw["pe"] == pytest.approx(20)


def test_finished_workbook_goes_live(tmp_path):
    project = grocers.site_project(workbook(tmp_path))
    assert project["done"] and project["checks"] == [] and project["companies"][0]["pages"]["sales"] == "15"


@pytest.mark.parametrize("cell", [("Data", "B6"), ("Data", "E6"), ("Data", "B30"), ("Conclusion", "A22")])
def test_one_blank_keeps_it_a_draft(tmp_path, cell):
    assert not grocers.site_project(workbook(tmp_path, {cell: None}))["done"]


@pytest.mark.parametrize("cell, value, words", [
    ("B5", 5, "52 or 53 weeks"), ("B6", 10.6, "millions"), ("B7", 3180, "more than 15%"),
    ("B6", 16000, "more than 25%"), ("D9", 6.6, "stock split"), ("B29", 4000, "unusual")])
def test_likely_typos_are_caught(tmp_path, cell, value, words):
    project = grocers.site_project(workbook(tmp_path, {("Data", cell): value}))
    assert not project["done"] and any(words in c for c in project["checks"])


def test_figures_typed_as_text_still_count():
    assert grocers.number("$1,234.5") == 1234.5
    assert grocers.number("see page 4") is None and grocers.number(None) is None


def test_the_fullest_workbook_wins(tmp_path):
    workbook(tmp_path, {("Data", "B6"): None}, "Grocery-company-comparison.xlsx")
    assert grocers.progress(workbook(tmp_path))["figures"] == grocers.FIGURES == 58


def test_no_workbook_means_no_project(tmp_path):
    assert grocers.load(tmp_path) is None


def test_a_moved_row_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="Was a row added"):
        workbook(tmp_path, {("Data", "A12"): None})


def test_a_loss_has_no_pe(tmp_path):
    empire = grocers.results(workbook(tmp_path, {("Data", "B25"): -1.4})["companies"][2])
    assert empire["pe"] is None
