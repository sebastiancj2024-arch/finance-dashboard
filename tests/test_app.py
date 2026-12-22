"""Runs the web app headless and checks it draws without errors."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_runs():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert len(at.metric) == 6
    at.selectbox[0].set_value("NVDA").run()
    assert not at.exception
    assert "NVIDIA" in at.subheader[0].value
