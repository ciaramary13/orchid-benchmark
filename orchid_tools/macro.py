"""
US Treasury yields, FX rates and commodity/bond futures.

Values come back exactly as stored, with their units, and are never converted:
FX is always currency per 1 USD, yields are percent, futures are in each
contract's own quote unit.
"""

from __future__ import annotations

import re

import pandas as pd

from . import data
from .errors import BadInputError, NoDataError, UnknownIdError
from .markets import _row_cap, window
from .tools import _clean, _parse_as_of


# --- get_yield_curve ---------------------------------------------------------

def get_yield_curve(start_date, end_date, as_of: str, maturities: list[str] | None = None) -> dict:
    """US Treasury constant-maturity yields (FRED), daily, in PERCENT.

    maturities: any of 1M, 3M, 6M, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y (default
    all), plus 'TB3MS' for the monthly average 3-month T-bill rate (percent per
    year, dated the first of the month). Market holidays are returned with None
    values rather than dropped.
    """
    start, end, as_of_ts, note = window(start_date, end_date, as_of)
    allowed = list(data.CURVE_SERIES) + ["TB3MS"]
    maturities = maturities or list(data.CURVE_SERIES)
    bad = [m for m in maturities if m not in allowed]
    if bad:
        raise BadInputError(f"Unknown maturities {bad}. Available: {allowed}.")

    out = {"source": "FRED", "as_of": str(as_of_ts.date()), "unit": "percent per year (not decimal)"}
    daily = [m for m in maturities if m != "TB3MS"]
    if daily:
        curve = data.treasury_curve()
        rows = curve[(curve.index >= start) & (curve.index <= end)][[data.CURVE_SERIES[m] for m in daily]]
        if rows.empty:
            raise NoDataError(f"No Treasury yields between {start.date()} and {end.date()}.")
        _row_cap(len(rows))
        out["daily"] = [{"date": str(d.date()), **{m: _clean(r[data.CURVE_SERIES[m]]) for m in daily}}
                        for d, r in rows.iterrows()]
        if rows.isna().all(axis=1).any():
            out["holidays"] = "Rows with all None are market holidays (no yield published)."
    if "TB3MS" in maturities:
        tb = data.tbill_monthly()
        # A monthly average is known only once the month is over.
        tb = tb[(tb.index >= start.replace(day=1)) & (tb.index + pd.offsets.MonthEnd(0) <= end)]
        out["TB3MS_monthly"] = [{"month": str(d.date())[:7], "TB3MS": _clean(v)} for d, v in tb.items()]
    if note:
        out["note"] = note
    return out


# --- get_fx_rate -------------------------------------------------------------

_RATE_TYPES = {"spot": "SPOT", "1m_forward": "1MFD", "3m_forward": "3MFD"}


def get_fx_rate(currency: str, start_date, end_date, as_of: str, rate_type: str = "spot") -> dict:
    """Daily FX mid rates against the US dollar (Datastream).

    Every rate is quoted as UNITS OF `currency` PER 1 USD, for every currency,
    including EUR, GBP, AUD and NZD (which markets usually quote the other way).
    rate_type: 'spot', '1m_forward' or '3m_forward'.
    """
    start, end, as_of_ts, note = window(start_date, end_date, as_of)
    if rate_type not in _RATE_TYPES:
        raise BadInputError(f"rate_type must be one of {list(_RATE_TYPES)}.")
    if not isinstance(currency, str) or not currency.strip():
        raise BadInputError("currency must be an ISO code like 'EUR'.")
    ccy = currency.strip().upper()
    fx = data.fx()
    have = fx[fx["ratetype"] == _RATE_TYPES[rate_type]]["currency"].unique()
    if ccy not in have:
        raise UnknownIdError(f"No {rate_type} rate for {ccy!r}. Available: {sorted(have)}.")
    rows = fx[(fx["currency"] == ccy) & (fx["ratetype"] == _RATE_TYPES[rate_type])
              & (fx["exratedate"] >= start) & (fx["exratedate"] <= end)]
    if rows.empty:
        raise NoDataError(f"No {ccy} {rate_type} rates between {start.date()} and {end.date()}.")
    _row_cap(len(rows))
    out = {
        "currency": ccy,
        "rate_type": rate_type,
        "as_of": str(as_of_ts.date()),
        "unit": f"{ccy} per 1 USD",
        "source": "Datastream (mid rate)",
        "data": [{"date": str(d.date()), "rate": _clean(v)} for d, v in zip(rows["exratedate"], rows["ccy_per_usd"])],
    }
    if note:
        out["note"] = note
    return out


# --- get_futures_prices ------------------------------------------------------

_MONTHS = {m: i for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL",
                                       "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}


def _series_catalog() -> pd.DataFrame:
    fu = data.futures()
    cat = fu.drop_duplicates("root")[["root", "exchtickersymb", "contrname", "isocurrcode"]]
    terms = data.futures_terms().drop_duplicates("root").set_index("root")
    cat = cat.join(terms[["futures_category", "exchange", "contract_size", "contract_size_unit"]], on="root")
    return cat.sort_values("root").reset_index(drop=True)


def _resolve_series(symbol: str) -> pd.Series:
    cat = _series_catalog()
    s = symbol.strip().upper()
    hit = cat[(cat["root"].str.upper() == s) | (cat["exchtickersymb"].str.upper() == s)]
    if hit.empty:
        raise UnknownIdError(f"No futures series {symbol!r}. Call get_futures_prices without a symbol "
                             "to list the 34 series.")
    return hit.iloc[0]


def _contract_month(contract: str) -> tuple[int, int] | None:
    """'2020-05', 'MAY2020', 'May 2020', 'MAY20' -> (2020, 5)."""
    c = contract.strip().upper().replace(" ", "").replace("-", "")
    m = re.fullmatch(r"(\d{4})(\d{2})", c)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.fullmatch(r"([A-Z]{3})(\d{2}|\d{4})", c)
    if m and m.group(1) in _MONTHS:
        y = int(m.group(2))
        return (y + 2000 if y < 100 else y), _MONTHS[m.group(1)]
    return None


def get_futures_prices(as_of: str, symbol: str | None = None, contract: str | None = None,
                       start_date=None, end_date=None) -> dict:
    """Commodity and government bond futures (Datastream): one series, one contract.

    No symbol: lists the 34 series (exchange ticker, quote unit, contract size).
    symbol only: lists that series' contracts that traded between start_date and
    end_date (default: the 30 days to as_of), with last trade dates.
    symbol + contract: daily settlement, volume and open interest for that
    delivery month. contract: '2020-05', 'MAY2020' or a Datastream code like
    'NCL0520'. Prices are in the contract's own quote unit (see `quote_unit`):
    some are US cents, bond futures are percent of face value, and the Australian
    bond future is quoted as 100 minus its yield.
    """
    as_of_ts = _parse_as_of(as_of)
    if symbol is None:
        cat = _series_catalog()
        series = [{"symbol": r["exchtickersymb"], "datastream_root": r["root"], "name": r["contrname"],
                   "category": _clean(r["futures_category"]), "exchange": _clean(r["exchange"]),
                   "currency": r["isocurrcode"],
                   "quote_unit": data.FUTURES_QUOTE_UNITS.get(r["root"], "see exchange specification"),
                   "contract_size": _clean(r["contract_size"]), "contract_size_unit": _clean(r["contract_size_unit"])}
                  for _, r in cat.iterrows()]
        return {"as_of": str(as_of_ts.date()), "count": len(series), "series": series}

    if not isinstance(symbol, str) or not symbol.strip():
        raise BadInputError("symbol must be an exchange ticker like 'CL' or 'GC'.")
    s = _resolve_series(symbol)
    root = s["root"]
    if start_date is None:
        start_date = min(as_of_ts, data.SNAPSHOT_END) - pd.Timedelta(days=30)
    start, end, as_of_ts, note = window(start_date, end_date, as_of)
    fu = data.futures()
    fu = fu[fu["root"] == root]
    unit = data.FUTURES_QUOTE_UNITS.get(root, "see exchange specification")
    header = {"symbol": s["exchtickersymb"], "name": s["contrname"], "as_of": str(as_of_ts.date()),
              "currency": s["isocurrcode"], "quote_unit": unit,
              "contract_size": _clean(s["contract_size"]), "contract_size_unit": _clean(s["contract_size_unit"])}

    if contract is None:
        live = fu[(fu["date_"] >= start) & (fu["date_"] <= end)]
        if live.empty:
            raise NoDataError(f"No {s['exchtickersymb']} contracts traded between {start.date()} and {end.date()}.")
        g = live.groupby("dsmnem").agg(first=("date_", "min"), last=("date_", "max"),
                                       ltd=("lasttrddate", "first"), fnd=("firstnoticedate", "first"),
                                       contrdate=("contrdate", "first"))
        g = g.sort_values(["ltd", "contrdate"])
        header["contracts"] = [{
            "contract": code,
            "delivery_month": f"20{r['contrdate'][-2:]}-{r['contrdate'][:-2].zfill(2)}",
            "last_trade_date": str(r["ltd"].date()) if pd.notna(r["ltd"]) else None,
            "first_notice_date": str(r["fnd"].date()) if pd.notna(r["fnd"]) else None,
            "first_price_in_window": str(r["first"].date()),
            "last_price_in_window": str(r["last"].date()),
        } for code, r in g.iterrows()]
        header["window"] = [str(start.date()), str(end.date())]
        if note:
            header["note"] = note
        return header

    code = contract.strip().upper()
    rows = fu[fu["dsmnem"] == code]
    if rows.empty:
        ym = _contract_month(contract)
        if ym is None:
            raise BadInputError(f"contract must look like '2020-05', 'MAY2020' or a code like 'NCL0520', got {contract!r}.")
        mmyy = f"{ym[1]:02d}{ym[0] % 100:02d}"
        rows = fu[fu["contrdate"].str.zfill(4) == mmyy]
        if rows.empty:
            raise NoDataError(f"No {s['exchtickersymb']} contract for delivery {ym[0]}-{ym[1]:02d}.")
        code = rows["dsmnem"].iloc[0]
    rows = rows[(rows["date_"] >= start) & (rows["date_"] <= end)]
    if rows.empty:
        raise NoDataError(f"No {code} settlements between {start.date()} and {end.date()}.")
    _row_cap(len(rows))
    r0 = rows.iloc[0]
    header.update({
        "contract": code,
        "delivery_month": f"20{r0['contrdate'][-2:]}-{r0['contrdate'][:-2].zfill(2)}",
        "last_trade_date": str(r0["lasttrddate"].date()) if pd.notna(r0["lasttrddate"]) else None,
        "data": [{"date": str(r["date_"].date()), "settlement": _clean(r["settlement"]),
                  "volume": _clean(r["volume"]), "open_interest": _clean(r["openinterest"])}
                 for _, r in rows.iterrows()],
    })
    if note:
        header["note"] = note
    return header
