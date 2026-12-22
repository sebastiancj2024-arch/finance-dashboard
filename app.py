"""Web version of the dashboard:  streamlit run app.py"""
import pandas as pd
import streamlit as st

from dashboard.data import company, load
from dashboard.ratios import add_ratios
from dashboard.summary import summarize

LABELS = {"growth": "Revenue growth", "margin": "Profit margin", "roe": "Return on equity",
          "current": "Current ratio", "de": "Debt-to-equity", "pe": "P/E ratio"}
PERCENT = {"growth", "margin", "roe"}
HELP = {
    "growth": "Sales this year compared with last year.",
    "margin": "Cents of profit kept from each dollar of sales.",
    "roe": "Profit compared with the owners' money in the business.",
    "current": "Assets that turn into cash within a year, divided by bills due within a year.",
    "de": "Everything the company owes, divided by the owners' money.",
    "pe": "Stock market value divided by yearly profit: the price of $1 of profit.",
}

st.set_page_config(page_title="Finance Dashboard", page_icon="📈", layout="wide")


@st.cache_data
def all_companies() -> dict[str, pd.DataFrame]:
    data = load()
    return {t: add_ratios(company(data, t)) for t in sorted(data["ticker"].unique())}


def fmt(value, col):
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:.0%}" if col in PERCENT else f"{value:.1f}" if col in ("current", "de") else f"{value:.0f}"


def delta(df, col):
    if len(df) < 2:
        return None
    now, before = df[col].iloc[-1], df[col].iloc[-2]
    if now is None or before is None or pd.isna(now) or pd.isna(before):
        return None
    diff = now - before
    return f"{diff * 100:+.0f} pts" if col in PERCENT else f"{diff:+.1f}"


companies = all_companies()
names = {t: f"{df['name'].iloc[0]} ({t})" for t, df in companies.items()}

st.title("Finance Dashboard")
st.caption("Six financial ratios for 19 US and Canadian companies, from their yearly reports to the SEC.")

tab_one, tab_compare, tab_all = st.tabs(["One company", "Compare", "All companies"])

with tab_one:
    ticker = st.selectbox("Company", list(companies), format_func=names.get,
                          index=list(companies).index("AAPL"))
    df = companies[ticker]
    last = df.iloc[-1]
    st.subheader(f"{names[ticker]}, fiscal {int(last['fy'])}")
    st.write(summarize(df))
    cols = st.columns(6)
    for box, col in zip(cols, LABELS):
        box.metric(LABELS[col], fmt(last[col], col), delta(df, col), help=HELP[col],
                   delta_color="inverse" if col == "de" else "normal")
    pick = st.radio("Chart", list(LABELS), format_func=LABELS.get, horizontal=True)
    chart = df.set_index("fy")[[pick]].astype(float)
    if pick in PERCENT:
        chart = chart * 100
    st.line_chart(chart.rename(columns={pick: LABELS[pick] + (" (%)" if pick in PERCENT else "")}))

with tab_compare:
    chosen = st.multiselect("Companies", list(companies), default=["AAPL", "MSFT", "GOOGL"],
                            format_func=names.get, max_selections=5)
    measure = st.selectbox("Ratio", list(LABELS), format_func=LABELS.get, index=1)
    if chosen:
        wide = pd.DataFrame({t: companies[t].set_index("fy")[measure].astype(float) for t in chosen})
        if measure in PERCENT:
            wide = wide * 100
        st.line_chart(wide)
        st.caption(HELP[measure] + (" Shown in %." if measure in PERCENT else ""))

with tab_all:
    rows = []
    for t, df in companies.items():
        last = df.iloc[-1]
        rows.append({"Company": names[t], "Year": int(last["fy"]),
                     **{LABELS[c]: fmt(last[c], c) for c in LABELS}, "_m": last["margin"]})
    table = pd.DataFrame(rows).sort_values("_m", ascending=False).drop(columns="_m")
    st.dataframe(table, hide_index=True, width="stretch")

st.caption("Learning project, not investment advice. Data: SEC EDGAR annual filings; "
           "market values from stockanalysis.com. Code: github.com/sebastiancj2024-arch/finance-dashboard")
