"""
CRSP mutual funds and ETFs: find a share class, then get its returns, fees and holdings.

Fund ids are CRSP share-class numbers (crsp_fundno). Returns and fees belong to
a share class; holdings belong to the portfolio behind it, so VFIAX and VOO
(two classes of one Vanguard portfolio) show the same holdings.
"""

from __future__ import annotations

import pandas as pd

from . import data
from .errors import BadInputError, NoDataError, UnknownIdError
from .markets import _row_cap, window
from .tools import _clean, _normalize, _parse_as_of


def _spells_on(on: pd.Timestamp) -> pd.DataFrame:
    n = data.mf_names()
    return n[(n["chgdt"] <= on) & (n["chgenddt"].fillna(pd.Timestamp("2099-12-31")) >= on)]


# --- search_fund -------------------------------------------------------------

def search_fund(query: str, as_of: str, limit: int = 5) -> dict:
    """Find a mutual fund or ETF share class by ticker or name, as of a date.

    Tickers are matched only if valid on as_of (fund tickers get reused).
    Use the returned `fund_id` with get_fund_data.
    """
    if not isinstance(query, str) or not query.strip():
        raise BadInputError("query must be a non-empty fund name or ticker.")
    as_of_ts = _parse_as_of(as_of)
    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise BadInputError("limit must be an integer from 1 to 20.")
    on = min(as_of_ts, data.SNAPSHOT_END)
    live = _spells_on(on)
    raw = query.strip().upper()

    scored = {}
    for fundno in live.loc[live["ticker"] == raw, "crsp_fundno"]:
        scored[fundno] = (100, "ticker")
    q_words = set(_normalize(raw).split())
    if q_words:
        norm = live["fund_name"].fillna("").map(_normalize)
        hit = norm.map(lambda n: q_words.issubset(n.split()))
        for fundno in live.loc[hit, "crsp_fundno"]:
            scored.setdefault(fundno, (50, "name contains query"))
    if not scored:
        raise NoDataError(f"No fund matches {query!r} on {on.date()}. Try a ticker or more of the name.")

    # Bigger funds first among equal matches: the one an advisor most likely means.
    m = data.mf_monthly()
    tna = m[(m["caldt"] <= on) & m["crsp_fundno"].isin(list(scored))].groupby("crsp_fundno")["mtna"].last()
    rows = live.drop_duplicates("crsp_fundno").set_index("crsp_fundno")
    results = []
    for fundno, (score, how) in scored.items():
        r = rows.loc[fundno]
        results.append({
            "_rank": (-score, -(tna.get(fundno) or 0), fundno),
            "fund_id": int(fundno),
            "ticker": _clean(r["ticker"]),
            "name": r["fund_name"],
            "manager": _clean(r["mgmt_name"]),
            "portfolio_id": _clean(r["crsp_portno"]),
            "etf": _clean(r["et_flag"]) == "F",
            "index_fund": _clean(r["index_fund_flag"]) is not None,
            "tna_usd_millions_latest": _clean(tna.get(fundno)),
            "match": how,
        })
    results.sort(key=lambda x: x["_rank"])
    for x in results:
        del x["_rank"]
    return {"query": query, "as_of": str(as_of_ts.date()), "matches": results[:limit],
            "total_matches": len(results)}


# --- get_fund_data -----------------------------------------------------------

def get_fund_data(fund_id: int, start_date, end_date, as_of: str,
                  include: list[str] | None = None) -> dict:
    """Monthly returns, NAV and assets, fees, style and top holdings for one share class.

    include: any of 'returns', 'fees', 'style', 'holdings' (default: returns and fees).
    Units: monthly return is a decimal, net of fees (0.01 = 1%); NAV in USD per
    share; TNA in USD millions; expense ratio and fees are decimals (0.0004 = 0.04%
    a year); holdings weights are percent of net assets. A missing return is
    missing, not 0%. Fees count as public about 70 days after the fund's fiscal
    year-end; holdings 60 days after their report date.
    """
    start, end, as_of_ts, note = window(start_date, end_date, as_of)
    include = include or ["returns", "fees"]
    bad = [x for x in include if x not in ("returns", "fees", "style", "holdings")]
    if bad:
        raise BadInputError(f"Unknown include option(s) {bad}. Use returns, fees, style, holdings.")
    try:
        fundno = int(fund_id)
    except (ValueError, TypeError):
        raise BadInputError(f"fund_id must be a whole number from search_fund, got {fund_id!r}.")
    names = data.mf_names()
    spells = names[names["crsp_fundno"] == fundno]
    if spells.empty:
        raise UnknownIdError(f"No fund with id {fundno}. Use search_fund to find ids.")
    on = min(as_of_ts, data.SNAPSHOT_END)
    now = spells[spells["chgdt"] <= on].sort_values("chgdt")
    info = (now if len(now) else spells.sort_values("chgdt")).iloc[-1]

    out = {"fund_id": fundno, "ticker": _clean(info["ticker"]), "name": info["fund_name"],
           "portfolio_id": _clean(info["crsp_portno"]), "as_of": str(as_of_ts.date())}

    if "returns" in include:
        m = data.mf_monthly()
        rows = m[(m["crsp_fundno"] == fundno) & (m["caldt"] >= start) & (m["caldt"] <= end)]
        _row_cap(len(rows))
        out["monthly"] = [{"month_end": str(r["caldt"].date()), "return": _clean(r["mret"]),
                           "nav": _clean(r["mnav"]), "tna_usd_millions": _clean(r["mtna"])}
                          for _, r in rows.iterrows()]
    if "fees" in include:
        f = data.mf_fees()
        f = f[(f["crsp_fundno"] == fundno) & (f["available_date"] <= on)].sort_values("begdt")
        f = f[f["enddt"].fillna(pd.Timestamp("2099-12-31")) >= start]
        out["fees"] = [{"fiscal_year_end": str(r["fiscal_yearend"].date()) if pd.notna(r["fiscal_yearend"]) else None,
                        "expense_ratio": _clean(r["exp_ratio"]), "management_fee": _clean(r["mgmt_fee"]),
                        "actual_12b1": _clean(r["actual_12b1"]), "turnover_ratio": _clean(r["turn_ratio"])}
                       for _, r in f.iterrows()]
    if "style" in include:
        s = data.mf_style()
        s = s[(s["crsp_fundno"] == fundno) & (s["begdt"] <= on)].sort_values("begdt")
        out["style"] = ({"lipper_class": _clean(s.iloc[-1]["lipper_class_name"]),
                         "lipper_objective": _clean(s.iloc[-1]["lipper_obj_name"]),
                         "crsp_objective_code": _clean(s.iloc[-1]["crsp_obj_cd"])} if len(s) else None)
    if "holdings" in include:
        h = data.mf_holdings()
        h = h[(h["crsp_portno"] == info["crsp_portno"]) & (h["available_date"] <= on)]
        if h.empty:
            out["holdings"] = None
            out["holdings_note"] = "No holdings report for this portfolio was public by as_of (top-50 file covers 159 portfolios)."
        else:
            last = h[h["report_dt"] == h["report_dt"].max()].sort_values("security_rank")
            out["holdings_report_date"] = str(last["report_dt"].iloc[0].date())
            out["holdings"] = [{"rank": int(r["security_rank"]), "name": r["security_name"],
                                "ticker": _clean(r["ticker"]), "permno": _clean(r["permno"]),
                                "percent_of_net_assets": _clean(r["percent_tna"]),
                                "shares": _clean(r["nbr_shares"]), "market_value_usd": _clean(r["market_val"])}
                               for _, r in last.iterrows()]
    if note:
        out["note"] = note
    return out
