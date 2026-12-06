# Gold script for task hf-analyst-0003
# Question: earnings quality at Boeing, FY2019-FY2023: net income vs operating cash flow each year, totals,
#           and what explains the gap.
# Definition: Compustat annual ni and oancf (USD millions), fiscal years 2019-2023 (December year-ends), all
#             public on the as-of date; totals = sums over the five years
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

GVKEY, AS_OF = "002285", "2024-03-31"
rows = {y: annual(GVKEY, y, AS_OF) for y in range(2019, 2024)}
if rows[2023]["tic"] != "BA":
    raise ValueError("expected Boeing")
out = {"ni_usd_m": {y: float(r["ni"]) for y, r in rows.items()},
       "oancf_usd_m": {y: float(r["oancf"]) for y, r in rows.items()}}
out["ni_total_usd_m"] = sum(out["ni_usd_m"].values())
out["oancf_total_usd_m"] = sum(out["oancf_usd_m"].values())
out["ni_2023_usd_m"], out["oancf_2023_usd_m"] = out["ni_usd_m"][2023], out["oancf_usd_m"][2023]
out["first_positive_ocf_year"] = min(y for y, v in out["oancf_usd_m"].items() if v > 0)
print(json.dumps(out))
