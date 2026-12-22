"""Web version of the dashboard:  streamlit run app.py"""
import pandas as pd
import streamlit as st

from dashboard.data import company, load
from dashboard.display import HELP, LABELS, PERCENT, fmt
from dashboard.ratios import add_ratios
from dashboard.summary import summarize

st.set_page_config(page_title="Finance Dashboard", page_icon="📈", layout="wide")


@st.cache_data
def all_companies() -> dict[str, pd.DataFrame]:
    data = load()
    return {t: add_ratios(company(data, t)) for t in sorted(data["ticker"].unique())}


def delta(df, col):
    if len(df) < 2:
        return None
    now, before = df[col].iloc[-1], df[col].iloc[-2]
    if now is None or before is None or pd.isna(now) or pd.isna(before):
        return None
    diff = now - before
    return f"{diff * 100:+.0f} pts" if col in PERCENT else f"{diff:+.1f}"


def by_year(df: pd.DataFrame) -> pd.DataFrame:
    """Ratios indexed by year as text, so charts show 2025 and not 2,025."""
    return df.assign(year=df["fy"].astype(int).astype(str)).set_index("year")[list(LABELS)].astype(float)


COLORS = ["#4C9BE8", "#F28E2B", "#59A14F", "#E15759", "#B07AA1"]  # easy to tell apart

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
    chart = by_year(df)[[pick]]
    if pick in PERCENT:
        chart = chart * 100
    st.line_chart(chart.rename(columns={pick: LABELS[pick] + (" (%)" if pick in PERCENT else "")}),
                  x_label="Fiscal year", color=COLORS[0])

with tab_compare:
    chosen = st.multiselect("Companies", list(companies), default=["AAPL", "MSFT", "GOOGL"],
                            format_func=names.get, max_selections=5)
    measure = st.selectbox("Ratio", list(LABELS), format_func=LABELS.get, index=1)
    if chosen:
        wide = pd.DataFrame({t: by_year(companies[t])[measure] for t in chosen}).sort_index()
        if measure in PERCENT:
            wide = wide * 100
        st.line_chart(wide, x_label="Fiscal year", color=COLORS[:len(chosen)])
        st.caption(HELP[measure] + (" Shown in %." if measure in PERCENT else ""))

with tab_all:
    rows = []
    for t, df in companies.items():
        last = df.iloc[-1]
        rows.append({"Company": names[t], "Year": str(int(last["fy"])),
                     **{LABELS[c]: last[c] * (100 if c in PERCENT else 1) for c in LABELS}})
    table = pd.DataFrame(rows).sort_values(LABELS["margin"], ascending=False).reset_index(drop=True)
    # The numbers stay numbers (so a click on a column sorts them properly); the style only
    # changes how they are shown, with "n/a" where a ratio doesn't make sense.
    shown = table.style.format(
        {LABELS[c]: "{:.0f}%" if c in PERCENT else "{:.1f}" if c in ("current", "de") else "{:.0f}"
         for c in LABELS}, na_rep="n/a")
    config = {LABELS[c]: st.column_config.Column(LABELS[c], help=HELP[c]) for c in LABELS}
    config["Year"] = st.column_config.TextColumn("Year")
    st.dataframe(shown, hide_index=True, width="stretch", column_config=config,
                 height=36 * (len(table) + 1) + 3)  # tall enough to show every company
    st.caption("Click a column name to sort. A grey \"None\" means the ratio doesn't make sense, "
               "for example return on equity when equity is negative.")

st.caption("Learning project, not investment advice. Data: SEC EDGAR annual filings; "
           "market values from stockanalysis.com. Code: github.com/sebastiancj2024-arch/finance-dashboard")
