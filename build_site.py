"""Build the data file for the web app:  python build_site.py

The ratios, ratings and sentences on the site are worked out here in Python and saved in
site/data.json. The page itself only works out the valuation, because the reader can change it.
The grocery project comes from its Excel workbook and is saved in site/grocers.json.
"""
import json
from pathlib import Path

import pandas as pd

from dashboard import grocers
from dashboard.data import company, last_updated, load
from dashboard.display import HELP, LABELS, calculations, fmt
from dashboard.peers import peer_tickers, typical_peer
from dashboard.rating import (
    CUTOFFS,
    LOWER_IS_BETTER,
    SCORED,
    WORDS,
    describe,
    rate,
    score,
    verdict,
)
from dashboard.ratios import add_ratios
from dashboard.summary import summarize

OUTPUT = Path(__file__).parent / "site" / "data.json"
GROCERS = OUTPUT.with_name("grocers.json")
YEARS = 5  # the oldest saved year is only used to work out growth
FIGURES = {"revenue": "revenue", "profit": "net_income", "eps": "eps", "operatingCash": "operating_cash_flow",
           "capitalSpending": "capital_spending", "freeCash": "free_cash", "assets": "total_assets",
           "liabilities": "total_liabilities", "equity": "equity", "marketValue": "market_cap"}


def clean(value):
    """JSON has no NaN, so blanks become null."""
    return None if value is None or pd.isna(value) else float(value)


def year_data(df: pd.DataFrame, i: int) -> dict:
    """Everything the page shows for one company in one fiscal year."""
    so_far = df.iloc[: i + 1]
    row = so_far.iloc[-1]
    ratios = {}
    for col, math in zip(LABELS, calculations(so_far)):
        points = rate(row[col], col)
        if points is None:
            word, reading = "n/a", math["Result"].removeprefix("n/a: ").capitalize() + "."
        else:
            word, reading = describe(row[col], col)
        ratios[col] = {"value": clean(row[col]), "text": fmt(row[col], col), "rating": points,
                       "word": word, "reading": reading, "math": math["Calculation"]}
    accession = row["filing"].replace("-", "")
    return {"year": int(row["fy"]), "end": f"{row['end']:%Y-%m-%d}", "usdRate": row["usd_rate"],
            "report": f"https://www.sec.gov/Archives/edgar/data/{int(row['cik'])}/{accession}/{row['filing']}-index.htm",
            **{name: clean(row[column]) for name, column in FIGURES.items()},
            "score": score(row), "verdict": verdict(row), "summary": summarize(so_far), "ratios": ratios}


def site_data() -> dict:
    data = load()
    frames = {t: add_ratios(company(data, t)) for t in sorted(data["ticker"].unique())}
    companies = []
    for ticker, df in frames.items():
        first = df.iloc[0]
        peers, same_sector = peer_tickers(frames, ticker)
        typical = typical_peer(frames, peers)
        companies.append({
            "ticker": ticker, "name": first["name"].split(" (")[0], "fullName": first["name"],
            "sector": first["sector"], "currency": first["currency"], "cik": first["cik"],
            "peers": peers if same_sector else [], "typical": {c: fmt(typical[c], c) for c in LABELS},
            "years": [year_data(df, i) for i in range(max(1, len(df) - YEARS), len(df))]})
    ratios = [{"key": c, "name": LABELS[c], "what": HELP[c], "okay": fmt(CUTOFFS[c][0], c), "strong": fmt(CUTOFFS[c][1], c),
               "cutoffs": CUTOFFS[c], "words": WORDS[c], "lowerIsBetter": c in LOWER_IS_BETTER, "scored": c in SCORED}
              for c in LABELS]
    return {"updated": last_updated(data), "ratios": ratios, "companies": companies}


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(site_data(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {OUTPUT}")
    typed_in = grocers.load()
    if typed_in:
        project = grocers.site_project(typed_in)
        GROCERS.write_text(json.dumps(project, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Saved {GROCERS} ({'finished' if project['done'] else 'draft'})")
