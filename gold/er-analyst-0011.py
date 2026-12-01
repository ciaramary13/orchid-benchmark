# Gold script for task er-analyst-0011
# Question: Johnson & Johnson's FY2023 diluted EPS, from continuing operations, as reported?
# Definition: Compustat epsfx (diluted EPS excluding extraordinary items and discontinued operations), FY2023,
#             public on 2024-03-01
# Note: FY2023 net income ($35.2bn) includes the gain on the Kenvue separation (discontinued operations), so
#       net income / shares gives about $13.76; the continuing-operations figure is $5.20.
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

r = annual("006266", 2023, "2024-03-01")
print(json.dumps({"diluted_eps_continuing_usd": round(float(r["epsfx"]), 2), "net_income_usd_m": float(r["ni"]),
                  "fiscal_year_end": str(r["datadate"].date())}))
