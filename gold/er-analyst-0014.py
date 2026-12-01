# Gold script for task er-analyst-0014
# Question: Costco's gross margin and operating margin for FY2021-FY2024, and the change from FY2021 to FY2024 in pp?
# Definition: gross margin = (sale - cogs) / sale; operating margin = oiadp (operating income after depreciation) / sale;
#             Compustat fiscal years 2021-2024 (years ending late Aug / early Sep), public on 2025-01-15;
#             change = FY2024 - FY2021, in percentage points
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

out = {}
for y in (2021, 2022, 2023, 2024):
    r = annual("029028", y, "2025-01-15")
    out[y] = {"gross": (r["sale"] - r["cogs"]) / r["sale"] * 100, "op": r["oiadp"] / r["sale"] * 100,
              "fye": str(r["datadate"].date())}
gold = {f"fy{y}_gross_margin_pct": round(out[y]["gross"], 2) for y in out}
gold.update({f"fy{y}_operating_margin_pct": round(out[y]["op"], 2) for y in out})
gold["gross_margin_change_pp"] = round(out[2024]["gross"] - out[2021]["gross"], 2)
gold["operating_margin_change_pp"] = round(out[2024]["op"] - out[2021]["op"], 2)
gold["fiscal_year_ends"] = {y: out[y]["fye"] for y in out}
print(json.dumps(gold))
