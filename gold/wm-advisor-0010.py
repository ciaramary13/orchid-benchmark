# Gold script for task wm-advisor-0010
# Question: The household's asset-weighted expense ratio across its funds.
# Definition: weight = each fund's value on 31 Dec 2024 (units x month-end NAV, as wm-advisor-0009);
#             expense ratio = from the latest annual report public on 2025-01-15 (fiscal year-end + 70 days);
#             weighted ratio = sum(value x ratio) / sum(value) over the 7 funds only (no stocks, no cash);
#             annual cost = sum(value x ratio)
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_mf_fees.csv

import json

from _common import fund_expense_ratio, household_values

AS_OF = "2025-01-15"
v = household_values("2024-12")
funds = v[v["type"] == "fund"].copy()
if len(funds) != 7:
    raise ValueError("expected 7 funds")
ratios = {}
for r in funds.itertuples():
    er, fye = fund_expense_ratio(int(r.fundno), AS_OF)
    ratios[r.ticker] = {"ratio_pct": round(er * 100, 4), "fiscal_year_end": fye}
    funds.loc[r.Index, "er"] = er
cost = float((funds["value"] * funds["er"]).sum())
weighted = cost / float(funds["value"].sum())

gold = {
    "weighted_expense_ratio_pct": round(weighted * 100, 4),
    "annual_fund_cost_usd": round(cost, 2),
    "fund_value_usd": round(float(funds["value"].sum()), 2),
    "ratios": ratios,
}
print(json.dumps(gold))
