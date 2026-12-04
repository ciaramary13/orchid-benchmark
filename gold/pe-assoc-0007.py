# Gold script for task pe-assoc-0007
# Question: how much more debt could Hershey carry at 5.0x FY2024 EBITDA, and what is its leverage today?
# Definition: Compustat FY2024: total debt = dltt + dlc; EBITDA = oibdp; current leverage = total debt / EBITDA;
#             capacity at 5.0x = 5 x EBITDA; incremental = capacity - total debt (USD millions)
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

r = annual("005597", 2024, "2025-03-31")
if r["tic"] != "HSY":
    raise ValueError("expected Hershey")
debt, e = float(r["dltt"] + r["dlc"]), float(r["oibdp"])
print(json.dumps({"total_debt_usd_m": round(debt, 1), "ebitda_usd_m": e, "leverage_x": round(debt / e, 2),
                  "incremental_debt_usd_m": round(5 * e - debt, 1)}))
