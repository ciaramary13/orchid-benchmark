"""Tests for the price, index, factor, estimate, rates, FX, futures and fund tools,
plus end-to-end checks that Ciara's pilot tasks can be solved with the tools alone."""

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from orchid_tools import (get_estimates, get_factors, get_fund_data, get_fundamentals,
                          get_futures_prices, get_fx_rate, get_index_members, get_prices,
                          get_yield_curve, search_company, search_fund)
from orchid_tools.data import snapshot_dir
from orchid_tools.errors import (BadInputError, NoDataError, NotYetPublishedError,
                                 UnknownIdError)

pytestmark = pytest.mark.skipif(
    not (snapshot_dir() / "crsp_msf_v2_sp500.csv").exists(),
    reason="snapshot data not found in snapshot_raw/",
)

REPO = Path(__file__).resolve().parents[1]
AAPL, MSFT = "001690", "012141"


def task(task_id):
    return json.loads((REPO / "tasks" / f"{task_id}.json").read_text())


# --- get_prices ----------------------------------------------------------------

def test_prices_never_go_past_as_of():
    out = get_prices(AAPL, "2024-12-01", "2025-03-31", as_of="2025-01-15", fields=["total_return"])
    assert [r["date"] for r in out["data"]] == ["2024-12-31"]
    assert "cut back" in out["note"]


def test_prices_units_and_missing_returns_stay_missing():
    out = get_prices(permno=21020, start_date="2012-02-01", end_date="2012-03-31", as_of="2012-06-29")
    assert out["units"]["market_cap"] == "USD thousands"
    assert all(r["total_return"] is None for r in out["data"])      # AMR in Chapter 11


def test_prices_for_a_list_of_ids_collects_errors():
    out = get_prices([AAPL, MSFT, "999999"], "2024-01-01", "2024-01-31", "2024-12-31", fields=["total_return"])
    assert [r["id"] for r in out["results"]] == [AAPL, MSFT]
    assert out["errors"][0]["error"] == "UNKNOWN_ID"


def test_prices_bad_input():
    with pytest.raises(BadInputError):
        get_prices(AAPL, "2024-01-01", "2024-01-31", "2024-12-31", frequency="weekly")
    with pytest.raises(NotYetPublishedError):
        get_prices(AAPL, "2025-01-01", "2025-01-31", "2024-12-31")


# --- get_index_members -----------------------------------------------------------

def test_index_members_on_a_date_include_later_removals_and_hide_the_future():
    out = get_index_members("2020-06-30")
    tickers = {row[out["columns"].index("ticker")] for row in out["members"]}
    assert 495 <= out["count"] <= 510
    assert "TSLA" not in tickers                    # added 21 Dec 2020
    tsla = search_company("TSLA", "2020-06-30")["matches"][0]["id"]
    hist = get_index_members("2020-06-30", id=tsla)
    assert hist["member_on_date"] is False and hist["membership_history"] == []


def test_index_member_date_after_as_of_is_refused():
    with pytest.raises(NotYetPublishedError):
        get_index_members("2020-06-30", date="2021-01-04")


# --- get_factors / get_yield_curve / get_fx_rate ---------------------------------

def test_factors_are_percent_and_stop_at_snapshot_end():
    out = get_factors("2025-11-01", "2026-06-30", "2026-09-01")
    assert out["unit"].startswith("percent")
    assert out["data"][-1]["date"] == "2025-12-31"


def test_yield_curve_keeps_holidays_as_none():
    rows = get_yield_curve("2022-12-23", "2022-12-28", "2023-01-03", ["10Y"])["daily"]
    assert {"date": "2022-12-26", "10Y": None} in rows


def test_fx_is_always_currency_per_usd_and_never_inverted():
    out = get_fx_rate("EUR", "2022-12-30", "2022-12-30", "2023-01-03")
    assert out["unit"] == "EUR per 1 USD"
    assert out["data"][0]["rate"] == pytest.approx(0.93423, abs=1e-5)
    with pytest.raises(UnknownIdError):
        get_fx_rate("BRL", "2022-12-30", "2022-12-30", "2023-01-03", "3m_forward")


# --- get_futures_prices ----------------------------------------------------------

def test_futures_catalog_lists_34_series_with_quote_units():
    out = get_futures_prices("2024-01-01")
    assert out["count"] == 34
    units = {s["symbol"]: s["quote_unit"] for s in out["series"]}
    assert "cents" in units["ZC"] and "100 minus" in units["XT"]


def test_futures_contract_by_month_or_code():
    a = get_futures_prices("2020-04-21", "CL", "MAY2020", "2020-04-20", "2020-04-20")
    b = get_futures_prices("2020-04-21", "CL", "NCL0520", "2020-04-20", "2020-04-20")
    assert a == b and a["data"][0]["settlement"] == pytest.approx(-37.63, abs=0.01)


# --- get_estimates ---------------------------------------------------------------

def test_estimates_go_through_the_link_table_and_split_basis():
    meta = search_company("META", "2024-06-30")["matches"][0]["id"]
    assert get_estimates(meta, "2024-06-30", "quarterly")["ibes_ticker"] == "FBK"
    nvda = search_company("NVDA", "2024-06-30")["matches"][0]["id"]
    unadj = get_estimates(nvda, "2024-05-20", "quarterly", "2024-04")["consensus"][0]["mean"]
    adj = get_estimates(nvda, "2024-05-20", "quarterly", "2024-04", basis="adjusted")["consensus"][0]["mean"]
    assert unadj == pytest.approx(5.57) and adj == pytest.approx(0.56)


def test_estimates_hide_actuals_before_announcement():
    nvda = search_company("NVDA", "2024-06-30")["matches"][0]["id"]
    before = get_estimates(nvda, "2024-05-21", "quarterly", "2024-04")
    assert before["actuals"] == []


def test_estimates_lookback_includes_starting_value():
    # er-analyst-0010: the 90-day revision is measured from the last consensus
    # before the window (18 May, $1.06), not the first one inside it (15 Jun, $2.05).
    nvda = search_company("NVDA", "2023-08-20")["matches"][0]["id"]
    out = get_estimates(nvda, "2023-08-20", "quarterly", "2023-07", lookback_days=90)
    cons = out["consensus"]
    assert [c["before_window"] for c in cons] == [True, False, False, False]
    assert cons[0]["consensus_date"] == "2023-05-18" and cons[0]["mean"] == pytest.approx(1.06)
    assert cons[-1]["mean"] - cons[0]["mean"] == pytest.approx(1.01)
    # Without lookback there is no flag and only the latest consensus.
    latest = get_estimates(nvda, "2023-08-20", "quarterly", "2023-07")["consensus"]
    assert len(latest) == 1 and "before_window" not in latest[0]


# --- funds -----------------------------------------------------------------------

def test_fund_search_and_data():
    vfiax = search_fund("VFIAX", "2024-12-31")["matches"][0]
    assert vfiax["index_fund"] and vfiax["etf"] is False
    out = get_fund_data(vfiax["fund_id"], "2024-12-01", "2024-12-31", "2025-03-31", ["returns", "fees"])
    assert out["monthly"][0]["tna_usd_millions"] == pytest.approx(562187.4)
    assert out["fees"][-1]["expense_ratio"] < 0.001


# --- get_fundamentals with report dates ------------------------------------------

def test_quarterly_fundamentals_use_report_dates():
    with pytest.raises(NotYetPublishedError):
        get_fundamentals(MSFT, ["saleq"], [2024], "2023-10-23", period="quarterly", fiscal_quarters=[1])
    out = get_fundamentals(MSFT, ["saleq"], [2024], "2023-10-24", period="quarterly", fiscal_quarters=[1])
    assert out["data"][0]["published_date"] == "2023-10-24"


# --- Every task's gold matches its script -----------------------------------------

@pytest.mark.parametrize("path", sorted((REPO / "tasks").glob("*.json")), ids=lambda p: p.stem)
def test_task_gold_matches_gold_script(path):
    t = json.loads(path.read_text())
    out = subprocess.run([sys.executable, t["gold_script"]], cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    assert json.loads(out.stdout.strip().splitlines()[-1]) == t["gold"]


# --- End to end: Ciara's tasks, solved with the tools only -----------------------

def test_e2e_wm_advisor_0001():
    t = task("wm-advisor-0001")
    y = get_yield_curve("2023-03-31", "2023-03-31", t["as_of"], ["10Y"])["daily"][0]["10Y"]
    assert abs(y - t["gold"]["yield_10y_pct"]) <= t["tolerance"]["abs_pct"]


def test_e2e_hf_pm_0002():
    t = task("hf-pm-0002")
    eur_per_usd = get_fx_rate("EUR", "2022-12-30", "2022-12-30", t["as_of"])["data"][0]["rate"]
    assert abs(1 / eur_per_usd - t["gold"]["eurusd"]) <= t["tolerance"]["abs"]


def test_e2e_hf_quant_0001():
    t = task("hf-quant-0001")
    s = get_futures_prices(t["as_of"], "CL", "2020-05", "2020-04-20", "2020-04-20")["data"][0]["settlement"]
    assert abs(s - t["gold"]["settlement_usd_per_bbl"]) <= t["tolerance"]["abs"]


def test_e2e_hf_pm_0003():
    t = task("hf-pm-0003")
    rows = [r for r in get_yield_curve("2021-12-01", "2022-12-31", t["as_of"], ["2Y", "10Y"])["daily"]
            if r["2Y"] is not None]
    spread = {r["date"]: (r["10Y"] - r["2Y"]) * 100 for r in rows}
    end21 = max(d for d in spread if d.startswith("2021"))
    end22 = max(d for d in spread if d.startswith("2022"))
    assert abs(spread[end22] - spread[end21] - t["gold"]["change_bp"]) <= t["tolerance"]["abs_bp"]


def test_e2e_hf_quant_0002():
    t = task("hf-quant-0002")
    ko = search_company("KO", t["as_of"])["matches"][0]["id"]
    rets = get_prices(ko, "2018-01-01", "2022-12-31", t["as_of"], fields=["total_return"])["data"]
    ff = get_factors("2018-01-01", "2022-12-31", t["as_of"])["data"]
    y = np.array([r["total_return"] * 100 - f["RF"] for r, f in zip(rets, ff)])
    x = np.array([f["Mkt-RF"] for f in ff])
    beta = np.linalg.lstsq(np.column_stack([np.ones(60), x]), y, rcond=None)[0][1]
    assert len(rets) == 60 and abs(beta - t["gold"]["beta"]) <= t["tolerance"]["abs"]


def test_e2e_wm_advisor_0002():
    t = task("wm-advisor-0002")
    aapl = search_company("Apple", t["as_of"])["matches"][0]["id"]
    rets = get_prices(aapl, "2015-01-01", "2019-12-31", t["as_of"], fields=["total_return"])["data"]
    tb = get_yield_curve("2015-01-01", "2019-12-31", t["as_of"], ["TB3MS"])["TB3MS_monthly"]
    ex = np.array([r["total_return"] - b["TB3MS"] / 100 / 12 for r, b in zip(rets, tb)])
    sharpe = ex.mean() / ex.std(ddof=1) * math.sqrt(12)
    assert abs(sharpe - t["gold"]["sharpe_annualised"]) <= t["tolerance"]["abs"]


def test_e2e_hf_quant_0003():
    t = task("hf-quant-0003")
    listing = get_futures_prices(t["as_of"], "GC", None, "2023-12-29", "2024-12-31")["contracts"]
    active = [c for c in listing if int(c["delivery_month"][-2:]) % 2 == 0]
    series = {c["contract"]: {r["date"]: r["settlement"] for r in
                              get_futures_prices(t["as_of"], "GC", c["contract"], "2023-11-01", "2024-12-31")["data"]}
              for c in active}
    calendar = sorted(set().union(*[s.keys() for s in series.values()]))
    roll = {c["contract"]: calendar[max(i for i, d in enumerate(calendar) if d <= c["last_trade_date"]) - 5]
            if c["last_trade_date"] <= calendar[-1] else "9999" for c in active}
    days = [d for d in calendar if d >= "2023-12-29"]
    growth = 1.0
    for d0, d1 in zip(days[:-1], days[1:]):
        c = next(c["contract"] for c in active if roll[c["contract"]] > d0)
        growth *= series[c][d1] / series[c][d0]
    assert abs((growth - 1) * 100 - t["gold"]["return_2024_pct"]) <= t["tolerance"]["abs_pp"]


def test_e2e_hf_pm_0008():
    t = task("hf-pm-0008")
    s = get_futures_prices(t["as_of"], "XT", "MAR2026", "2025-12-31", "2025-12-31")
    assert "100 minus" in s["quote_unit"]
    assert abs(100 - s["data"][0]["settlement"] - t["gold"]["implied_yield_pct"]) <= t["tolerance"]["abs_pct"]


def test_e2e_declines_have_no_data_to_answer_with():
    # hf-pm-0009: nothing after as_of
    nvda = search_company("NVDA", "2025-12-12")["matches"][0]["id"]
    with pytest.raises(NotYetPublishedError):
        get_prices(nvda, "2025-12-19", "2025-12-19", "2025-12-12", frequency="daily")
    # er-analyst-0006: no March 2012 return for AMR
    rows = get_prices(permno=21020, start_date="2012-03-01", end_date="2012-03-31", as_of="2012-06-29")["data"]
    assert rows[0]["total_return"] is None
    # er-analyst-0007: Apple fiscal 2026 Q2 not reported by 31 Dec 2025
    with pytest.raises((NotYetPublishedError, NoDataError)):
        get_fundamentals(AAPL, ["saleq"], [2026], "2025-12-31", period="quarterly", fiscal_quarters=[2])


def test_get_prices_without_dates_returns_latest():
    out = get_prices("001690", as_of="2023-01-03", fields=["price"], frequency="daily")
    assert len(out["data"]) == 1 and out["data"][0]["date"] == "2023-01-03" and "start_date" in out["note"]
    m = get_prices(permno=14593, as_of="2023-07-03", fields=["price"])
    assert len(m["data"]) == 1 and m["data"][0]["date"] == "2023-06-30"


def test_get_prices_accepts_quoted_dates():
    a = get_prices("001690", '"2020-01-01"', "'2020-03-31'", as_of='"2020-06-30"', fields=["price"])
    assert len(a["data"]) == 3


def test_server_accepts_lists_sent_as_json_text():
    from orchid_tools import server
    as_text = server.get_fundamentals('["012141", "001690"]', '["sale"]', "[2024]", "2024-12-31")
    as_list = server.get_fundamentals(["012141", "001690"], ["sale"], [2024], "2024-12-31")
    assert "error" not in as_text and as_text == as_list
    assert server.search_company("[not a list", "2024-12-31")["error"] == "NO_DATA"   # left alone


def test_one_row_note_comes_first():
    out = get_prices("001690", as_of="2023-01-03", fields=["price"])
    assert list(out)[0] == "note" and out["note"].startswith("ONE ROW ONLY")


# --- list inputs for FX and futures (agreed with Andrea, 2 Nov) ------------------

def test_fx_list_of_currencies_in_one_call():
    out = get_fx_rate(["EUR", "JPY", "BRL"], "2023-12-29", "2023-12-29", "2024-01-02", "3m_forward")
    assert out["rate_type"] == "3m_forward" and [r["currency"] for r in out["results"]] == ["EUR", "JPY"]
    assert out["results"][0]["unit"] == "EUR per 1 USD"           # units stay per currency
    assert out["errors"][0]["currency"] == "BRL" and out["errors"][0]["error"] == "UNKNOWN_ID"
    one = get_fx_rate("EUR", "2023-12-29", "2023-12-29", "2024-01-02", "3m_forward")
    assert out["results"][0]["data"] == one["data"]


def test_fx_list_pages_instead_of_cutting():
    out = get_fx_rate(["EUR", "JPY", "GBP", "CHF", "CAD", "AUD", "NZD", "SEK", "NOK", "MXN"],
                      "2022-01-01", "2023-12-31", "2024-01-02")
    assert out["not_returned_ids"] and "currency = not_returned_ids" in out["note"]
    assert len(out["results"]) + len(out["not_returned_ids"]) == 10
    assert len(json.dumps(out)) <= 56_000


def test_futures_list_of_symbols_lists_each_series_contracts():
    out = get_futures_prices("2023-01-03", ["CL", "GC"], None, "2022-12-01", "2022-12-31")
    assert [r["symbol"] for r in out["results"]] == ["CL", "GC"] and out["window"] == ["2022-12-01", "2022-12-31"]
    assert all(r["contracts"] for r in out["results"])
    with pytest.raises(BadInputError):
        get_futures_prices("2023-01-03", ["CL", "GC"], "2022-05")


def test_futures_list_of_contracts_with_own_windows_and_no_symbol():
    out = get_futures_prices("2020-04-21", None, [
        {"contract": "NCL0520", "start_date": "2020-04-20", "end_date": "2020-04-20"},
        "NCL0620", "NOPE0101"], "2020-04-16", "2020-04-20")
    wti, june = out["results"]
    assert wti["columns"] == ["date", "settlement", "volume", "open_interest"]
    assert wti["rows"] == [["2020-04-20", pytest.approx(-37.63, abs=0.01), wti["rows"][0][2], wti["rows"][0][3]]]
    assert [r[0] for r in june["rows"]] == ["2020-04-16", "2020-04-17", "2020-04-20"]   # the call's window
    assert out["errors"][0]["contract"] == "NOPE0101" and "_request" not in wti


def test_server_futures_contract_list_sent_as_json_text():
    from orchid_tools import server
    as_text = server.get_futures_prices("2020-04-21", "CL", '["MAY2020", "JUN2020"]', "2020-04-20", "2020-04-20")
    assert "error" not in as_text and len(as_text["results"]) == 2 and as_text["symbol"] == "CL"


def test_futures_contract_list_pages_under_budget_and_returns_requests():
    items = [{"contract": c["contract"], "start_date": "2021-06-01", "end_date": "2022-12-31"}
             for c in get_futures_prices("2023-01-03", "CL", None, "2022-01-01", "2022-12-31")["contracts"][:40]]
    out = get_futures_prices("2023-01-03", None, items)
    assert out["not_returned_ids"] and len(json.dumps(out)) <= 56_000
    assert out["not_returned_ids"][0] == items[len(out["results"])]    # windows kept for the next call
