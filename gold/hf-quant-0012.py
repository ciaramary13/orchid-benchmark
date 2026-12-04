# Gold script for task hf-quant-0012
# Question: "The 2s10s curve un-inverted in 2023. On what date did it first close positive again?"
# Definition: false premise: 10Y - 2Y (FRED DGS10 - DGS2) stayed negative every trading day of 2023. The
#             inversion that spans 2023 (from July 2022) first closed positive on the first 2024 date with
#             DGS10 - DGS2 > 0; also the 2023 maximum (least negative) spread in bp
# Inputs: snapshot_raw/fred_treasury_curve.csv

import json

from _markets import curve

c = curve()
s = (c["DGS10"] - c["DGS2"]).dropna()
y23 = s[s.index.year == 2023]
if (y23 > 0).any():
    raise ValueError("expected no positive close in 2023")
last_pos_before = s[(s.index < "2023-01-01") & (s > 0)].index.max()   # the inversion that spans 2023
inv_start = s[s.index > last_pos_before].index.min()
first_pos = s[(s.index > inv_start) & (s > 0)].index.min()
if not (s[(s.index >= inv_start) & (s.index < first_pos)] <= 0).all():
    raise ValueError("expected an unbroken inversion")
print(json.dumps({"inversion_start": str(inv_start.date()), "first_positive_date": str(first_pos.date()),
                  "first_positive_spread_bp": round(float(s[first_pos]) * 100),
                  "max_2023_spread_bp": round(float(y23.max()) * 100), "min_2023_spread_bp": round(float(y23.min()) * 100)}))
