# Gold script for task wm-advisor-0019
# Question: Stress test: had the household held these same units from end-2021 through 2022, what would it have
#           lost in dollars and percent, and which three positions lost the most?
# Definition: start value = units x Dec-2021 month-end NAV (funds) or close (stocks); cash unchanged (0% return);
#             2022 result per position = start value x compounded 2022 monthly total return (distributions reinvested);
#             household loss = sum of the position results; % = loss / total start value incl. cash
# Note: hypothetical, uses the 2024 holdings file's units. Replaces the draft's fund comparison (too close to wm-advisor-0005).
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import compound, fund_returns, household_values, stock_returns

v = household_values("2021-12")
res = {}
for r in v.itertuples():
    if r.type == "cash":
        ret = 0.0
    elif r.type == "fund":
        ret = compound(fund_returns(int(r.fundno), "2022-01", "2022-12")["mret"])
    else:
        ret = compound(stock_returns(int(r.permno), "2022-01", "2022-12")["mthret"])
    res[f"{r.account}:{r.ticker}"] = r.value * ret
start = float(v["value"].sum())
loss = sum(res.values())
worst = sorted((k for k in res if not k.endswith(":USD")), key=lambda k: res[k])[:3]

gold = {
    "start_value_usd": round(start, 2),
    "change_2022_usd": round(loss, 2),
    "change_2022_pct": round(loss / start * 100, 2),
    "worst3_positions": [k.split(":")[1] for k in worst],
    "worst3_change_usd": [round(res[k], 2) for k in worst],
}
print(json.dumps(gold))
