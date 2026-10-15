"""Loading layer: the ONLY place that knows file names and raw column names.

Every tool reads data through the functions here. When James's real pulls land
(or WRDS renames a column), this is the one file that changes.

By default data is read from the repo's snapshot_raw/ folder (data files are
git-ignored; each person puts their own WRDS pull there). Override with
ORCHID_SNAPSHOT=/some/other/folder.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import pandas as pd

# --- Snapshot location -------------------------------------------------------

def snapshot_dir() -> Path:
    """ORCHID_SNAPSHOT if set, otherwise the repo's own snapshot_raw/ folder."""
    path = os.environ.get("ORCHID_SNAPSHOT")
    if path:
        return Path(path).expanduser()
    return Path(__file__).resolve().parents[1] / "snapshot_raw"


# --- Look-ahead rule for annual fundamentals ---------------------------------
# comp.funda has no announcement date. Until we pull comp.fundq (which has rdq,
# the real report date), we assume annual figures become public this many days
# after fiscal year end. 90 days is conservative: large US filers must file the
# 10-K within 60 days. Replace with rdq as soon as fundq is in the snapshot.
ANNUAL_PUBLICATION_LAG_DAYS = 90

# CRSP/Compustat links we accept. LU/LC are the usual research links; LS covers
# a few S&P members (e.g. Eaton, Dayforce). Link priority P (primary) and C are
# standard; J marks a company's second share class (e.g. GOOG vs GOOGL).
LINK_TYPES = {"LU", "LC", "LS"}
LINK_PRIM = {"P", "C", "J"}
_PRIM_ORDER = {"P": 0, "C": 1, "J": 2}   # when a company has several, prefer P

# The full annual fundamentals file from James's S&P 500 pull.
FUNDA_FILE = "comp_funda_sp500.csv"

# Fundamentals items the tool serves: raw Compustat name -> (label, unit).
# Raw names are kept so gold scripts and tools speak the same language.
# Units follow Compustat: money in USD millions unless stated otherwise.
_M = "USD millions"
FUNDA_ITEMS = {
    # Income statement
    "sale": ("Net sales", _M),
    "revt": ("Total revenue", _M),
    "cogs": ("Cost of goods sold (excludes D&A)", _M),
    "xsga": ("Selling, general and administrative expense", _M),
    "xrd": ("Research and development expense", _M),
    "dp": ("Depreciation and amortization", _M),
    "ebitda": ("EBITDA", _M),
    "oibdp": ("Operating income before D&A", _M),
    "ebit": ("EBIT", _M),
    "oiadp": ("Operating income after D&A", _M),
    "xint": ("Interest expense", _M),
    "pi": ("Pretax income", _M),
    "txt": ("Income taxes", _M),
    "ib": ("Income before extraordinary items", _M),
    "ni": ("Net income", _M),
    "epspx": ("EPS, basic, excluding extraordinary items", "USD per share"),
    "epsfx": ("EPS, diluted, excluding extraordinary items", "USD per share"),
    # Balance sheet
    "at": ("Total assets", _M),
    "act": ("Current assets", _M),
    "lct": ("Current liabilities", _M),
    "che": ("Cash and short-term investments", _M),
    "rect": ("Receivables", _M),
    "invt": ("Inventories", _M),
    "ppent": ("Net property, plant and equipment", _M),
    "gdwl": ("Goodwill", _M),
    "intan": ("Intangible assets", _M),
    "lt": ("Total liabilities", _M),
    "dltt": ("Long-term debt", _M),
    "dlc": ("Debt in current liabilities", _M),
    "ceq": ("Common equity", _M),
    "seq": ("Stockholders' equity", _M),
    "pstk": ("Preferred stock", _M),
    # Cash flow
    "oancf": ("Operating cash flow", _M),
    "capx": ("Capital expenditures", _M),
    "ivncf": ("Investing cash flow", _M),
    "fincf": ("Financing cash flow", _M),
    "dvt": ("Dividends, total", _M),
    "prstkc": ("Purchase of common and preferred stock", _M),
    "sstk": ("Sale of common and preferred stock", _M),
    # Shares, price, people
    "csho": ("Common shares outstanding", "millions of shares"),
    "prcc_f": ("Share price at fiscal year end", "USD per share"),
    "emp": ("Employees", "thousands of people"),
}


@lru_cache(maxsize=1)
def companies() -> pd.DataFrame:
    """comp.company: one row per Compustat company (gvkey)."""
    cols = ["gvkey", "conm", "conml", "cik", "fic", "loc", "sic",
            "gsector", "ipodate", "dldte", "dlrsn"]
    df = pd.read_csv(snapshot_dir() / "comp_company.csv", dtype=str, usecols=cols)
    df["ipodate"] = pd.to_datetime(df["ipodate"], errors="coerce")
    df["dldte"] = pd.to_datetime(df["dldte"], errors="coerce")
    return df.set_index("gvkey", drop=False).sort_index()


@lru_cache(maxsize=1)
def links() -> pd.DataFrame:
    """crsp.ccmxpf_lnkhist filtered to accepted links, with clean types.

    Note: lpermno arrives as a float ("25881.0"); we convert to int here so
    joins never fail silently. Rows are ordered P before C before J, so the
    first live link for a company is its primary share class.
    """
    df = pd.read_csv(snapshot_dir() / "ccm_link.csv", dtype={"gvkey": str})
    df = df[df["linktype"].isin(LINK_TYPES) & df["linkprim"].isin(LINK_PRIM)]
    df = df.dropna(subset=["lpermno"]).copy()
    df["lpermno"] = df["lpermno"].astype(int)
    df["linkdt"] = pd.to_datetime(df["linkdt"])
    # A missing end date means the link is still live.
    df["linkenddt"] = pd.to_datetime(df["linkenddt"], errors="coerce").fillna(pd.Timestamp("2099-12-31"))
    df["_prim"] = df["linkprim"].map(_PRIM_ORDER)
    return df.sort_values(["gvkey", "_prim", "linkdt"]).drop(columns="_prim").reset_index(drop=True)


@lru_cache(maxsize=1)
def funda() -> pd.DataFrame:
    """Annual fundamentals (comp.funda, S&P 500 pull), plus a computed published_date.

    Reads only FUNDA_FILE, so the small pilot file can't override the full one.
    Rows with no fiscal year (pre-spinoff placeholders, e.g. Carrier before 2020)
    are dropped. If a company has two rows for one fiscal year (a fiscal
    year-end change), the later period end is kept.
    """
    df = pd.read_csv(snapshot_dir() / FUNDA_FILE, dtype={"gvkey": str})
    df = df.dropna(subset=["fyear"]).copy()
    df["gvkey"] = df["gvkey"].str.zfill(6)
    df["datadate"] = pd.to_datetime(df["datadate"])
    df["fyear"] = df["fyear"].astype(int)
    df["published_date"] = df["datadate"] + pd.Timedelta(days=ANNUAL_PUBLICATION_LAG_DAYS)
    df = df.sort_values(["gvkey", "fyear", "datadate"]).drop_duplicates(["gvkey", "fyear"], keep="last")
    return df.reset_index(drop=True)


@lru_cache(maxsize=1)
def names_history() -> pd.DataFrame:
    """Dated ticker AND name history from crsp_stocknames_v2.csv (CRSP v2).

    One row per (permno, ticker, issuernm, namedt, nameenddt) for ordinary
    common stock: sharetype NS + securitytype EQTY + securitysubtype COM.
    usincflg is deliberately NOT filtered: S&P members incorporated abroad
    (Accenture, Eaton, Medtronic) have usincflg = N.
    Tools map permno -> gvkey through links() on the as_of date.
    """
    cols = ["permno", "ticker", "issuernm", "namedt", "nameenddt",
            "sharetype", "securitytype", "securitysubtype"]
    df = pd.read_csv(snapshot_dir() / "crsp_stocknames_v2.csv", usecols=cols, dtype=str)
    df = df[(df["sharetype"] == "NS") & (df["securitytype"] == "EQTY")
            & (df["securitysubtype"] == "COM")].copy()
    df["permno"] = df["permno"].astype(int)
    df["ticker"] = df["ticker"].str.upper()   # may be missing for some name spells
    df["namedt"] = pd.to_datetime(df["namedt"])
    df["nameenddt"] = pd.to_datetime(df["nameenddt"])
    return df[["permno", "ticker", "issuernm", "namedt", "nameenddt"]].reset_index(drop=True)


def clear_cache() -> None:
    """Forget loaded files (used by tests, or after swapping in a new snapshot)."""
    for fn in (companies, links, funda, names_history):
        fn.cache_clear()
