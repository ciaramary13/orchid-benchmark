"""Tests run against the real snapshot in snapshot_raw/ (or ORCHID_SNAPSHOT)."""

import json
import os
from pathlib import Path

import pytest

from orchid_tools import get_fundamentals, search_company
from orchid_tools.errors import (BadInputError, NoDataError, NotYetPublishedError,
                                 UnknownIdError, UnknownItemError)

from orchid_tools.data import snapshot_dir

pytestmark = pytest.mark.skipif(
    not (snapshot_dir() / "comp_company.csv").exists(),
    reason="snapshot data not found; copy James's pull into snapshot_raw/",
)

MSFT = "012141"


# --- search_company ----------------------------------------------------------

def test_name_search_puts_microsoft_first_not_the_citigroup_note():
    out = search_company("Microsoft", as_of="2024-12-31")
    assert out["matches"][0]["id"] == MSFT
    assert out["matches"][0]["listed_on_as_of"] is True
    ids = [m["id"] for m in out["matches"]]
    assert "180717" in ids                      # the ELKS note is found...
    assert ids.index("180717") > 0              # ...but never ranked first


def test_full_legal_name_and_case_do_not_matter():
    for q in ["MICROSOFT CORP", "microsoft corporation", "Microsoft Corp."]:
        assert search_company(q, as_of="2024-12-31")["matches"][0]["id"] == MSFT


def test_ticker_and_cik_lookup():
    assert search_company("MSFT", as_of="2024-12-31")["matches"][0]["match"] == "ticker"
    assert search_company("789019", as_of="2024-12-31")["matches"][0]["id"] == MSFT


def test_status_hides_future_deletions():
    # The ELKS note was deleted from Compustat on 2009-09-04.
    note_before = [m for m in search_company("Microsoft", as_of="2009-01-01")["matches"]
                   if m["id"] == "180717"][0]
    note_after = [m for m in search_company("Microsoft", as_of="2024-12-31")["matches"]
                  if m["id"] == "180717"][0]
    assert note_before["status"] == "active"          # deletion not yet known
    assert note_after["status"].startswith("inactive")


def test_unknown_company_and_bad_input():
    with pytest.raises(NoDataError):
        search_company("Zzqx Nonexistent Widgets", as_of="2024-12-31")
    with pytest.raises(BadInputError):
        search_company("", as_of="2024-12-31")
    with pytest.raises(BadInputError):
        search_company("Microsoft", as_of="not a date")


# --- get_fundamentals --------------------------------------------------------

def test_returns_compustat_values_in_millions():
    out = get_fundamentals(MSFT, ["sale", "cogs"], [2023, 2024], as_of="2024-12-31")
    assert out["units"] == "USD millions"
    fy24 = out["data"][1]
    assert fy24 == {"fiscal_year": 2024, "period_end": "2024-06-30",
                    "sale": 245122.0, "cogs": 54114.0}


def test_look_ahead_guard_refuses_unpublished_year():
    # FY2024 ended 2024-06-30; with a 90-day lag it is public from 2024-09-28.
    with pytest.raises(NotYetPublishedError):
        get_fundamentals(MSFT, ["sale"], [2024], as_of="2024-07-15")
    # FY2023 is fine on the same date.
    assert get_fundamentals(MSFT, ["sale"], [2023], as_of="2024-07-15")["data"][0]["sale"] == 211915.0


def test_documented_errors():
    with pytest.raises(UnknownIdError):
        get_fundamentals("999999", ["sale"], [2024], as_of="2024-12-31")
    with pytest.raises(UnknownItemError):
        get_fundamentals(MSFT, ["ebitdaa"], [2024], as_of="2024-12-31")
    with pytest.raises(NoDataError):
        get_fundamentals(MSFT, ["sale"], [1999], as_of="2024-12-31")
    with pytest.raises(BadInputError):
        get_fundamentals(MSFT, [], [2024], as_of="2024-12-31")


def test_same_call_same_answer():
    a = get_fundamentals(MSFT, ["cogs", "sale"], [2024, 2023], as_of="2024-12-31")
    b = get_fundamentals(MSFT, ["cogs", "sale"], [2024, 2023], as_of="2024-12-31")
    assert a == b
    assert [r["fiscal_year"] for r in a["data"]] == [2023, 2024]   # always sorted
    assert search_company("Microsoft", "2024-12-31") == search_company("Microsoft", "2024-12-31")


# --- End to end: James's pilot task -----------------------------------------

def test_pilot_task_hf_analyst_0001_matches_gold():
    """Using only the two tools, reproduce the gold answer of task hf-analyst-0001."""
    task_file = Path(__file__).resolve().parents[1] / "tasks" / "hf-analyst-0001.json"
    if not task_file.exists():
        pytest.skip("task file not found next to the snapshot")
    task = json.loads(task_file.read_text())

    company_id = search_company("Microsoft", as_of=task["as_of"])["matches"][0]["id"]
    rows = get_fundamentals(company_id, ["sale", "cogs"], [2023, 2024], as_of=task["as_of"])["data"]
    gm = {r["fiscal_year"]: (r["sale"] - r["cogs"]) / r["sale"] * 100 for r in rows}

    tol = task["tolerance"]["abs_pp"]
    assert abs(gm[2024] - task["gold"]["fy2024_gm_pct"]) <= tol
    assert abs((gm[2024] - gm[2023]) - task["gold"]["change_pp"]) <= tol


def test_tickers_resolve_by_date():
    # Facebook traded as FB until 2022, then META.
    assert search_company("FB", as_of="2015-06-30")["matches"][0]["id"] == "170617"
    fb_2024 = search_company("FB", as_of="2024-06-30")["matches"]
    assert all(m["match"] != "ticker" for m in fb_2024)
    assert search_company("META", as_of="2024-06-30")["matches"][0]["match"] == "ticker"
