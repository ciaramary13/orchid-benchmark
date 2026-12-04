# Gold script for task pe-assoc-0004
# Question: Kraft Heinz's total debt and net debt at the end of FY2023, in USD millions.
# Definition: Compustat annual, fiscal year 2023 (Dec 2023): total debt = dltt + dlc; net debt = total debt - che
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

r = annual("005568", 2023, "2024-03-31")
if r["tic"] != "KHC":
    raise ValueError("expected Kraft Heinz")
debt = float(r["dltt"] + r["dlc"])
print(json.dumps({"total_debt_usd_m": round(debt, 1), "net_debt_usd_m": round(debt - float(r["che"]), 1),
                  "dltt": float(r["dltt"]), "dlc": float(r["dlc"]), "che": float(r["che"])}))
