# Gold script for task wm-advisor-0019
# Question: Stress test: had the household held these same units from end-2021 through 2022, what would it have
#           lost in dollars and percent, and which three positions lost the most?
# Definition: start value = units x Dec-2021 month-end NAV (funds) or close (stocks); cash unchanged (0% return);
#             2022 result per position = start value x compounded 2022 monthly total return (distributions reinvested);
#             household loss = sum of the position results; % = loss / total start value incl. cash
# Note: hypothetical, uses the 2024 holdings file's units. Replaces the draft's fund comparison (too close to wm-advisor-0005).
# Second accepted reading (added 4 Dec after the first expansion runs): a historical-scenario stress test, i.e.
#   2022's compounded returns applied to today's positions (units x Dec-2024 prices). 4 of 6 GPT and Claude runs
#   read the question this way; it's the usual meaning of a historical stress test, so it is accepted too
#   (`current_holdings_scenario`; grading tries both).
# Third accepted reading (Ciara's blind review, 4 Dec): the loss % over invested assets only, leaving the
#   $35k cash out of the start value (same dollars and worst three). Added for both readings above.
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import compound, fund_returns, household_values, stock_returns

def stress(month, with_cash=True):
    """2022's returns applied to the household's units valued at `month`; % over all assets, or over
    invested assets only (cash left out of the start value)."""
    v = household_values(month)
    res = {}
    for r in v.itertuples():
        if r.type == "cash":
            ret = 0.0
        elif r.type == "fund":
            ret = compound(fund_returns(int(r.fundno), "2022-01", "2022-12")["mret"])
        else:
            ret = compound(stock_returns(int(r.permno), "2022-01", "2022-12")["mthret"])
        res[f"{r.account}:{r.ticker}"] = r.value * ret
    start = float(v["value"].sum() if with_cash else v.loc[v["type"] != "cash", "value"].sum())
    loss = sum(res.values())
    worst = sorted((k for k in res if not k.endswith(":USD")), key=lambda k: res[k])[:3]
    return {
        "start_value_usd": round(start, 2),
        "change_2022_usd": round(loss, 2),
        "change_2022_pct": round(loss / start * 100, 2),
        "worst3_positions": [k.split(":")[1] for k in worst],
        "worst3_change_usd": [round(res[k], 2) for k in worst],
    }


gold = stress("2021-12")                                  # units held from end-2021
gold["current_holdings_scenario"] = stress("2024-12")     # 2022 replayed on today's positions
gold["cash_excluded"] = stress("2021-12", with_cash=False)                   # % over invested assets
gold["current_holdings_cash_excluded"] = stress("2024-12", with_cash=False)
print(json.dumps(gold))
