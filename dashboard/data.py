"""Load company financials.

Two sources:
1. load_sample()  - the numbers from the Stock Ratio Analyzer (SEC EDGAR, fiscal 2021-2026),
                     saved in data/sample/companies.csv. Works offline. The latest year also has
                     debt, cash, receivables and interest income (stockanalysis.com, Dec 2026).
2. refresh_from_sec() - downloads fresh numbers from SEC EDGAR (free, official), including
                     debt, cash, receivables and interest income. Saves to data/companies.csv.

You don't need to change this file to finish the project. Read it so you can explain
where every number comes from.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_CSV = ROOT / "data" / "sample" / "companies.csv"
LIVE_CSV = ROOT / "data" / "companies.csv"
CACHE_DIR = ROOT / "data" / "cache"

SEC_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"

# SEC "us-gaap" concept names. When a company uses a different name, the next one is tried.
# Items listed under "sum" are added together (for example current debt + long-term debt).
CONCEPTS = {
    "revenue": {"first": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"]},
    "net_income": {"first": ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]},
    "eps": {"first": ["EarningsPerShareDiluted"], "unit": "USD/shares"},
    "current_assets": {"first": ["AssetsCurrent"]},
    "current_liabilities": {"first": ["LiabilitiesCurrent"]},
    "total_liabilities": {"first": ["Liabilities"]},
    "equity": {"first": ["StockholdersEquity",
                         "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]},
    # Interest-bearing debt: short-term borrowings + commercial paper + long-term debt (current and non-current).
    # Lease liabilities are left out.
    "debt": {"sum": ["ShortTermBorrowings", "CommercialPaper", "LongTermDebtCurrent", "LongTermDebtNoncurrent"],
             "fallback": ["LongTermDebt", "DebtCurrent"]},
    # Cash plus interest-bearing securities.
    "cash_and_securities": {"sum": ["CashAndCashEquivalentsAtCarryingValue", "MarketableSecuritiesCurrent",
                                    "ShortTermInvestments"]},
    "receivables": {"first": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"]},
    # Interest earned on cash and investments.
    "interest_income": {"first": ["InvestmentIncomeInterest", "InterestIncomeOther", "InvestmentIncomeInterestAndDividend"]},
}
INSTANT = {"current_assets", "current_liabilities", "total_liabilities", "equity", "debt",
           "cash_and_securities", "receivables"}  # balance-sheet items: a value on one date
ANNUAL_FORMS = {"10-K", "10-K/A", "20-F", "40-F"}


def load_sample() -> pd.DataFrame:
    """All 19 companies, one row per fiscal year, from data/sample/companies.csv."""
    return pd.read_csv(SAMPLE_CSV, dtype={"cik": str}, parse_dates=["end"])


def load() -> pd.DataFrame:
    """Fresh SEC data if you have run refresh_from_sec(), otherwise the sample."""
    path = LIVE_CSV if LIVE_CSV.exists() else SAMPLE_CSV
    return pd.read_csv(path, dtype={"cik": str}, parse_dates=["end"])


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


def annual_values(facts: dict, concept: str, unit: str = "USD", instant: bool = False) -> dict[str, float]:
    """{fiscal-year-end date: value} for one concept, taken from annual reports only.

    Duration items (revenue, income) must cover about a year. When a number was
    reported more than once (restated in a later report), the latest filing wins.
    """
    try:
        entries = facts["facts"]["us-gaap"][concept]["units"][unit]
    except KeyError:
        return {}
    best: dict[str, tuple[str, float]] = {}
    for e in entries:
        if e.get("form") not in ANNUAL_FORMS:
            continue
        if not instant:
            if "start" not in e or not 350 <= _days(e["start"], e["end"]) <= 380:
                continue
        elif "start" in e:
            continue
        filed = e.get("filed", "")
        if e["end"] not in best or filed > best[e["end"]][0]:
            best[e["end"]] = (filed, e["val"])
    return {end: val for end, (filed, val) in best.items()}


def extract(facts: dict, field: str) -> dict[str, float]:
    """Apply the CONCEPTS rules for one field: first match, or a sum of parts."""
    rule = CONCEPTS[field]
    unit = rule.get("unit", "USD")
    instant = field in INSTANT
    if "first" in rule:
        merged: dict[str, float] = {}
        for c in reversed(rule["first"]):  # earlier names win
            merged.update(annual_values(facts, c, unit, instant))
        return merged
    total: dict[str, float] = {}
    for c in rule["sum"]:
        for end, val in annual_values(facts, c, unit, instant).items():
            total[end] = total.get(end, 0) + val
    if not total:
        for c in rule.get("fallback", []):
            for end, val in annual_values(facts, c, unit, instant).items():
                total[end] = total.get(end, 0) + val
    return total


def rows_from_facts(facts: dict, year_ends: list[str]) -> list[dict]:
    """One dict per fiscal-year-end date, with every field in CONCEPTS."""
    fields = {f: extract(facts, f) for f in CONCEPTS}
    return [{"end": end, **{f: fields[f].get(end) for f in CONCEPTS}} for end in year_ends]


def refresh_from_sec() -> pd.DataFrame:
    """Download fresh numbers for every company in the sample and save data/companies.csv.

    Market value isn't in SEC filings, so it is kept from the sample
    (source: stockanalysis.com, at each fiscal year end).
    """
    sample = load_sample()
    out = []
    for ticker, group in sample.groupby("ticker"):
        print(f"Downloading {ticker} ...")
        facts = fetch_company_facts(group["cik"].iloc[0])
        ends = [d.strftime("%Y-%m-%d") for d in group["end"]]
        fresh = pd.DataFrame(rows_from_facts(facts, ends))
        fresh["end"] = pd.to_datetime(fresh["end"])
        merged = group.merge(fresh, on="end", how="left", suffixes=("_old", ""))
        for c in CONCEPTS:  # use the fresh number; keep the sample's where SEC had none
            if c + "_old" in merged:
                merged[c] = merged[c].fillna(merged.pop(c + "_old"))
        out.append(merged)
    df = pd.concat(out, ignore_index=True)[sample.columns]
    LIVE_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(LIVE_CSV, index=False)
    print(f"Saved {len(df)} rows to {LIVE_CSV}")
    return df


if __name__ == "__main__":
    refresh_from_sec()
