"""Tests for dashboard/charts.py. Run: python -m pytest tests/test_charts.py -v"""
import pandas as pd

from dashboard.charts import plot_ratio_history


def test_plot_ratio_history():
    df = pd.DataFrame({"ticker": ["AAPL"] * 3, "fy": [2023, 2024, 2025], "margin": [0.25, 0.24, 0.26]})
    fig = plot_ratio_history(df, "margin")
    ax = fig.axes[0]
    assert len(ax.lines) == 1
    assert list(ax.lines[0].get_xdata()) == [2023, 2024, 2025]
    assert list(ax.lines[0].get_ydata()) == [0.25, 0.24, 0.26]
    assert "AAPL" in ax.get_title() and "Profit margin" in ax.get_title()
    assert ax.get_xlabel() == "Fiscal year"
