# Gold script for task wm-advisor-0009
# Question: Value the household in tasks/inputs/wm_household_2024-12-31.csv on 31 Dec 2024: each account and the total.
# Definition: fund = units x CRSP Mutual Funds month-end NAV for Dec 2024 (IVV at its NAV too);
#             stock = shares x CRSP closing price on 31 Dec 2024; cash at face value;
#             account total = sum of its positions; household total = sum of the three accounts
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import household_values

v = household_values("2024-12")
acc = v.groupby("account")["value"].sum()
# Sanity checks: three accounts, 12 positions, accounts add up to the total
if len(acc) != 3 or len(v) != 12 or abs(acc.sum() - v["value"].sum()) > 0.01:
    raise ValueError("household file changed")

gold = {
    "joint_taxable_usd": round(float(acc["joint_taxable"]), 2),
    "ira_spouse_1_usd": round(float(acc["ira_spouse_1"]), 2),
    "ira_spouse_2_usd": round(float(acc["ira_spouse_2"]), 2),
    "household_total_usd": round(float(v["value"].sum()), 2),
    "positions": {f'{r.account}:{r.ticker}': round(r.value, 2) for r in v.itertuples()},
}
print(json.dumps(gold))
