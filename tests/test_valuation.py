"""Tests for site/valuation.js, run with Node.js."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SOURCE = (Path(__file__).parent.parent / "site" / "valuation.js").read_text(encoding="utf-8")
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="needs Node.js")


def run(expression: str):
    script = f"{SOURCE}\nconsole.log(JSON.stringify({expression}));"
    done = subprocess.run([NODE, "--input-type=module"], input=script, capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def test_steady_growth_matches_the_textbook_formula():
    """If cash grows 3% for good, its value is next year's cash / (required return - growth)."""
    assert run("schedule(100, 0.03, { required: 0.09, later: 0.03 }).total") == pytest.approx(103 / 0.06)


def test_one_year_by_hand():
    first = run("schedule(100, 0.10, { required: 0.08, later: 0.02 }).years[0]")
    assert first["cash"] == pytest.approx(110) and first["today"] == pytest.approx(110 / 1.08)


def test_growth_needed_leads_back_to_the_market_value():
    growth = run("growthNeeded(136, 4978, { required: 0.09, later: 0.03 })")
    assert growth == pytest.approx(0.129, abs=0.001)
    assert run(f"schedule(136, {growth}, {{ required: 0.09, later: 0.03 }}).total") == pytest.approx(4978)


def test_a_higher_required_return_needs_more_growth():
    low, high = (run(f"growthNeeded(10, 300, {{ required: {r}, later: 0.03 }})") for r in (0.08, 0.10))
    assert low < high


def test_no_cash_means_no_answer():
    assert run("growthNeeded(-5, 100, { required: 0.09, later: 0.03 })") is None
    assert run("growthNeeded(5, null, { required: 0.09, later: 0.03 })") is None
