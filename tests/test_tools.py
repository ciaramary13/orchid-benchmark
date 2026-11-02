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

def test_returns_compustat_values_with_units():
    out = get_fundamentals(MSFT, ["sale", "cogs"], [2023, 2024], as_of="2024-12-31")
    assert out["items"]["sale"]["unit"] == "USD millions"
    fy24 = out["data"][1]
    assert fy24 == {"fiscal_year": 2024, "period_end": "2024-06-30", "published_date": "2024-07-30",
                    "sale": 245122.0, "cogs": 54114.0}


def test_look_ahead_guard_refuses_unpublished_year():
    # FY2024 ended 2024-06-30 and was announced (rdq) on 2024-07-30.
    with pytest.raises(NotYetPublishedError):
        get_fundamentals(MSFT, ["sale"], [2024], as_of="2024-07-29")
    assert get_fundamentals(MSFT, ["sale"], [2024], as_of="2024-07-30")["data"][0]["sale"] == 245122.0
    # FY2023 is fine on the earlier date.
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


# --- Fixes from James's review (Oct 13) ---------------------------------------

def test_full_funda_file_is_used_not_the_pilot_file():
    # The pilot file only had 2022-2024; the full pull has FY2025 and more items.
    out = get_fundamentals(MSFT, ["ni", "epsfx"], [2025], as_of="2025-12-31")
    assert out["data"][0]["ni"] is not None


def test_each_item_carries_its_own_unit():
    items = get_fundamentals(MSFT, ["sale", "epsfx", "csho", "emp"], [2024], "2024-12-31")["items"]
    assert items["sale"]["unit"] == "USD millions"
    assert items["epsfx"]["unit"] == "USD per share"
    assert items["csho"]["unit"] == "millions of shares"
    assert items["emp"]["unit"] == "thousands of people"


def test_companies_incorporated_abroad_are_found_by_ticker():
    for ticker in ["ACN", "ETN", "MDT"]:      # Ireland-incorporated S&P members
        top = search_company(ticker, as_of="2020-06-30")["matches"][0]
        assert top["match"] == "ticker", ticker


def test_ls_and_second_share_class_links():
    # Eaton uses an LS link; GOOG (class C) is a J link to Alphabet.
    assert search_company("ETN", as_of="2024-06-30")["matches"][0]["listed_on_as_of"]
    goog = search_company("GOOG", as_of="2024-06-30")["matches"][0]
    googl = search_company("GOOGL", as_of="2024-06-30")["matches"][0]
    assert goog["id"] == googl["id"] == "160329"


def test_spaced_and_renamed_names_are_found():
    # CRSP spells it "S V B FINANCIAL GROUP"; Compustat now calls it MNSN HOLDINGS.
    top = search_company("SVB Financial", as_of="2020-06-30")["matches"][0]
    assert top["id"] == "017120"
    assert top["name"] == "S V B FINANCIAL GROUP"     # the name it had then


def test_old_names_work_and_later_names_do_not_leak():
    top = search_company("Facebook", as_of="2015-06-30")["matches"][0]
    assert top["id"] == "170617"
    assert "META" not in top["name"]                  # renamed only in 2021


def test_sic_is_as_of_the_date_not_todays():
    # pe-assoc-0003: CRSP coded SBA Communications 4899 on 31 Dec 2022;
    # Compustat's current code (6798, REIT) would leak a later reclassification.
    sbac = search_company("SBAC", as_of="2022-12-31")["matches"][0]
    assert sbac["sic"] == 4899 and sbac["sic_source"] == "CRSP SIC on as_of"
    # Ceridian still traded as CDAY then (it became Dayforce, DAY, in 2024).
    assert search_company("CDAY", as_of="2022-12-31")["matches"][0]["id"] == "023546"


def test_listed_company_ranks_above_unlisted_exact_name():
    # Old CERIDIAN CORP (delisted 2009) is an exact name match; CDAY only starts
    # with the query, but it was listed on as_of, so it must rank first.
    m = search_company("Ceridian", as_of="2023-12-31")["matches"]
    assert m[0]["id"] == "023546" and m[0]["listed_on_as_of"]


# --- C4: quoted dates, batch size -----------------------------------------------

def test_quoted_dates_are_accepted():
    a = get_fundamentals(MSFT, ["sale"], [2024], '"2024-12-31"')
    b = get_fundamentals(MSFT, ["sale"], [2024], "'2024-12-31'")
    assert a["data"] == b["data"] == get_fundamentals(MSFT, ["sale"], [2024], "2024-12-31")["data"]


def test_big_batch_fits_and_names_what_is_left():
    from orchid_tools import get_index_members
    from orchid_tools.tools import OUTPUT_BUDGET
    m = get_index_members("2023-12-31", date="2022-12-31")
    ids = [row[m["columns"].index("id")] for row in m["members"] if row[0]]
    assert len(json.dumps(m)) < 40_000          # the whole member list fits at any harness limit
    seen, todo, calls = [], ids, 0
    while todo:
        out = get_fundamentals(todo, ["dltt", "dlc", "che", "oibdp"], [2022], "2023-12-31")
        assert len(json.dumps(out, default=str)) <= OUTPUT_BUDGET
        assert "items" in out and "items" not in out["results"][0]   # labels listed once
        seen += [r["id"] for r in out["results"]] + [e["id"] for e in out["errors"]]
        todo, calls = out.get("not_returned_ids", []), calls + 1
    assert sorted(seen) == sorted(dict.fromkeys(ids)) and calls <= 3
