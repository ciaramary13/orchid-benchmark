"""Loading layer: the ONLY place that knows file names and raw column names.

Every tool reads data through the functions here. When James's real pulls land
(or WRDS renames a column), this is the one file that changes.

By default data is read from the repo's snapshot_raw/ folder. Override with
ORCHID_SNAPSHOT=/some/other/folder.
"""

from __future__ import annotations

import io
import os
import zipfile
from functools import lru_cache
from pathlib import Path

import pandas as pd

# Nothing after this date exists for the tools, even where a file runs longer
# (the Fama-French and FRED files were downloaded in 2026).
SNAPSHOT_END = pd.Timestamp("2025-12-31")

# --- Snapshot location -------------------------------------------------------

def snapshot_dir() -> Path:
    """ORCHID_SNAPSHOT if set, otherwise the repo's own snapshot_raw/ folder."""
    path = os.environ.get("ORCHID_SNAPSHOT")
    if path:
        return Path(path).expanduser()
    return Path(__file__).resolve().parents[1] / "snapshot_raw"


# --- Look-ahead rule for fundamentals ----------------------------------------
# A period counts as public on its published_date from James's report-date files:
# the earnings announcement (rdq) where Compustat has one, otherwise period end
# plus these fallback lags. rdq is the press release, so items that only appear
# in the 10-K (e.g. employees) are treated as public a few weeks early.
ANNUAL_PUBLICATION_LAG_DAYS = 90
QUARTERLY_PUBLICATION_LAG_DAYS = 45

# CRSP/Compustat links we accept. LU/LC are the usual research links; LS covers
# a few S&P members (e.g. Eaton, Dayforce). Link priority P (primary) and C are
# standard; J marks a company's second share class (e.g. GOOG vs GOOGL).
LINK_TYPES = {"LU", "LC", "LS"}
LINK_PRIM = {"P", "C", "J"}
_PRIM_ORDER = {"P": 0, "C": 1, "J": 2}   # when a company has several, prefer P

# The full annual and quarterly fundamentals files from James's S&P 500 pull.
FUNDA_FILE = "comp_funda_sp500.csv"
FUNDQ_FILE = "comp_fundq_sp500.csv"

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

# Quarterly items: raw comp.fundq name -> (label, unit). Cash-flow items end in
# "y" because Compustat stores them year-to-date (Q4 minus Q3 = fourth quarter).
FUNDQ_ITEMS = {
    "saleq": ("Net sales", _M),
    "revtq": ("Total revenue", _M),
    "cogsq": ("Cost of goods sold (excludes D&A)", _M),
    "xsgaq": ("Selling, general and administrative expense", _M),
    "xrdq": ("Research and development expense", _M),
    "dpq": ("Depreciation and amortization", _M),
    "oibdpq": ("Operating income before D&A", _M),
    "oiadpq": ("Operating income after D&A", _M),
    "xintq": ("Interest expense", _M),
    "piq": ("Pretax income", _M),
    "txtq": ("Income taxes", _M),
    "ibq": ("Income before extraordinary items", _M),
    "niq": ("Net income", _M),
    "epspxq": ("EPS, basic, excluding extraordinary items", "USD per share"),
    "epsfxq": ("EPS, diluted, excluding extraordinary items", "USD per share"),
    "atq": ("Total assets", _M),
    "actq": ("Current assets", _M),
    "lctq": ("Current liabilities", _M),
    "cheq": ("Cash and short-term investments", _M),
    "rectq": ("Receivables", _M),
    "invtq": ("Inventories", _M),
    "ppentq": ("Net property, plant and equipment", _M),
    "gdwlq": ("Goodwill", _M),
    "intanq": ("Intangible assets", _M),
    "ltq": ("Total liabilities", _M),
    "dlttq": ("Long-term debt", _M),
    "dlcq": ("Debt in current liabilities", _M),
    "ceqq": ("Common equity", _M),
    "seqq": ("Stockholders' equity", _M),
    "pstkq": ("Preferred stock", _M),
    "oancfy": ("Operating cash flow, fiscal year to date", _M),
    "capxy": ("Capital expenditures, fiscal year to date", _M),
    "dvy": ("Dividends, fiscal year to date", _M),
    "cshoq": ("Common shares outstanding", "millions of shares"),
    "prccq": ("Share price at quarter end", "USD per share"),
}

# Futures quote units by Datastream root, confirmed from price levels in
# multiasset_pull.ipynb (section 7). Cents and "100 minus yield" are the traps.
FUTURES_QUOTE_UNITS = {
    **{r: "USD per contract unit" for r in
       ["CL", "RN", "NG", "NV", "XB", "HG", "GC", "JL", "JA", "JM",
        "AA", "LGI", "LGP", "PBL", "CC", "SM"]},
    **{r: "US cents per contract unit" for r in
       ["1S", "1X", "1Z", "CT", "KC", "SB", "SH", "JO", "LC", "FC", "LH"]},
    **{r: "percent of face value" for r in ["TY", "RX", "IK", "G", "JB", "CN"]},
    "XM": "index: 100 minus annual yield in percent (ASX convention)",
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


def _published_dates(file: str, fallback_days: int, df: pd.DataFrame) -> pd.Series:
    """published_date for each (gvkey, datadate) row of df, from a report-date file;
    period end + fallback_days where the file has no row."""
    rd = pd.read_csv(snapshot_dir() / file, dtype={"gvkey": str},
                     usecols=["gvkey", "datadate", "published_date"])
    rd["gvkey"] = rd["gvkey"].str.zfill(6)
    rd["datadate"] = pd.to_datetime(rd["datadate"])
    rd["published_date"] = pd.to_datetime(rd["published_date"])
    rd = rd.drop_duplicates(["gvkey", "datadate"], keep="last")
    out = df[["gvkey", "datadate"]].merge(rd, on=["gvkey", "datadate"], how="left")["published_date"]
    return out.fillna(df["datadate"].reset_index(drop=True) + pd.Timedelta(days=fallback_days)).values


@lru_cache(maxsize=1)
def funda() -> pd.DataFrame:
    """Annual fundamentals (comp.funda, S&P 500 pull), plus published_date.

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
    df = df.reset_index(drop=True)
    df["published_date"] = _published_dates("report_dates_annual_sp500.csv",
                                            ANNUAL_PUBLICATION_LAG_DAYS, df)
    df = df.sort_values(["gvkey", "fyear", "datadate"]).drop_duplicates(["gvkey", "fyear"], keep="last")
    return df.reset_index(drop=True)


@lru_cache(maxsize=1)
def fundq() -> pd.DataFrame:
    """Quarterly fundamentals (comp.fundq), plus published_date. Two companies
    changed fiscal year-end (Deckers 2014, Viacom 2009); the later row is kept."""
    df = pd.read_csv(snapshot_dir() / FUNDQ_FILE, dtype={"gvkey": str})
    df = df.dropna(subset=["fyearq", "fqtr"]).copy()
    df["gvkey"] = df["gvkey"].str.zfill(6)
    df["datadate"] = pd.to_datetime(df["datadate"])
    df["fyearq"] = df["fyearq"].astype(int)
    df["fqtr"] = df["fqtr"].astype(int)
    df = df.reset_index(drop=True)
    df["published_date"] = _published_dates("report_dates_quarterly_sp500.csv",
                                            QUARTERLY_PUBLICATION_LAG_DAYS, df)
    df = df.sort_values(["gvkey", "fyearq", "fqtr", "datadate"])
    return df.drop_duplicates(["gvkey", "fyearq", "fqtr"], keep="last").reset_index(drop=True)


# --- CRSP stock prices and index membership ----------------------------------

@lru_cache(maxsize=1)
def msf() -> pd.DataFrame:
    """CRSP monthly stock file (CIZ). mthcap and shrout are in thousands;
    mthret/mthretx are decimals; a missing price or return stays missing."""
    cols = ["permno", "mthcaldt", "mthprc", "mthprcflg", "mthret", "mthretx",
            "mthretflg", "mthcap", "mthvol", "shrout", "tradingstatusflg"]
    df = pd.read_csv(snapshot_dir() / "crsp_msf_v2_sp500.csv", usecols=cols)
    df["mthcaldt"] = pd.to_datetime(df["mthcaldt"])
    return df.sort_values(["permno", "mthcaldt"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def dsf() -> pd.DataFrame:
    """CRSP daily stock file (CIZ), same units as msf()."""
    cols = ["permno", "dlycaldt", "dlyprc", "dlyprcflg", "dlyret", "dlyretx",
            "dlyretmissflg", "dlycap", "dlyvol", "shrout", "tradingstatusflg"]
    df = pd.read_parquet(snapshot_dir() / "crsp_dsf_v2_sp500.parquet", columns=cols)
    df["permno"] = df["permno"].astype(int)
    df["dlycaldt"] = pd.to_datetime(df["dlycaldt"])
    return df.sort_values(["permno", "dlycaldt"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def sp500_members() -> pd.DataFrame:
    """S&P 500 membership spells (crsp.dsp500list_v2): permno, start, end."""
    df = pd.read_csv(snapshot_dir() / "sp500_members.csv")
    df["mbrstartdt"] = pd.to_datetime(df["mbrstartdt"])
    df["mbrenddt"] = pd.to_datetime(df["mbrenddt"])
    return df[["permno", "mbrstartdt", "mbrenddt"]].sort_values(["mbrstartdt", "permno"]).reset_index(drop=True)


# --- Fama-French factors -----------------------------------------------------

def _french_table(zip_name: str) -> pd.DataFrame:
    """First table of a Ken French CSV zip (the monthly or daily block, before
    the annual one), in percent as published. Index = period end date."""
    with zipfile.ZipFile(snapshot_dir() / zip_name) as z:
        lines = z.read(z.namelist()[0]).decode("latin1").splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip().startswith(","))
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].strip()), len(lines))
    df = pd.read_csv(io.StringIO("\n".join(lines[start:end])), skipinitialspace=True)
    key = df.columns[0]
    df = df.rename(columns={key: "period"})
    df.columns = [c.strip() for c in df.columns]
    p = df["period"].astype(str).str.strip()
    if p.str.len().max() == 8:
        df["date"] = pd.to_datetime(p, format="%Y%m%d")
    else:
        df["date"] = pd.to_datetime(p, format="%Y%m") + pd.offsets.MonthEnd(0)
    return df.drop(columns="period").set_index("date").sort_index()


@lru_cache(maxsize=2)
def factors(frequency: str) -> pd.DataFrame:
    """Fama-French 3 factors + RF (and momentum, monthly only), in percent."""
    if frequency == "daily":
        return _french_table("ff3_daily.zip")
    ff = _french_table("ff3_monthly.zip")
    mom = _french_table("momentum_monthly.zip")
    mom.columns = ["Mom"]
    return ff.join(mom, how="left")


# --- Rates, FX, futures ------------------------------------------------------

# Treasury curve columns in fred_treasury_curve.csv (percent, "." on holidays).
CURVE_SERIES = {"1M": "DGS1MO", "3M": "DGS3MO", "6M": "DGS6MO", "1Y": "DGS1",
                "2Y": "DGS2", "3Y": "DGS3", "5Y": "DGS5", "7Y": "DGS7",
                "10Y": "DGS10", "20Y": "DGS20", "30Y": "DGS30"}


@lru_cache(maxsize=1)
def treasury_curve() -> pd.DataFrame:
    """Daily constant-maturity yields, percent. Holidays stay as rows with NaN."""
    df = pd.read_csv(snapshot_dir() / "fred_treasury_curve.csv", na_values=".")
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


@lru_cache(maxsize=1)
def tbill_monthly() -> pd.Series:
    """FRED TB3MS: 3-month T-bill, monthly average, percent per year (dated the 1st)."""
    df = pd.read_csv(snapshot_dir() / "fred_TB3MS.csv", na_values=".")
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")["value"].sort_index()


@lru_cache(maxsize=1)
def fx() -> pd.DataFrame:
    """Datastream FX: one row per (currency, rate type, date). ccy_per_usd is
    always currency units per 1 USD, whatever way Datastream quoted the series."""
    cols = ["currency", "ratetype", "exratedate", "ccy_per_usd"]
    df = pd.read_parquet(snapshot_dir() / "ds_fx_daily.parquet", columns=cols)
    df["ccy_per_usd"] = df["ccy_per_usd"].astype(float)
    return df.sort_values(["currency", "ratetype", "exratedate"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def futures() -> pd.DataFrame:
    """Commodity and bond futures: daily settlement per contract (Datastream)."""
    cols = ["root", "exchtickersymb", "contrname", "dsmnem", "contrdate", "isocurrcode",
            "lasttrddate", "firstnoticedate", "date_", "settlement", "volume", "openinterest"]
    df = pd.read_parquet(snapshot_dir() / "ds_futures_daily.parquet", columns=cols)
    for c in ["settlement", "volume", "openinterest"]:
        df[c] = df[c].astype(float)
    return df.sort_values(["root", "dsmnem", "date_"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def futures_terms() -> pd.DataFrame:
    """One row per contract: exchange, category, contract size."""
    df = pd.read_csv(snapshot_dir() / "ds_futures_terms.csv")
    return df.rename(columns={"id": "root"}).drop_duplicates("dsmnem").set_index("dsmnem")


# --- I/B/E/S -----------------------------------------------------------------

@lru_cache(maxsize=1)
def ibes_links() -> pd.DataFrame:
    """I/B/E/S ticker <-> CRSP permno, with validity dates (I/B/E/S tickers are
    not exchange tickers: Meta is FBK)."""
    df = pd.read_csv(snapshot_dir() / "ibes_crsp_link_sp500.csv")
    df["sdate"] = pd.to_datetime(df["sdate"])
    df["edate"] = pd.to_datetime(df["edate"])
    return df


@lru_cache(maxsize=2)
def ibes_consensus(basis: str) -> pd.DataFrame:
    """Monthly EPS consensus. basis 'unadjusted' = per-share values as the Street
    saw them then; 'adjusted' = restated for every later split (and carries the
    actual on the same basis)."""
    name = "ibes_statsumu_epsus_sp500.parquet" if basis == "unadjusted" else "ibes_statsum_epsus_sp500.parquet"
    df = pd.read_parquet(snapshot_dir() / name)
    for c in ["statpers", "fpedats"] + (["anndats_act"] if "anndats_act" in df else []):
        df[c] = pd.to_datetime(df[c])
    num = ["numest", "numup", "numdown", "medest", "meanest", "stdev", "highest", "lowest"]
    df[num + (["actual"] if "actual" in df else [])] = df[num + (["actual"] if "actual" in df else [])].astype(float)
    return df.drop_duplicates().reset_index(drop=True)


@lru_cache(maxsize=1)
def ibes_actuals() -> pd.DataFrame:
    """Reported EPS (unadjusted, as announced). available_date = announcement
    day, or the next day when it came after the 16:00 close."""
    df = pd.read_parquet(snapshot_dir() / "ibes_actu_epsus_sp500.parquet")
    df["pends"] = pd.to_datetime(df["pends"])
    df["anndats"] = pd.to_datetime(df["anndats"])
    df["value"] = df["value"].astype(float)
    after_close = df["anntims"].astype(str) > "16:00:00"
    df["available_date"] = df["anndats"] + pd.to_timedelta(after_close.astype(int), unit="D")
    return df.drop_duplicates(["ticker", "pends", "pdicity", "value"]).reset_index(drop=True)


# --- CRSP mutual funds -------------------------------------------------------

@lru_cache(maxsize=1)
def mf_names() -> pd.DataFrame:
    """Fund share-class name spells (ticker, name, flags) with validity dates."""
    cols = ["crsp_fundno", "chgdt", "chgenddt", "crsp_portno", "fund_name", "ticker",
            "mgmt_name", "index_fund_flag", "et_flag", "retail_fund", "inst_fund",
            "first_offer_dt", "end_dt", "dead_flag"]
    df = pd.read_parquet(snapshot_dir() / "crsp_mf_names.parquet", columns=cols)
    for c in ["chgdt", "chgenddt", "first_offer_dt", "end_dt"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["crsp_fundno"] = df["crsp_fundno"].astype(int)
    df["ticker"] = df["ticker"].astype("string").str.upper()
    return df


@lru_cache(maxsize=1)
def mf_monthly() -> pd.DataFrame:
    """Monthly return (decimal, net of fees), NAV (USD) and TNA (USD millions)."""
    df = pd.read_parquet(snapshot_dir() / "crsp_mf_monthly.parquet")
    df["caldt"] = pd.to_datetime(df["caldt"])
    df["crsp_fundno"] = df["crsp_fundno"].astype(int)
    for c in ["mtna", "mret", "mnav"]:
        df[c] = df[c].astype(float)
    return df.sort_values(["crsp_fundno", "caldt"]).reset_index(drop=True)


# An expense ratio counts as public this long after the fund's fiscal year-end
# (annual report), per mutualfund_pull.ipynb.
FUND_FEES_LAG_DAYS = 70
# Fund holdings count as public this long after the report date.
FUND_HOLDINGS_LAG_DAYS = 60


@lru_cache(maxsize=1)
def mf_fees() -> pd.DataFrame:
    """Expense ratio, management fee, 12b-1 (decimals) and turnover per share class."""
    df = pd.read_csv(snapshot_dir() / "crsp_mf_fees.csv")
    for c in ["begdt", "enddt", "fiscal_yearend"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["available_date"] = df["fiscal_yearend"].fillna(df["enddt"]) + pd.Timedelta(days=FUND_FEES_LAG_DAYS)
    return df


@lru_cache(maxsize=1)
def mf_style() -> pd.DataFrame:
    df = pd.read_csv(snapshot_dir() / "crsp_mf_style.csv")
    df["begdt"] = pd.to_datetime(df["begdt"], errors="coerce")
    df["enddt"] = pd.to_datetime(df["enddt"], errors="coerce")
    return df


@lru_cache(maxsize=1)
def mf_holdings() -> pd.DataFrame:
    """Top-50 holdings per portfolio and report date (percent_tna is percent)."""
    df = pd.read_parquet(snapshot_dir() / "crsp_mf_holdings_top50.parquet")
    df["report_dt"] = pd.to_datetime(df["report_dt"])
    df["available_date"] = df["report_dt"] + pd.Timedelta(days=FUND_HOLDINGS_LAG_DAYS)
    return df


@lru_cache(maxsize=1)
def names_history() -> pd.DataFrame:
    """Dated ticker, name AND SIC history from crsp_stocknames_v2.csv (CRSP v2).

    One row per (permno, ticker, issuernm, namedt, nameenddt) for ordinary
    common stock: sharetype NS + securitytype EQTY + securitysubtype COM.
    usincflg is deliberately NOT filtered: S&P members incorporated abroad
    (Accenture, Eaton, Medtronic) have usincflg = N.
    Tools map permno -> gvkey through links() on the as_of date.
    """
    cols = ["permno", "ticker", "issuernm", "siccd", "namedt", "nameenddt",
            "sharetype", "securitytype", "securitysubtype"]
    df = pd.read_csv(snapshot_dir() / "crsp_stocknames_v2.csv", usecols=cols, dtype=str)
    df = df[(df["sharetype"] == "NS") & (df["securitytype"] == "EQTY")
            & (df["securitysubtype"] == "COM")].copy()
    df["permno"] = df["permno"].astype(int)
    df["ticker"] = df["ticker"].str.upper()   # may be missing for some name spells
    df["namedt"] = pd.to_datetime(df["namedt"])
    df["nameenddt"] = pd.to_datetime(df["nameenddt"])
    df["siccd"] = pd.to_numeric(df["siccd"], errors="coerce").astype("Int64")
    return df[["permno", "ticker", "issuernm", "siccd", "namedt", "nameenddt"]].reset_index(drop=True)


def clear_cache() -> None:
    """Forget loaded files (used by tests, or after swapping in a new snapshot)."""
    for fn in (companies, links, funda, fundq, names_history, msf, dsf, sp500_members,
               factors, treasury_curve, tbill_monthly, fx, futures, futures_terms,
               ibes_links, ibes_consensus, ibes_actuals, mf_names, mf_monthly,
               mf_fees, mf_style, mf_holdings):
        fn.cache_clear()
