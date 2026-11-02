"""
Stock prices, index membership, factors and analyst estimates.

Same pattern as tools.py: validate, resolve ids, keep only what was public on
or before as_of (and never past the snapshot end), return plain sorted dicts.
"""

from __future__ import annotations

import pandas as pd

from . import data
from .errors import BadInputError, NoDataError, NotYetPublishedError, UnknownIdError
from .tools import _clean, _company, _many, _name_as_of, _parse_as_of, _permno_as_of, _unquote

MAX_ROWS = 20000   # per call; ask for a shorter window or fewer ids beyond this


# --- Shared helpers ----------------------------------------------------------

def _parse_date(value, name: str) -> pd.Timestamp:
    value = _unquote(value)
    try:
        ts = pd.Timestamp(value)
    except (ValueError, TypeError):
        ts = pd.NaT
    if pd.isna(ts):
        raise BadInputError(f"{name} must be a date like '2024-12-31', got {value!r}.")
    return ts.normalize()


def window(start_date, end_date, as_of: str) -> tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp, str | None]:
    """(start, end, as_of, note): end is cut back to as_of and the snapshot end,
    so nothing after either is ever returned. note says when that happened."""
    as_of_ts = _parse_as_of(as_of)
    start = _parse_date(start_date, "start_date")
    end = _parse_date(end_date if end_date is not None else as_of, "end_date")
    if start > end:
        raise BadInputError("start_date must be on or before end_date.")
    if start > as_of_ts:
        raise NotYetPublishedError(f"start_date {start.date()} is after as_of {as_of_ts.date()}.")
    if start > data.SNAPSHOT_END:
        raise NoDataError(f"The snapshot ends on {data.SNAPSHOT_END.date()}.")
    cut = min(end, as_of_ts, data.SNAPSHOT_END)
    note = None
    if cut < end:
        why = "as_of" if as_of_ts < data.SNAPSHOT_END else "the snapshot end"
        note = f"end_date cut back to {cut.date()} ({why}); later data is not available."
    return start, cut, as_of_ts, note


def _row_cap(n: int):
    if n > MAX_ROWS:
        raise BadInputError(f"That request is {n} rows; the limit is {MAX_ROWS}. Ask for a shorter "
                            "window, monthly data, or fewer ids.")


def _permno_for_window(gvkey: str, start: pd.Timestamp, end: pd.Timestamp) -> int | None:
    """The stock linked to the company at the end of the window, else the latest
    link that overlaps the window."""
    p = _permno_as_of(gvkey, end)
    if p is not None:
        return p
    lk = data.links()
    live = lk[(lk["gvkey"] == gvkey) & (lk["linkdt"] <= end) & (lk["linkenddt"] >= start)]
    return int(live.sort_values("linkenddt")["lpermno"].iloc[-1]) if len(live) else None


def _gvkey_for_permno(permno: int, on: pd.Timestamp) -> str | None:
    lk = data.links()
    live = lk[(lk["lpermno"] == permno) & (lk["linkdt"] <= on) & (lk["linkenddt"] >= on)]
    return live["gvkey"].iloc[0] if len(live) else None


def _ticker_as_of(permno: int, on: pd.Timestamp) -> str | None:
    nh = data.names_history()
    hit = nh[(nh["permno"] == permno) & (nh["namedt"] <= on) & (nh["nameenddt"] >= on)]
    return _clean(hit["ticker"].iloc[0]) if len(hit) else None


# --- get_prices --------------------------------------------------------------

_PRICE_FIELDS = {
    # name: (monthly column, daily column, unit)
    "price": ("mthprc", "dlyprc", "USD per share (CRSP close; not split-adjusted)"),
    "total_return": ("mthret", "dlyret", "decimal, including dividends (0.05 = 5%)"),
    "price_return": ("mthretx", "dlyretx", "decimal, excluding dividends"),
    "market_cap": ("mthcap", "dlycap", "USD thousands"),
    "volume": ("mthvol", "dlyvol", "shares"),
    "shares_outstanding": ("shrout", "shrout", "thousands of shares"),
}


def get_prices(id=None, start_date=None, end_date=None, as_of: str = None,
               frequency: str = "monthly", fields: list[str] | None = None,
               permno: int | None = None) -> dict:
    """CRSP stock prices and returns for one company (or a list of ids).

    id: company id from search_company (or pass permno instead). frequency
    'monthly' or 'daily'. fields: any of price, total_return, price_return,
    market_cap, volume, shares_outstanding (default: all). Returns are decimals;
    market cap is USD thousands. A missing price or return stays missing (None):
    the stock did not trade on an exchange then; it is never a 0% return.
    """
    if isinstance(id, list):
        out = _many(id, lambda i: get_prices(i, start_date, end_date, as_of, frequency, fields))
        return {"as_of": str(_parse_as_of(as_of).date()), "frequency": frequency, **out}

    if frequency not in ("monthly", "daily"):
        raise BadInputError("frequency must be 'monthly' or 'daily'.")
    latest_only = start_date is None or (isinstance(start_date, str) and not start_date.strip())
    if latest_only:
        # No start_date: the latest observation on or before end_date (default as_of).
        end_ts = _parse_date(end_date if end_date is not None else as_of, "end_date")
        start_date = str((end_ts - pd.Timedelta(days=(70 if frequency == "monthly" else 14))).date())
    start, end, as_of_ts, note = window(start_date, end_date, as_of)
    fields = fields or list(_PRICE_FIELDS)
    bad = [f for f in fields if f not in _PRICE_FIELDS]
    if bad:
        raise BadInputError(f"Unknown field(s) {bad}. Available: {list(_PRICE_FIELDS)}.")

    if permno is not None and id is None:
        try:
            permno = int(permno)
        except (ValueError, TypeError):
            raise BadInputError(f"permno must be a whole number, got {permno!r}.")
        gvkey = _gvkey_for_permno(permno, end)
    else:
        if id is None:
            raise BadInputError("Give a company id (from search_company) or a permno.")
        gvkey = _company(id)["gvkey"]
        permno = _permno_for_window(gvkey, start, end)
        if permno is None:
            raise NoDataError(f"Company {gvkey} has no listed CRSP stock between {start.date()} and {end.date()}.")

    if frequency == "monthly":
        df, dcol, col = data.msf(), "mthcaldt", 0
    else:
        df, dcol, col = data.dsf(), "dlycaldt", 1
    rows = df[(df["permno"] == permno) & (df[dcol] >= start) & (df[dcol] <= end)]
    if rows.empty:
        raise NoDataError(f"No CRSP {frequency} rows for permno {permno} between {start.date()} and {end.date()}.")
    if latest_only:
        rows = rows.sort_values(dcol).tail(1)
        note = ((note + " ") if note else "") + (f"ONE ROW ONLY, because no start_date was given: the latest "
                                                  f"{frequency} observation on or before {end.date()}. For a "
                                                  "series (returns over time, betas), call again with start_date.")
    _row_cap(len(rows))

    records = []
    for _, r in rows.iterrows():
        rec = {"date": str(r[dcol].date())}
        rec.update({f: _clean(r[_PRICE_FIELDS[f][col]]) for f in fields})
        if "total_return" in fields and rec["total_return"] is None:
            rec["note"] = "no return: not trading on an exchange (or delisted) this period"
        records.append(rec)

    out = {"note": None} if latest_only else {}   # keeps the one-row warning at the top
    out |= {
        "id": gvkey,
        "permno": permno,
        "ticker": _ticker_as_of(permno, end),
        "name": _name_as_of(permno, end),
        "as_of": str(as_of_ts.date()),
        "frequency": frequency,
        "units": {f: _PRICE_FIELDS[f][2] for f in fields},
        "data": records,
    }
    if note:
        out["note"] = note
    return out


# --- get_index_members -------------------------------------------------------

def get_index_members(as_of: str, date: str | None = None, id: str | None = None) -> dict:
    """S&P 500 members on a date (default: as_of), as known on as_of.

    Includes companies later removed from the index (no survivorship bias).
    With id, returns that company's own membership history up to as_of instead.
    """
    as_of_ts = _parse_as_of(as_of)
    on = _parse_date(date, "date") if date is not None else as_of_ts
    if on > as_of_ts:
        raise NotYetPublishedError(f"date {on.date()} is after as_of {as_of_ts.date()}.")
    if on > data.SNAPSHOT_END:
        raise NoDataError(f"The snapshot ends on {data.SNAPSHOT_END.date()}.")
    m = data.sp500_members()

    if id is not None:
        gvkey = _company(id)["gvkey"]
        lk = data.links()
        permnos = set(lk.loc[lk["gvkey"] == gvkey, "lpermno"])
        spells = m[m["permno"].isin(permnos) & (m["mbrstartdt"] <= as_of_ts)]
        hist = []
        for _, s in spells.sort_values("mbrstartdt").iterrows():
            # An end after as_of is future information: report the spell as ongoing.
            ended = s["mbrenddt"] <= as_of_ts
            hist.append({"permno": int(s["permno"]), "added": str(s["mbrstartdt"].date()),
                         "removed": str(s["mbrenddt"].date()) if ended else None})
        member = bool(((spells["mbrstartdt"] <= on) & (spells["mbrenddt"] >= on)).any())
        return {"index": "S&P 500", "id": gvkey, "as_of": str(as_of_ts.date()),
                "date": str(on.date()), "member_on_date": member, "membership_history": hist}

    live = m[(m["mbrstartdt"] <= on) & (m["mbrenddt"] >= on)]
    members = [{"permno": int(p), "id": _gvkey_for_permno(int(p), on), "ticker": _ticker_as_of(int(p), on),
                "name": _name_as_of(int(p), on), "added": str(a.date())}
               for p, a in zip(live["permno"], live["mbrstartdt"])]
    members.sort(key=lambda x: (x["ticker"] or "~", x["permno"]))
    cols = ["id", "ticker", "name", "permno", "added"]
    # A table (column names once, one short row per member) keeps all ~500 members at about
    # 30 KB, so the whole list reaches the agent instead of being cut.
    return {"index": "S&P 500", "as_of": str(as_of_ts.date()), "date": str(on.date()),
            "count": len(members), "columns": cols, "members": [[m[c] for c in cols] for m in members]}


# --- get_factors -------------------------------------------------------------

def get_factors(start_date, end_date, as_of: str, frequency: str = "monthly") -> dict:
    """Fama-French factors: Mkt-RF, SMB, HML, RF (and Mom, monthly only).

    Values are in PERCENT as Ken French publishes them (0.42 = 0.42%), not
    decimals. RF is the one-month T-bill return for the period.
    """
    start, end, as_of_ts, note = window(start_date, end_date, as_of)
    if frequency not in ("monthly", "daily"):
        raise BadInputError("frequency must be 'monthly' or 'daily'.")
    df = data.factors(frequency)
    # Rows are dated at period end, so a month appears only once it is over.
    rows = df[(df.index >= start) & (df.index <= end)]
    if rows.empty:
        raise NoDataError(f"No {frequency} factor data between {start.date()} and {end.date()}.")
    _row_cap(len(rows))
    records = [{"date": str(d.date()), **{c: _clean(v) for c, v in r.items()}} for d, r in rows.iterrows()]
    out = {"source": "Kenneth French data library", "frequency": frequency, "as_of": str(as_of_ts.date()),
           "unit": "percent per period (not decimal)", "data": records}
    if note:
        out["note"] = note
    return out


# --- get_estimates -----------------------------------------------------------

def _ibes_ticker(gvkey: str, on: pd.Timestamp) -> str:
    permno = _permno_for_window(gvkey, on - pd.Timedelta(days=366), on)
    if permno is None:
        raise NoDataError(f"Company {gvkey} has no listed stock near {on.date()}, so no I/B/E/S coverage.")
    lk = data.ibes_links()
    hit = lk[(lk["permno"] == permno) & (lk["sdate"] <= on)].sort_values("edate")
    if hit.empty:
        raise NoDataError(f"No I/B/E/S coverage for company {gvkey} on {on.date()}.")
    return hit["ticker"].iloc[-1]


def get_estimates(id: str, as_of: str, period_type: str = "annual",
                  fiscal_period_end: str | None = None, lookback_days: int = 0,
                  basis: str = "unadjusted") -> dict:
    """I/B/E/S EPS consensus and reported EPS for one company, as known on as_of.

    period_type 'annual' or 'quarterly'. Consensus is monthly: by default you get
    the latest consensus on or before as_of for every period I/B/E/S covered then;
    lookback_days > 0 returns every monthly consensus in that window plus, for each
    period, the latest consensus from before the window (flagged before_window=True):
    that is the starting value to measure an N-day revision against. fiscal_period_end ('YYYY-MM-DD' or 'YYYY-MM') picks one period.
    basis 'unadjusted' = per-share numbers as the Street saw them on each date;
    'adjusted' = restated for all later stock splits (use it to compare estimates
    and actuals across a split). Actuals appear from their announcement (the next
    day if announced after the 16:00 close).
    """
    as_of_ts = _parse_as_of(as_of)
    if period_type not in ("annual", "quarterly"):
        raise BadInputError("period_type must be 'annual' or 'quarterly'.")
    if basis not in ("unadjusted", "adjusted"):
        raise BadInputError("basis must be 'unadjusted' or 'adjusted'.")
    if not isinstance(lookback_days, int) or not 0 <= lookback_days <= 3660:
        raise BadInputError("lookback_days must be a whole number from 0 to 3660.")
    on = min(as_of_ts, data.SNAPSHOT_END)
    company = _company(id)
    gvkey = company["gvkey"]
    ticker = _ibes_ticker(gvkey, on)
    fiscalp = "ANN" if period_type == "annual" else "QTR"

    period = None
    if fiscal_period_end is not None:
        period = _parse_date(fiscal_period_end, "fiscal_period_end").to_period("M")

    cons = data.ibes_consensus(basis)
    c = cons[(cons["ticker"] == ticker) & (cons["fiscalp"] == fiscalp) & (cons["measure"] == "EPS")
             & (cons["statpers"] <= on)]
    if period is not None:
        c = c[c["fpedats"].dt.to_period("M") == period]
    window_start = on - pd.Timedelta(days=lookback_days)
    if lookback_days:
        inside = c[c["statpers"] >= window_start]
        before = c[c["statpers"] < window_start]
        start = before[before["statpers"] == before.groupby("fpedats")["statpers"].transform("max")]
        c = pd.concat([start, inside])
    elif len(c):
        c = c[c["statpers"] == c["statpers"].max()]
    # Coca-Cola Enterprises FY2015 has its adjusted row twice (USD and EUR actual).
    c = c.sort_values(["statpers", "fpedats", "curcode"]).drop_duplicates(["statpers", "fpedats"])

    consensus = [{
        "consensus_date": str(r["statpers"].date()),
        "fiscal_period_end": str(r["fpedats"].date()),
        "currency": r["curcode"],
        "num_estimates": _clean(r["numest"]),
        "num_up": _clean(r["numup"]),
        "num_down": _clean(r["numdown"]),
        "mean": _clean(r["meanest"]),
        "median": _clean(r["medest"]),
        "stdev": _clean(r["stdev"]),
        "high": _clean(r["highest"]),
        "low": _clean(r["lowest"]),
        **({"before_window": bool(r["statpers"] < window_start)} if lookback_days else {}),
    } for _, r in c.iterrows()]

    if basis == "unadjusted":
        a = data.ibes_actuals()
        a = a[(a["ticker"] == ticker) & (a["pdicity"] == ("ANN" if fiscalp == "ANN" else "QTR"))
              & (a["measure"] == "EPS") & (a["available_date"] <= on)]
        if period is not None:
            a = a[a["pends"].dt.to_period("M") == period]
        actuals = [{"fiscal_period_end": str(r["pends"].date()), "eps": _clean(r["value"]),
                    "currency": _clean(r["curr_act"]), "announced": str(r["anndats"].date())}
                   for _, r in a.sort_values("pends").tail(8 if period is None else 1).iterrows()]
    else:
        a = cons[(cons["ticker"] == ticker) & (cons["fiscalp"] == fiscalp) & cons["actual"].notna()]
        a = a.drop_duplicates(["fpedats"])
        after_close = a["anntims_act"].astype(str) > "16:00:00"
        avail = a["anndats_act"] + pd.to_timedelta(after_close.astype(int), unit="D")
        a = a[avail <= on]
        if period is not None:
            a = a[a["fpedats"].dt.to_period("M") == period]
        actuals = [{"fiscal_period_end": str(r["fpedats"].date()), "eps": _clean(r["actual"]),
                    "currency": _clean(r["curr_act"]), "announced": str(r["anndats_act"].date())}
                   for _, r in a.sort_values("fpedats").tail(8 if period is None else 1).iterrows()]

    if not consensus and not actuals:
        raise NoDataError(f"No I/B/E/S {period_type} EPS data for {company['conm']} as of {on.date()}"
                          + (f" for period {period}" if period is not None else "") + ".")

    return {
        "id": gvkey,
        "name": _name_as_of(_permno_as_of(gvkey, on), on) or company["conm"],
        "ibes_ticker": ticker,
        "as_of": str(as_of_ts.date()),
        "period_type": period_type,
        "basis": basis,
        "unit": "USD per share" + (" (restated for later splits)" if basis == "adjusted"
                                   else " (as reported on each date, not split-adjusted)"),
        "consensus": consensus,
        "actuals": actuals,
    }
