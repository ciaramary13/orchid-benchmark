# Gold script for task pe-assoc-0006
# Question: Waste Management's free cash flow conversion, FY2021-FY2023: FCF / EBITDA each year and the average.
# Definition: Compustat annual: FCF = oancf - capx; EBITDA = oibdp; conversion = FCF / EBITDA (percent);
#             average = simple mean of the three yearly ratios
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

conv = {}
for y in (2021, 2022, 2023):
    r = annual("014477", y, "2024-03-31")
    if r["tic"] != "WM":
        raise ValueError("expected Waste Management")
    conv[y] = (float(r["oancf"]) - float(r["capx"])) / float(r["oibdp"]) * 100
print(json.dumps({f"fy{y}_conversion_pct": round(v, 2) for y, v in conv.items()}
                 | {"average_conversion_pct": round(sum(conv.values()) / 3, 2)}))
