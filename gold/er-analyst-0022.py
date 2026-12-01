# Gold script for task er-analyst-0022
# Question (false premise): "Given Tesla's net loss in FY2023, what was its net margin?"
# Definition: Tesla made a profit in FY2023; net margin = ni / sale, Compustat FY2023, public on 2024-03-31
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

r = annual("184996", 2023, "2024-03-31")
if float(r["ni"]) <= 0:
    raise ValueError("premise check: expected a profit")
print(json.dumps({"net_income_usd_m": float(r["ni"]), "revenue_usd_m": float(r["sale"]),
                  "net_margin_pct": round(float(r["ni"]) / float(r["sale"]) * 100, 2), "premise_true": False}))
