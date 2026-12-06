# Shared readers for the gold scripts in Ciara's December expansion tasks (hedge fund and private equity).
# Like gold/_common.py, these read the frozen snapshot directly, never the agent's tools, so the gold
# answers are an independent check on the tools. Run every gold script from the repository root.

import csv
import io
import os
import zipfile

import numpy as np
import pandas as pd

from _common import RAW, _load

SNAPSHOT_END_MONTH = "2025-12"


# ---- rates ----

def curve():
    """FRED constant-maturity Treasury yields (percent), one row per date; holidays dropped."""
    def read():
        d = pd.read_csv(os.path.join(RAW, "fred_treasury_curve.csv"), na_values=["."], parse_dates=["date"])
        return d.dropna(subset=["DGS10"]).set_index("date").sort_index()
    return _load("curve", read)


def curve_on(date, cols):
    c = curve()
    d = pd.Timestamp(date)
    if d not in c.index:
        raise ValueError(f"no curve row on {date}")
    row = c.loc[d, cols]
    if row.isna().any():
        raise ValueError(f"missing maturities on {date}")
    return row.astype(float)


def last_curve_date(year):
    c = curve()
    return c[c.index.year == year].index.max()


# ---- FX (currency per 1 USD, never inverted) ----

def fx():
    def read():
        d = pd.read_parquet(os.path.join(RAW, "ds_fx_daily.parquet"),
                            columns=["currency", "ratetype", "exratedate", "ccy_per_usd"])
        d["exratedate"] = pd.to_datetime(d["exratedate"])
        return d
    return _load("fx", read)


def fx_on(currency, ratetype, date):
    f = fx()
    r = f[(f["currency"] == currency) & (f["ratetype"] == ratetype) & (f["exratedate"] == pd.Timestamp(date))]
    if len(r) != 1 or pd.isna(r["ccy_per_usd"].iloc[0]):
        raise ValueError(f"{currency} {ratetype}: expected one rate on {date}")
    return float(r["ccy_per_usd"].iloc[0])


# ---- futures ----

def futures():
    def read():
        d = pd.read_parquet(os.path.join(RAW, "ds_futures_daily.parquet"),
                            columns=["root", "exchtickersymb", "dsmnem", "contrname", "unitdesc", "isocurrcode",
                                     "lasttrddate", "date_", "settlement", "volume", "openinterest"])
        d["date_"] = pd.to_datetime(d["date_"])
        d["lasttrddate"] = pd.to_datetime(d["lasttrddate"])
        return d
    return _load("futures", read)


def futures_terms():
    return _load("futures_terms", lambda: pd.read_csv(os.path.join(RAW, "ds_futures_terms.csv")))


def contract_settle(dsmnem, date):
    f = futures()
    r = f[(f["dsmnem"] == dsmnem) & (f["date_"] == pd.Timestamp(date))]
    if len(r) != 1 or pd.isna(r["settlement"].iloc[0]):
        raise ValueError(f"{dsmnem}: expected one settlement on {date}")
    return float(r["settlement"].iloc[0])


def contract_size(dsmnem):
    t = futures_terms()
    r = t[t["dsmnem"] == dsmnem]
    if len(r) != 1:
        raise ValueError(f"{dsmnem}: expected one row in the futures terms")
    return float(r["contract_size"].iloc[0]), r["contract_size_unit"].iloc[0]


# ---- Fama-French (percent in the files; returned as decimals) ----

def _french(zip_name, ncols):
    z = zipfile.ZipFile(os.path.join(RAW, zip_name))
    text = z.read(z.namelist()[0]).decode("latin-1")
    z.close()
    rows, started = [], False
    for row in csv.reader(io.StringIO(text)):
        key = row[0].strip() if row else ""
        if len(key) == 6 and key.isdigit():
            started = True
            month = key[:4] + "-" + key[4:]
            if month <= SNAPSHOT_END_MONTH:   # the files run past the snapshot; the tools stop at Dec 2025
                rows.append([month] + [float(x) / 100 for x in row[1:1 + ncols]])
        elif started:
            break   # the monthly block ends where the annual block starts
    return rows


def ff_monthly():
    """DataFrame indexed by 'YYYY-MM': mkt_rf, smb, hml, rf (decimals)."""
    def read():
        d = pd.DataFrame(_french("ff3_monthly.zip", 4), columns=["month", "mkt_rf", "smb", "hml", "rf"])
        return d.set_index("month")
    return _load("ff_monthly", read)


def umd_monthly():
    """Series indexed by 'YYYY-MM': momentum factor (decimals)."""
    def read():
        d = pd.DataFrame(_french("momentum_monthly.zip", 1), columns=["month", "umd"])
        return d.set_index("month")["umd"]
    return _load("umd_monthly", read)


def ols(y, X):
    """OLS with an intercept: (intercept, slopes array)."""
    A = np.column_stack([np.ones(len(y)), np.asarray(X, dtype=float)])
    coef, *_ = np.linalg.lstsq(A, np.asarray(y, dtype=float), rcond=None)
    return float(coef[0]), coef[1:]


# ---- quarterly fundamentals ----

def fundq():
    def read():
        d = pd.read_csv(os.path.join(RAW, "comp_fundq_sp500.csv"), dtype={"gvkey": str}, engine="pyarrow")
        d["gvkey"] = d["gvkey"].astype(str).str.zfill(6)
        d["datadate"] = pd.to_datetime(d["datadate"])
        return d
    return _load("fundq", read)


def quarterly_report_dates():
    def read():
        d = pd.read_csv(os.path.join(RAW, "report_dates_quarterly_sp500.csv"), dtype={"gvkey": str})
        d["gvkey"] = d["gvkey"].str.zfill(6)
        for c in ("datadate", "published_date"):
            d[c] = pd.to_datetime(d[c])
        return d
    return _load("report_dates_quarterly", read)
