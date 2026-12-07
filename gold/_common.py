# Shared readers for the gold scripts added in the December expansion (James's tasks).
# Each reads the frozen snapshot directly, never the agent's tools, so the gold answers are an
# independent check on the tools. Run every gold script from the repository root.

import csv
import io
import os
import zipfile

import pandas as pd

RAW = "snapshot_raw"
FEE_LAG_DAYS = 70        # fund fees count as public 70 days after the fiscal year-end (as the tool)
HOLDINGS_LAG_DAYS = 60   # fund holdings count as public 60 days after the report date (as the tool)
HOUSEHOLD_FILE = os.path.join("tasks", "inputs", "wm_household_2024-12-31.csv")

_cache = {}


def _load(name, reader):
    if name not in _cache:
        _cache[name] = reader()
    return _cache[name]


def mf_monthly(fundno):
    """One share class's monthly rows (the file holds ~61,500 classes, so read only this one)."""
    def read():
        d = pd.read_parquet(os.path.join(RAW, "crsp_mf_monthly.parquet"),
                            filters=[("crsp_fundno", "==", int(fundno))])
        d["caldt"] = pd.to_datetime(d["caldt"])
        return d
    return _load(f"mf_monthly_{fundno}", read)


def mf_fees():
    return _load("mf_fees", lambda: pd.read_csv(os.path.join(RAW, "crsp_mf_fees.csv"),
                                                parse_dates=["begdt", "enddt", "fiscal_yearend"]))


def msf():
    def read():
        d = pd.read_csv(os.path.join(RAW, "crsp_msf_v2_sp500.csv"),
                        usecols=["permno", "mthcaldt", "mthprc", "mthret", "mthcap", "ticker", "siccd", "shrout"],
                        engine="pyarrow")
        d["mthcaldt"] = pd.to_datetime(d["mthcaldt"])
        return d
    return _load("msf", read)


def dsf():
    def read():
        d = pd.read_parquet(os.path.join(RAW, "crsp_dsf_v2_sp500.parquet"),
                            columns=["permno", "dlycaldt", "dlyprc", "dlyret", "dlycap"])
        d["dlycaldt"] = pd.to_datetime(d["dlycaldt"])
        return d
    return _load("dsf", read)


def funda():
    def read():
        d = pd.read_csv(os.path.join(RAW, "comp_funda_sp500.csv"), dtype={"gvkey": str}, engine="pyarrow")
        d["gvkey"] = d["gvkey"].astype(str).str.zfill(6)   # the pyarrow reader drops the leading zeros
        d["datadate"] = pd.to_datetime(d["datadate"])
        return d
    return _load("funda", read)


def annual_report_dates():
    def read():
        d = pd.read_csv(os.path.join(RAW, "report_dates_annual_sp500.csv"), dtype={"gvkey": str})
        for c in ("datadate", "published_date"):
            d[c] = pd.to_datetime(d[c])
        return d
    return _load("report_dates_annual", read)


def household():
    return pd.read_csv(HOUSEHOLD_FILE, dtype={"gvkey": str, "crsp_fundno": "Int64", "permno": "Int64"})


def fund_month(fundno, month):
    """The fund's month-end row for 'YYYY-MM' (one row, or an error)."""
    m = mf_monthly(fundno)
    r = m[m["caldt"].dt.strftime("%Y-%m") == month]
    if len(r) != 1:
        raise ValueError(f"fund {fundno}: expected one row for {month}, got {len(r)}")
    return r.iloc[0]


def fund_returns(fundno, first_month, last_month):
    """Monthly net-of-fee total returns, first_month..last_month inclusive, none missing."""
    m = mf_monthly(fundno)
    r = m[(m["caldt"].dt.strftime("%Y-%m") >= first_month)
          & (m["caldt"].dt.strftime("%Y-%m") <= last_month)].sort_values("caldt")
    n = len(pd.period_range(first_month, last_month, freq="M"))
    if len(r) != n or r["mret"].isna().any():
        raise ValueError(f"fund {fundno}: expected {n} returns {first_month}..{last_month}")
    return r


def fund_expense_ratio(fundno, as_of):
    """(ratio as a decimal, fiscal year-end) from the latest report public on as_of."""
    f = mf_fees()
    f = f[(f["crsp_fundno"] == fundno) & f["exp_ratio"].notna()
          & (f["fiscal_yearend"] + pd.Timedelta(days=FEE_LAG_DAYS) <= pd.Timestamp(as_of))]
    if f.empty:
        raise ValueError(f"fund {fundno}: no expense ratio public on {as_of}")
    last = f.sort_values("fiscal_yearend").iloc[-1]
    er = float(last["exp_ratio"])
    if not 0 < er < 0.03:
        raise ValueError(f"fund {fundno}: expense ratio should be a decimal, got {er}")
    return er, str(last["fiscal_yearend"].date())


def stock_month(permno, month):
    m = msf()
    r = m[(m["permno"] == permno) & (m["mthcaldt"].dt.strftime("%Y-%m") == month)]
    if len(r) != 1:
        raise ValueError(f"permno {permno}: expected one row for {month}, got {len(r)}")
    return r.iloc[0]


def stock_returns(permno, first_month, last_month):
    m = msf()
    r = m[(m["permno"] == permno) & (m["mthcaldt"].dt.strftime("%Y-%m") >= first_month)
          & (m["mthcaldt"].dt.strftime("%Y-%m") <= last_month)].sort_values("mthcaldt")
    n = len(pd.period_range(first_month, last_month, freq="M"))
    if len(r) != n or r["mthret"].isna().any():
        raise ValueError(f"permno {permno}: expected {n} returns {first_month}..{last_month}")
    return r


def compound(returns):
    g = 1.0
    for x in returns:
        g = g * (1 + float(x))
    return g - 1


def ff_daily():
    """{'YYYYMMDD': (mkt_rf, rf)} in decimals."""
    def read():
        z = zipfile.ZipFile(os.path.join(RAW, "ff3_daily.zip"))
        text = z.read(z.namelist()[0]).decode("latin-1")
        z.close()
        out = {}
        for row in csv.reader(io.StringIO(text)):
            if len(row) >= 5 and row[0].strip().isdigit() and len(row[0].strip()) == 8:
                out[row[0].strip()] = (float(row[1]) / 100, float(row[4]) / 100)
        return out
    return _load("ff_daily", read)


def sp500_members_on(date):
    """permnos in the S&P 500 on `date` (historical membership, survivors and leavers alike)."""
    s = pd.read_csv(os.path.join(RAW, "sp500_members.csv"), parse_dates=["mbrstartdt", "mbrenddt"])
    d = pd.Timestamp(date)
    on = s[(s["mbrstartdt"] <= d) & (s["mbrenddt"] >= d)]
    return sorted(set(int(p) for p in on["permno"]))


def household_values(month="2024-12"):
    """Each household position's value at the month end: funds NAV x units, stocks |close| x shares, cash."""
    hh = household()
    rows = []
    for _, p in hh.iterrows():
        if p["type"] == "fund":
            px = float(fund_month(int(p["crsp_fundno"]), month)["mnav"])
        elif p["type"] == "stock":
            px = abs(float(stock_month(int(p["permno"]), month)["mthprc"]))
        else:
            px = 1.0
        rows.append({"account": p["account"], "type": p["type"], "ticker": p["ticker"],
                     "fundno": p["crsp_fundno"], "permno": p["permno"], "units": float(p["units"]),
                     "price": px, "value": float(p["units"]) * px})
    return pd.DataFrame(rows)


# Household asset classes (from each fund's name and objective; used by wm-0018 and wm-0019)
EQUITY_FUNDS = {"VFIAX", "AGTHX", "VTIAX", "DODGX", "IVV"}
BOND_FUNDS = {"VBTLX", "PTTRX"}


# ---- companies, fundamentals and I/B/E/S (equity research tasks) ----

def permno_for_ticker(ticker, month):
    """The CRSP permno trading as `ticker` in that month (one, or an error)."""
    m = msf()
    r = m[(m["ticker"] == ticker) & (m["mthcaldt"].dt.strftime("%Y-%m") == month)]
    if r["permno"].nunique() != 1:
        raise ValueError(f"{ticker}: expected one permno in {month}")
    return int(r["permno"].iloc[0])


def gvkey_for_permno(permno, date):
    links = pd.read_csv(os.path.join(RAW, "universe_sp500_links.csv"), dtype={"gvkey": str}, parse_dates=["linkdt"])
    links["linkenddt"] = pd.to_datetime(links["linkenddt"].replace("9999-12-31", "2262-01-01"))
    d = pd.Timestamp(date)
    lk = links[(links["permno"] == permno) & (links["linkdt"] <= d) & (links["linkenddt"] >= d)]
    if lk["gvkey"].nunique() != 1:
        raise ValueError(f"permno {permno}: expected one gvkey on {date}")
    return lk["gvkey"].iloc[0]


def annual(gvkey, fyear, as_of):
    """The company's Compustat annual row for `fyear`, only if its report was public on as_of."""
    fa = funda()
    r = fa[(fa["gvkey"] == gvkey) & (fa["fyear"] == fyear)]
    if len(r) != 1:
        raise ValueError(f"{gvkey}: expected one FY{fyear} row")
    rd = annual_report_dates()
    p = rd[(rd["gvkey"] == gvkey) & (rd["datadate"] == r["datadate"].iloc[0])]["published_date"]
    if len(p) != 1 or p.iloc[0] > pd.Timestamp(as_of):
        raise ValueError(f"{gvkey}: FY{fyear} not public on {as_of}")
    return r.iloc[0]


def ibes_ticker(permno, date):
    link = pd.read_csv(os.path.join(RAW, "ibes_crsp_link_sp500.csv"))
    d = str(pd.Timestamp(date).date())
    lk = link[(link["permno"] == permno) & (link["score"] == 1) & (link["sdate"] <= d) & (link["edate"] >= d)]
    if len(lk) != 1:
        raise ValueError(f"permno {permno}: expected one I/B/E/S ticker on {d}")
    return lk["ticker"].iloc[0]


def ibes_consensus(adjusted=False):
    name = "ibes_statsum_epsus_sp500.parquet" if adjusted else "ibes_statsumu_epsus_sp500.parquet"
    def read():
        d = pd.read_parquet(os.path.join(RAW, name))
        d["statpers"] = pd.to_datetime(d["statpers"])
        d["fpedats"] = pd.to_datetime(d["fpedats"])
        return d
    return _load(name, read)


def consensus_on(ticker, fiscalp, period_end_month, on, adjusted=False):
    """The latest monthly EPS consensus dated on or before `on` for the period ending in that month."""
    c = ibes_consensus(adjusted)
    c = c[(c["ticker"] == ticker) & (c["fiscalp"] == fiscalp) & (c["measure"] == "EPS")
          & (c["fpedats"].dt.strftime("%Y-%m") == period_end_month) & (c["statpers"] <= pd.Timestamp(on))]
    if c.empty:
        raise ValueError(f"{ticker}: no consensus for {period_end_month} on {on}")
    row = c.sort_values("statpers").iloc[-1]
    if row["curcode"] != "USD":
        raise ValueError("expected a USD consensus")
    return row


def ibes_actual(ticker, pdicity, period_end_month):
    a = pd.read_parquet(os.path.join(RAW, "ibes_actu_epsus_sp500.parquet"))
    a = a[(a["ticker"] == ticker) & (a["pdicity"] == pdicity) & (a["measure"] == "EPS")
          & (pd.to_datetime(a["pends"]).dt.strftime("%Y-%m") == period_end_month)]
    if len(a) != 1:
        raise ValueError(f"{ticker}: expected one actual for {period_end_month}")
    return a.iloc[0]


def three_day_move(permno, ann_date):
    """Compounded stock and market (Mkt-RF + RF) total returns over trading days t-1, t, t+1, in percent."""
    d = dsf()
    d = d[d["permno"] == permno].sort_values("dlycaldt").reset_index(drop=True)
    t = d.index[d["dlycaldt"] == pd.Timestamp(ann_date)]
    if len(t) != 1:
        raise ValueError("announcement day is not a trading day")
    w = d.loc[t[0] - 1:t[0] + 1]
    if len(w) != 3 or w["dlyret"].isna().any():
        raise ValueError("incomplete 3-day window")
    ff = ff_daily()
    stock = compound(w["dlyret"]) * 100
    market = compound([sum(ff[x.strftime("%Y%m%d")]) for x in w["dlycaldt"]]) * 100
    return stock, market, [str(x.date()) for x in w["dlycaldt"]]


def gvkey_links_on(permnos, date):
    """permno -> gvkey for the given permnos on `date` (primary links), as a DataFrame."""
    links = pd.read_csv(os.path.join(RAW, "universe_sp500_links.csv"), dtype={"gvkey": str}, parse_dates=["linkdt"])
    links["linkenddt"] = pd.to_datetime(links["linkenddt"].replace("9999-12-31", "2262-01-01"))
    d = pd.Timestamp(date)
    lk = links[links["permno"].isin(list(permnos)) & (links["linkdt"] <= d) & (links["linkenddt"] >= d)
               & links["linkprim"].isin(["P", "C"])]
    return lk.drop_duplicates("permno")[["permno", "gvkey"]]


def share_class_links_on(permnos, date):
    """Every share class of each company on `date`: like gvkey_links_on, but also keeps secondary-class links
    (linkprim J), so a company's market cap can be summed over all its classes in the index (e.g. Fox: FOXA, P;
    FOX, J). Primary links first, so the first permno per gvkey is the main one."""
    links = pd.read_csv(os.path.join(RAW, "universe_sp500_links.csv"), dtype={"gvkey": str}, parse_dates=["linkdt"])
    links["linkenddt"] = pd.to_datetime(links["linkenddt"].replace("9999-12-31", "2262-01-01"))
    d = pd.Timestamp(date)
    lk = links[links["permno"].isin(list(permnos)) & (links["linkdt"] <= d) & (links["linkenddt"] >= d)
               & links["linkprim"].isin(["P", "C", "J"])]
    lk = lk.assign(o=lk["linkprim"].map({"P": 0, "C": 1, "J": 2})).sort_values(["gvkey", "o"])
    return lk.drop_duplicates("permno")[["permno", "gvkey"]]


def sic_on(permno, gvkey, date):
    """SIC code as the data shows it on `date`: CRSP's dated name history for the common stock, or, if
    the company has no listed common stock then, Compustat's header code (the same rule as search_company)."""
    def read_names():
        d = pd.read_csv(os.path.join(RAW, "crsp_stocknames_v2.csv"), dtype=str,
                        usecols=["permno", "siccd", "namedt", "nameenddt", "sharetype", "securitytype", "securitysubtype"])
        d = d[(d["sharetype"] == "NS") & (d["securitytype"] == "EQTY") & (d["securitysubtype"] == "COM")].copy()
        d["permno"] = d["permno"].astype(int)
        d["namedt"] = pd.to_datetime(d["namedt"])
        d["nameenddt"] = pd.to_datetime(d["nameenddt"])
        d["siccd"] = pd.to_numeric(d["siccd"], errors="coerce")
        return d
    names = _load("stocknames", read_names)
    d = pd.Timestamp(date)
    hit = names[(names["permno"] == permno) & (names["namedt"] <= d) & (names["nameenddt"] >= d)]["siccd"].dropna()
    if len(hit):
        return int(hit.iloc[0])
    comp = _load("comp_company", lambda: pd.read_csv(os.path.join(RAW, "comp_company.csv"), dtype={"gvkey": str, "sic": str},
                                                      usecols=["gvkey", "sic"]).set_index("gvkey"))
    return int(comp.loc[gvkey, "sic"])
