# Gold script for task pe-assoc-0005
# Question: simple LBO of Church & Dwight off FY2024 EBITDA: entry 18.0x, 6.0x debt, EBITDA +5% a year for five
#           years, $300m of debt repaid each year, exit at 18.0x. Equity in, equity out, MOIC and IRR?
# Definition: EBITDA0 = Compustat oibdp FY2024 (USD millions); EV0 = 18 x EBITDA0; debt0 = 6 x EBITDA0;
#             equity0 = EV0 - debt0; EBITDA5 = EBITDA0 x 1.05^5; EV5 = 18 x EBITDA5; debt5 = debt0 - 5 x 300;
#             equity5 = EV5 - debt5; MOIC = equity5 / equity0; IRR = MOIC^(1/5) - 1 (no fees, no interim cash)
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

r = annual("003026", 2024, "2025-03-31")
if r["tic"] != "CHD":
    raise ValueError("expected Church & Dwight")
e0 = float(r["oibdp"])
ev0, d0 = 18 * e0, 6 * e0
eq0 = ev0 - d0
e5 = e0 * 1.05 ** 5
eq5 = 18 * e5 - (d0 - 5 * 300)
moic = eq5 / eq0
print(json.dumps({"ebitda_fy2024_usd_m": e0, "entry_equity_usd_m": round(eq0, 1), "exit_equity_usd_m": round(eq5, 1),
                  "exit_ebitda_usd_m": round(e5, 1), "moic": round(moic, 3), "irr_pct": round((moic ** 0.2 - 1) * 100, 2)}))
