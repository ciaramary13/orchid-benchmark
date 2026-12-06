# Gold script for task hf-pm-0016
# Question: how did the US Treasury curve change over 2025 (31 Dec 2024 to 31 Dec 2025), and what kind of
#           move was it?
# Definition: FRED constant-maturity yields on each year's last trading day; changes in bp for 3M, 2Y, 10Y,
#             30Y; 2s10s and 3m10y spreads at both dates (bp)
# Note: front end fell much more than the long end (30Y rose): a bull steepener led by Fed cuts.
# Inputs: snapshot_raw/fred_treasury_curve.csv

import json

from _markets import curve_on, last_curve_date

cols = {"3M": "DGS3MO", "2Y": "DGS2", "10Y": "DGS10", "30Y": "DGS30"}
a_d, b_d = last_curve_date(2024), last_curve_date(2025)
a, b = curve_on(a_d, list(cols.values())), curve_on(b_d, list(cols.values()))
if str(a_d.date()) != "2024-12-31" or str(b_d.date()) != "2025-12-31":
    raise ValueError("unexpected year-end dates")
out = {"start": {k: float(a[v]) for k, v in cols.items()}, "end": {k: float(b[v]) for k, v in cols.items()}}
out["change_bp"] = {k: round((b[v] - a[v]) * 100) for k, v in cols.items()}
out["spread_2s10s_bp"] = {"start": round((a["DGS10"] - a["DGS2"]) * 100), "end": round((b["DGS10"] - b["DGS2"]) * 100)}
out["spread_3m10y_bp"] = {"start": round((a["DGS10"] - a["DGS3MO"]) * 100), "end": round((b["DGS10"] - b["DGS3MO"]) * 100)}
print(json.dumps(out))
