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

# Standard CRSP/Compustat links (the usual research filter).
STANDARD_LINK_TYPES = {"LU", "LC"}
STANDARD_LINK_PRIM = {"P", "C"}

# Fundamentals items the tool will serve, with plain-English labels.
# Raw Compustat names are kept so gold scripts and tools speak the same language.
FUNDA_ITEMS = {
    "sale": "Net sales (USD millions)",
    "revt": "Total revenue (USD millions)",
    "cogs": "Cost of goods sold, excluding D&A (USD millions)",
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
    """crsp.ccmxpf_lnkhist filtered to standard links, with clean types.

    Note: lpermno arrives as a float ("25881.0"); we convert to int here so
    joins never fail silently.
    """
    df = pd.read_csv(snapshot_dir() / "ccm_link.csv", dtype={"gvkey": str})
    df = df[df["linktype"].isin(STANDARD_LINK_TYPES) & df["linkprim"].isin(STANDARD_LINK_PRIM)]
    df = df.dropna(subset=["lpermno"]).copy()
    df["lpermno"] = df["lpermno"].astype(int)
    df["linkdt"] = pd.to_datetime(df["linkdt"])
    # A missing end date means the link is still live.
    df["linkenddt"] = pd.to_datetime(df["linkenddt"], errors="coerce").fillna(pd.Timestamp("2099-12-31"))
    return df.sort_values(["gvkey", "linkdt"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def funda() -> pd.DataFrame:
    """Annual fundamentals (comp.funda), plus a computed published_date.

    Reads every funda*.csv in the snapshot folder, so the pilot file
    (pilot_funda_msft.csv) and the full pull both work without code changes.
    """
    files = sorted(snapshot_dir().glob("*funda*.csv"))
    if not files:
        raise RuntimeError("No funda CSV found in the snapshot folder.")
    df = pd.concat([pd.read_csv(f, dtype={"gvkey": str}) for f in files], ignore_index=True)
    df["gvkey"] = df["gvkey"].str.zfill(6)
    df["datadate"] = pd.to_datetime(df["datadate"])
    df["fyear"] = df["fyear"].astype(int)
    df["published_date"] = df["datadate"] + pd.Timedelta(days=ANNUAL_PUBLICATION_LAG_DAYS)
    df = df.drop_duplicates(subset=["gvkey", "fyear"], keep="last")
    return df.sort_values(["gvkey", "fyear"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def tickers() -> pd.DataFrame:
    """Dated ticker history from crsp_stocknames_v2.csv (CRSP v2 format).

    One row per (permno, ticker, namedt, nameenddt), restricted to ordinary US
    common stock. In v2 there is no shrcd; common stock is identified by
    sharetype NS + securitytype EQTY + securitysubtype COM + usincflg Y.
    Tools map permno -> gvkey through links() on the as_of date.
    """
    cols = ["permno", "ticker", "issuernm", "namedt", "nameenddt",
            "sharetype", "securitytype", "securitysubtype", "usincflg"]
    df = pd.read_csv(snapshot_dir() / "crsp_stocknames_v2.csv", usecols=cols, dtype=str)
    df = df[(df["sharetype"] == "NS") & (df["securitytype"] == "EQTY")
            & (df["securitysubtype"] == "COM") & (df["usincflg"] == "Y")]
    df = df.dropna(subset=["ticker"]).copy()
    df["permno"] = df["permno"].astype(int)
    df["ticker"] = df["ticker"].str.upper()
    df["namedt"] = pd.to_datetime(df["namedt"])
    df["nameenddt"] = pd.to_datetime(df["nameenddt"])
    return df[["permno", "ticker", "issuernm", "namedt", "nameenddt"]].reset_index(drop=True)


def clear_cache() -> None:
    """Forget loaded files (used by tests, or after swapping in a new snapshot)."""
    for fn in (companies, links, funda, tickers):
        fn.cache_clear()
