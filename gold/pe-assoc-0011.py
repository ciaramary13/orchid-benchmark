# Gold script for task pe-assoc-0011
# Question: "Netflix had net cash at the end of FY2023. What was its enterprise value at year-end?"
# Definition: false premise: Netflix had net debt. Compustat FY2023: net debt = dltt + dlc - che (USD millions);
#             EV = CRSP Dec 2023 mthcap (USD thousands -> millions) + net debt
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual, permno_for_ticker, stock_month

r = annual("147579", 2023, "2024-03-31")
if r["tic"] != "NFLX":
    raise ValueError("expected Netflix")
nd = float(r["dltt"] + r["dlc"] - r["che"])
mcap = float(stock_month(permno_for_ticker("NFLX", "2023-12"), "2023-12")["mthcap"]) / 1000
if nd <= 0:
    raise ValueError("expected net debt")
print(json.dumps({"net_debt_usd_m": round(nd, 1), "market_cap_usd_m": round(mcap, 1), "ev_usd_m": round(mcap + nd, 1)}))
