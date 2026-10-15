"""
Every tool follows the same pattern:
    1. validate inputs (raise BadInputError)
    2. resolve the company id (raise UnknownIdError)
    3. keep only what was public on or before as_of (the look-ahead guard)
    4. return a plain dict, sorted the same way every time (determinism)

No tool reads files directly; everything goes through data.py.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd

from . import data
from .errors import (BadInputError, NoDataError, NotYetPublishedError,
                     UnknownIdError, UnknownItemError)

# Legal suffixes that carry no meaning for matching ("Microsoft Corp" == "Microsoft").
_SUFFIXES = {"CORP", "CORPORATION", "INC", "INCORPORATED", "CO", "COMPANY",
             "LTD", "LIMITED", "PLC", "LLC", "LP", "THE"}


# --- Shared helpers ----------------------------------------------------------

def _parse_as_of(as_of: str) -> pd.Timestamp:
    try:
        ts = pd.Timestamp(as_of)
    except (ValueError, TypeError):
        raise BadInputError(f"as_of must be a date like '2024-12-31', got {as_of!r}.")
    if pd.isna(ts):
        raise BadInputError(f"as_of must be a date like '2024-12-31', got {as_of!r}.")
    return ts.normalize()


def _normalize(name: str) -> str:
    """Upper-case, '&' -> AND, strip punctuation and legal suffixes, and join runs
    of single letters, so CRSP's "S V B FINANCIAL GROUP" reads "SVB FINANCIAL GROUP"."""
    words = re.sub(r"[^A-Z0-9 ]", " ", str(name).upper().replace("&", " AND ")).split()
    out: list[str] = []
    in_run = False                      # inside a run of single letters?
    for w in words:
        if w in _SUFFIXES:
            continue
        single = len(w) == 1 and w.isalpha()
        if single and in_run:
            out[-1] += w
        else:
            out.append(w)
        in_run = single or (in_run and single)
    return " ".join(out)


@lru_cache(maxsize=1)
def _company_names() -> pd.Series:
    """Current Compustat names, normalized, indexed by gvkey."""
    return data.companies()["conm"].fillna("").map(_normalize)


@lru_cache(maxsize=1)
def _crsp_names() -> pd.DataFrame:
    """CRSP name history with a normalized name column."""
    df = data.names_history().copy()
    df["norm"] = df["issuernm"].fillna("").map(_normalize)
    return df


def _gvkeys_for_permnos(permnos, as_of: pd.Timestamp) -> list[str]:
    lk = data.links()
    live = lk[lk["lpermno"].isin(permnos) & (lk["linkdt"] <= as_of) & (lk["linkenddt"] >= as_of)]
    return list(dict.fromkeys(live["gvkey"]))


def _name_as_of(permno: int | None, as_of: pd.Timestamp) -> str | None:
    """The company's CRSP name on as_of (avoids leaking later renames)."""
    if permno is None:
        return None
    nh = data.names_history()
    hit = nh[(nh["permno"] == permno) & (nh["namedt"] <= as_of) & (nh["nameenddt"] >= as_of)]
    return hit["issuernm"].iloc[0] if len(hit) else None


def _company(gvkey: str) -> pd.Series:
    gvkey = str(gvkey).strip().zfill(6)
    comp = data.companies()
    if gvkey not in comp.index:
        raise UnknownIdError(f"No company with id {gvkey!r}. Use search_company to find ids.")
    return comp.loc[gvkey]


def _permno_as_of(gvkey: str, as_of: pd.Timestamp) -> int | None:
    """The CRSP stock id linked to this company on the as_of date, if any."""
    lk = data.links()
    live = lk[(lk["gvkey"] == gvkey) & (lk["linkdt"] <= as_of) & (lk["linkenddt"] >= as_of)]
    return int(live["lpermno"].iloc[0]) if len(live) else None


def _status_as_of(row: pd.Series, as_of: pd.Timestamp) -> str:
    # Only reveal a deletion that had already happened by as_of; a later one is future info.
    if pd.notna(row["dldte"]) and row["dldte"] <= as_of:
        return f"inactive since {row['dldte'].date()}"
    return "active"


def _clean(value):
    """Missing -> None; numpy numbers -> plain Python numbers (JSON-safe)."""
    if pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


# --- Tool 1: search_company --------------------------------------------------

def search_company(query: str, as_of: str, limit: int = 5) -> dict:
    """Find companies by name, ticker, CIK or id. Returns ranked candidates.

    Ranking: exact identifier (ticker, CIK, id) > exact name > name starts with
    the query > name contains every query word. Companies with a listed US
    common stock on the as_of date rank above those without, which keeps
    structured notes like "CITIGROUP 8.5 ELKS MICROSOFT" below Microsoft itself.
    """
    if not isinstance(query, str) or not query.strip():
        raise BadInputError("query must be a non-empty company name, ticker, CIK or id.")
    as_of_ts = _parse_as_of(as_of)
    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise BadInputError("limit must be an integer from 1 to 20.")

    comp = data.companies()
    raw = query.strip().upper()
    scores: dict[str, tuple[int, str]] = {}

    def add(gvkeys, score, how):
        for g in gvkeys:
            if g not in scores or scores[g][0] < score:
                scores[g] = (score, how)

    # Exact identifiers. Tickers are matched only if valid ON as_of, so a
    # reused ticker resolves to whichever company held it on that date.
    nh = data.names_history()
    held = nh[(nh["ticker"] == raw) & (nh["namedt"] <= as_of_ts) & (nh["nameenddt"] >= as_of_ts)]
    if len(held):
        add(_gvkeys_for_permnos(held["permno"], as_of_ts), 100, "ticker")
    if raw.isdigit():
        add(comp.index[comp["cik"].fillna("").str.lstrip("0") == raw.lstrip("0")], 100, "cik")
        if raw.zfill(6) in comp.index:
            add([raw.zfill(6)], 100, "id")

    # Names: current Compustat names, plus CRSP names valid ON as_of
    # (so "Facebook" works in 2015 and "SVB" works before its rename).
    q = _normalize(raw)
    if q:
        q_words = set(q.split())
        names = _company_names()
        add(names.index[names == q], 90, "exact name")
        add(names.index[names.str.startswith(q + " ")], 70, "name starts with query")
        add(names.index[names.map(lambda n: q_words.issubset(n.split()))], 50, "name contains query")

        cn = _crsp_names()
        cn = cn[(cn["namedt"] <= as_of_ts) & (cn["nameenddt"] >= as_of_ts)]
        for mask, score, how in [
            (cn["norm"] == q, 90, "exact name (as of date)"),
            (cn["norm"].str.startswith(q + " "), 70, "name starts with query (as of date)"),
            (cn["norm"].map(lambda n: q_words.issubset(n.split())), 50, "name contains query (as of date)"),
        ]:
            add(_gvkeys_for_permnos(cn.loc[mask, "permno"], as_of_ts), score, how)

    if not scores:
        raise NoDataError(f"No company matches {query!r}. Try the full legal name or a ticker.")

    results = []
    for gvkey, (score, how) in scores.items():
        row = comp.loc[gvkey]
        permno = _permno_as_of(gvkey, as_of_ts)
        name_then = _name_as_of(permno, as_of_ts)
        results.append({
            "_rank": score + (20 if permno is not None else 0),
            "id": gvkey,
            "name": name_then or row["conm"],
            "name_source": "CRSP name on as_of" if name_then else "Compustat current name",
            "cik": _clean(row["cik"]),
            "permno": permno,
            "listed_on_as_of": permno is not None,
            "country": _clean(row["loc"]),
            "sic": _clean(row["sic"]),
            "gics_sector": _clean(row["gsector"]),
            "status": _status_as_of(row, as_of_ts),
            "match": how,
        })

    # Deterministic order: best rank first, then id.
    results.sort(key=lambda r: (-r["_rank"], r["id"]))
    for r in results:
        del r["_rank"]
    return {
        "query": query,
        "as_of": str(as_of_ts.date()),
        "note": "Tickers and names are matched as of the as_of date where history exists.",
        "matches": results[:limit],
        "total_matches": len(results),
    }


# --- Tool 2: get_fundamentals ------------------------------------------------

def get_fundamentals(id: str, items: list[str], fiscal_years: list[int], as_of: str) -> dict:
    """Annual Compustat fundamentals for one company, as published by as_of.

    Values are exactly as Compustat stores them; each item's unit is listed in
    the output (most are USD millions, EPS is USD per share). Fiscal years
    follow the company's own calendar (Microsoft's FY2024 ends June 2024).
    A fiscal year that was not yet public on as_of is refused, never returned.
    """
    as_of_ts = _parse_as_of(as_of)
    if not isinstance(items, list) or not items:
        raise BadInputError(f"items must be a non-empty list. Available: {sorted(data.FUNDA_ITEMS)}.")
    unknown = [i for i in items if i not in data.FUNDA_ITEMS]
    if unknown:
        raise UnknownItemError(f"Unknown item(s) {unknown}. Available: {sorted(data.FUNDA_ITEMS)}.")
    if not isinstance(fiscal_years, list) or not fiscal_years:
        raise BadInputError("fiscal_years must be a non-empty list of years, e.g. [2023, 2024].")
    try:
        years = sorted({int(y) for y in fiscal_years})
    except (ValueError, TypeError):
        raise BadInputError(f"fiscal_years must be whole years, got {fiscal_years!r}.")

    company = _company(id)
    gvkey = company["gvkey"]
    rows = data.funda()
    rows = rows[rows["gvkey"] == gvkey].set_index("fyear")

    missing = [y for y in years if y not in rows.index]
    if missing:
        raise NoDataError(f"No annual data for {company['conm']} for fiscal year(s) {missing}.")

    # The look-ahead guard: refuse anything not yet public on as_of.
    too_new = [y for y in years if rows.loc[y, "published_date"] > as_of_ts]
    if too_new:
        raise NotYetPublishedError(
            f"Fiscal year(s) {too_new} for {company['conm']} were not yet published "
            f"as of {as_of_ts.date()}."
        )

    records = []
    for y in years:
        r = rows.loc[y]
        rec = {"fiscal_year": y, "period_end": str(r["datadate"].date())}
        rec.update({item: _clean(r[item]) for item in items})
        records.append(rec)

    return {
        "id": gvkey,
        "name": _name_as_of(_permno_as_of(gvkey, as_of_ts), as_of_ts) or company["conm"],
        "as_of": str(as_of_ts.date()),
        "items": {i: {"label": data.FUNDA_ITEMS[i][0], "unit": data.FUNDA_ITEMS[i][1]} for i in items},
        "data": records,
    }
