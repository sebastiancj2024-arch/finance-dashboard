"""Tests for dashboard/peers.py."""
import pandas as pd

from dashboard.data import company, load
from dashboard.peers import peer_tickers, typical_peer
from dashboard.ratios import add_ratios

DATA = load()
COMPANIES = {t: add_ratios(company(DATA, t)) for t in sorted(DATA["ticker"].unique())}


def test_peers_share_the_sector():
    tickers, same_sector = peer_tickers(COMPANIES, "AAPL")
    assert same_sector and set(tickers) == {"MSFT", "NVDA", "SHOP"}


def test_small_sectors_use_every_other_company():
    tickers, same_sector = peer_tickers(COMPANIES, "JNJ")  # the only health care company
    assert not same_sector and len(tickers) == 18 and "JNJ" not in tickers


def test_typical_peer_is_the_median():
    margins = [COMPANIES[t]["margin"].iloc[-1] for t in ("MSFT", "NVDA", "SHOP")]
    assert typical_peer(COMPANIES, ["MSFT", "NVDA", "SHOP"])["margin"] == sorted(margins)[1]


def test_typical_peer_skips_blanks():
    assert not pd.isna(typical_peer(COMPANIES, ["MCD", "NKE", "QSR"])["roe"])  # McDonald's has none
