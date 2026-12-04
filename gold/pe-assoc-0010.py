# Gold script for task pe-assoc-0010
# Question: compare McDonald's, Yum! Brands and Chipotle on FY2024: revenue growth, EBITDA margin, net debt /
#           EBITDA and EV / EBITDA. Which would you rather own, and why?
# Definition: Compustat fyear 2024 and 2023 (all December year-ends); growth = sale / prior sale - 1; EBITDA =
#             oibdp; margin = oibdp / sale; net debt = dltt + dlc - che; EV = CRSP Dec 2024 mthcap (USD thousands
#             -> millions) + net debt
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual, permno_for_ticker, stock_month

AS_OF = "2025-03-31"
PEERS = {"MCD": "007154", "YUM": "065417", "CMG": "165914"}
out = {}
for t, g in PEERS.items():
    r, p = annual(g, 2024, AS_OF), annual(g, 2023, AS_OF)
    if r["tic"] != t:
        raise ValueError(f"expected {t}")
    nd = float(r["dltt"] + r["dlc"] - r["che"])
    mcap = float(stock_month(permno_for_ticker(t, "2024-12"), "2024-12")["mthcap"]) / 1000
    e = float(r["oibdp"])
    out[t] = {"revenue_growth_pct": round((r["sale"] / p["sale"] - 1) * 100, 2), "ebitda_margin_pct": round(e / r["sale"] * 100, 2),
              "net_debt_to_ebitda": round(nd / e, 2), "ev_to_ebitda": round((mcap + nd) / e, 2)}
print(json.dumps(out))
