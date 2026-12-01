# Gold script for task er-analyst-0016
# Question: Microsoft FY2024 free cash flow and FCF yield on its market cap at the fiscal year-end?
# Definition: FCF = operating cash flow (oancf) - capital expenditure (capx, reported as a positive outflow);
#             market cap = CRSP month-end market cap for June 2024 (last trading day 28 Jun 2024, USD thousands);
#             FCF yield = FCF / market cap x 100; FY2024 public on 2024-09-30
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import annual, stock_month

r = annual("012141", 2024, "2024-09-30")
if float(r["capx"]) <= 0:
    raise ValueError("capx should be a positive outflow")
fcf = float(r["oancf"]) - float(r["capx"])
m = stock_month(10107, "2024-06")
cap_m = float(m["mthcap"]) / 1000
print(json.dumps({"fcf_usd_m": round(fcf, 1), "operating_cash_flow_usd_m": float(r["oancf"]), "capex_usd_m": float(r["capx"]),
                  "market_cap_usd_bn": round(cap_m / 1000, 1), "fcf_yield_pct": round(fcf / cap_m * 100, 2),
                  "price_date": str(m["mthcaldt"].date())}))
