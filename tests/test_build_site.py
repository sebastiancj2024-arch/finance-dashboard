"""Tests for build_site.py."""
import json

from build_site import OUTPUT, site_data

SITE = site_data()


def test_every_company_has_five_complete_years():
    assert len(SITE["companies"]) == 19
    for c in SITE["companies"]:
        assert len(c["years"]) == 5, c["ticker"]
        for y in c["years"]:
            assert len(y["ratios"]) == 6 and 0 <= y["score"] <= 10 and y["revenue"] > 0


def test_blanks_explain_themselves():
    mcd = next(c for c in SITE["companies"] if c["ticker"] == "MCD")
    assert mcd["years"][-1]["ratios"]["roe"] == {
        "value": None, "text": "n/a", "rating": None, "word": "n/a", "reading": "Equity is negative.",
        "math": "Net profit $8.6B ÷ equity −$1.8B"}


def test_saved_file_is_up_to_date():
    assert json.loads(OUTPUT.read_text(encoding="utf-8")) == json.loads(json.dumps(SITE)), "run python build_site.py"
