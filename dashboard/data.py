"""Load company financials, and refresh them from the SEC.

data/companies.csv has six fiscal years for each company, taken from the annual reports
on SEC EDGAR. "filing" is the report's accession number, so every row can be traced back
to one document. Two columns aren't from the SEC:
  market_cap  in US dollars at the fiscal year-end, from stockanalysis.com
  usd_rate    Canadian dollars per US dollar on that date, from the Bank of Canada (1 for US companies)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "companies.csv"
CACHE_DIR = ROOT / "data" / "cache"

SEC_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"

# SEC "us-gaap" names for each column. When a company uses a different name, the next one is tried.
CONCEPTS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"],
    "net_income": ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "eps": ["EarningsPerShareDiluted"],
    "operating_cash_flow": ["NetCashProvidedByUsedInOperatingActivities"],
    "capital_spending": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "total_assets": ["Assets"],
    "current_assets": ["AssetsCurrent"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "total_liabilities": ["Liabilities"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
}
# Balance-sheet items are a value on one date. The others cover a whole year.
INSTANT = {"total_assets", "current_assets", "current_liabilities", "total_liabilities", "equity"}
ANNUAL_FORMS = {"10-K", "10-K/A", "20-F", "40-F"}


def load() -> pd.DataFrame:
    """All 19 companies, one row per fiscal year."""
    return pd.read_csv(CSV, dtype={"cik": str}, parse_dates=["end"])


def company(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Rows for one ticker, oldest year first."""
    out = df[df["ticker"] == ticker.upper()].sort_values("end").reset_index(drop=True)
    if out.empty:
        raise KeyError(f"{ticker} is not in the data. Tickers: {sorted(df['ticker'].unique())}")
    return out


# ---------------------------------------------------------------- SEC download

def _user_agent() -> str:
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if "@" not in ua:
        raise RuntimeError(
            "The SEC asks every script to say who is calling. Set it once per terminal:\n"
            '  export SEC_USER_AGENT="Your Name your.email@example.com"')
    return ua


def fetch_company_facts(cik: str, use_cache: bool = True) -> dict:
    """Download every reported number for one company (a big JSON file) from SEC EDGAR."""
    import requests  # imported here so the tests don't need the internet

    cik = str(cik).zfill(10)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f"CIK{cik}.json"
    if use_cache and cached.exists() and time.time() - cached.stat().st_mtime < 7 * 86400:
        return json.loads(cached.read_text())
    resp = requests.get(SEC_URL.format(cik=cik), headers={"User-Agent": _user_agent()}, timeout=30)
    resp.raise_for_status()
    cached.write_text(resp.text)
    time.sleep(0.2)  # SEC allows at most 10 requests a second
    return resp.json()


def _days(start: str, end: str) -> int:
    return (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days


def annual_entries(facts: dict, concept: str, unit: str = "USD", instant: bool = False) -> list[dict]:
    """The numbers reported for one concept in annual reports: one per date, or covering about a year."""
    entries = facts["facts"]["us-gaap"].get(concept, {}).get("units", {}).get(unit, [])
    entries = [e for e in entries if e.get("form") in ANNUAL_FORMS]
    if instant:
        return [e for e in entries if "start" not in e]
    return [e for e in entries if "start" in e and 350 <= _days(e["start"], e["end"]) <= 380]


def annual_values(facts: dict, concept: str, unit: str = "USD", instant: bool = False) -> dict[str, float]:
    """{fiscal-year-end date: value}. When a number was restated in a later report, the latest one wins."""
    entries = sorted(annual_entries(facts, concept, unit, instant), key=lambda e: e.get("filed", ""))
    return {e["end"]: e["val"] for e in entries}


def extract(facts: dict, field: str, currency: str = "USD") -> dict[str, float]:
    """{fiscal-year-end date: value} for one column, trying each name in CONCEPTS.

    currency is the one the company reports in (Canadian Pacific uses CAD).
    """
    unit = f"{currency}/shares" if field == "eps" else currency
    values: dict[str, float] = {}
    for concept in reversed(CONCEPTS[field]):  # names listed first are read last, so they win
        values.update(annual_values(facts, concept, unit, field in INSTANT))
    return values


def filings(facts: dict, currency: str = "USD") -> dict[str, str]:
    """{fiscal-year-end date: accession number} of the first annual report for each year."""
    entries = annual_entries(facts, "Assets", currency, instant=True)
    return {e["end"]: e["accn"] for e in sorted(entries, key=lambda e: e["filed"], reverse=True)}


def liabilities_from_totals(facts: dict, currency: str = "USD") -> dict[str, float]:
    """Total liabilities worked out as (liabilities + equity) - equity.

    Amazon, Coca-Cola, McDonald's, Nike, Shopify and Walmart don't report a total
    for liabilities, so it has to be calculated from two totals they do report.
    """
    both = annual_values(facts, "LiabilitiesAndStockholdersEquity", currency, instant=True)
    equity = {**annual_values(facts, "StockholdersEquity", currency, instant=True),
              **annual_values(facts, "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
                              currency, instant=True)}
    return {end: both[end] - equity[end] for end in both if end in equity}


def rows_from_facts(facts: dict, year_ends: list[str], currency: str = "USD") -> list[dict]:
    """One dict per fiscal-year-end date, with every field in CONCEPTS and the filing."""
    fields = {f: extract(facts, f, currency) for f in CONCEPTS}
    fields["total_liabilities"] = {**liabilities_from_totals(facts, currency), **fields["total_liabilities"]}
    fields["filing"] = filings(facts, currency)
    return [{"end": end, **{name: values.get(end) for name, values in fields.items()}} for end in year_ends]


def add_new_years(group: pd.DataFrame, facts: dict) -> pd.DataFrame:
    """Add an empty row for each fiscal year the SEC has that this company's rows don't have yet.

    Market value and exchange rates aren't in SEC filings, so they stay blank until someone adds them.
    """
    last = group.sort_values("end").iloc[-1]
    known = last["end"].strftime("%Y-%m-%d")
    new_ends = sorted(end for end in extract(facts, "revenue", last["currency"]) if end > known)
    keep = ["ticker", "name", "sector", "cik", "currency"]
    rate = 1.0 if last["currency"] == "USD" else None
    new = [{**last[keep].to_dict(), "usd_rate": rate, "fy": last["fy"] + i, "end": pd.Timestamp(end)}
           for i, end in enumerate(new_ends, start=1)]
    return pd.concat([group, pd.DataFrame(new)], ignore_index=True) if new else group


def refresh_company(group: pd.DataFrame, facts: dict) -> pd.DataFrame:
    """Fresh SEC numbers for one company. Keeps the saved number where the SEC has none."""
    group = add_new_years(group, facts).sort_values("end").reset_index(drop=True)
    ends = [d.strftime("%Y-%m-%d") for d in group["end"]]
    fresh = pd.DataFrame(rows_from_facts(facts, ends, group["currency"].iloc[0]))
    for field in CONCEPTS:
        new, saved = fresh[field].astype("float64"), group[field].astype("float64")
        # Old reports show profit per share before later stock splits, so a saved one is kept.
        group[field] = saved.fillna(new) if field == "eps" else new.fillna(saved)
    group["filing"] = fresh["filing"].fillna(group["filing"])
    return group


def refresh_from_sec() -> pd.DataFrame:
    """Download fresh numbers for every company and save data/companies.csv.

    Prints which companies have a new year that still needs a market value or an exchange rate.
    """
    current = load()
    out = []
    for ticker, group in current.groupby("ticker"):
        print(f"Downloading {ticker} ...")
        out.append(refresh_company(group, fetch_company_facts(group["cik"].iloc[0])))
    df = pd.concat(out, ignore_index=True)
    df["updated"] = dt.datetime.now(dt.UTC).date().isoformat()
    df.to_csv(CSV, index=False)
    print(f"Saved {len(df)} rows to {CSV}")
    latest = df.sort_values("end").groupby("ticker").tail(1)
    for column in ("market_cap", "usd_rate"):
        missing = sorted(latest.loc[latest[column].isna(), "ticker"])
        if missing:
            print(f"Add {column} for the newest year of: " + ", ".join(missing))
    return df


def last_updated(df: pd.DataFrame) -> str:
    """When the numbers were last refreshed, as text for the web page."""
    return f"{pd.to_datetime(df['updated']).max():%B %-d, %Y}"


if __name__ == "__main__":
    refresh_from_sec()
