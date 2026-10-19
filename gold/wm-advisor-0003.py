# Gold script for task wm-advisor-0003
# Question: how did the US Treasury curve's shape change from end-2019 to end-2023, and what does it signal?
# Definition: FRED constant-maturity yields (percent) on the last trading day of each
#   year (31 Dec 2019, 29 Dec 2023). Spreads in basis points: 10Y-2Y and 10Y-3M.
#   The answer is graded with a rubric; these are the numbers it must be grounded in.
# Input: snapshot_raw/fred_treasury_curve.csv

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "fred_treasury_curve.csv")
TENORS = {"3M": "DGS3MO", "2Y": "DGS2", "5Y": "DGS5", "10Y": "DGS10", "30Y": "DGS30"}

curve = pd.read_csv(SNAPSHOT_FILE, na_values=".", parse_dates=["date"]).set_index("date")
curve = curve[list(TENORS.values())].dropna()


def year_end(year):
    rows = curve[curve.index.year == year]
    day = rows.index.max()
    return day, rows.loc[day]


d0, y0 = year_end(2019)
d1, y1 = year_end(2023)

# Sanity checks: expected dates, percent units
if str(d0.date()) != "2019-12-31" or str(d1.date()) != "2023-12-29":
    raise ValueError("Unexpected year-end dates")
if not (0 < y1["DGS10"] < 20):
    raise ValueError("Yields should be in percent")


def snapshot(y):
    out = {k: round(float(y[v]), 2) for k, v in TENORS.items()}
    out["spread_10y_2y_bp"] = round((y["DGS10"] - y["DGS2"]) * 100)
    out["spread_10y_3m_bp"] = round((y["DGS10"] - y["DGS3MO"]) * 100)
    return out


s0, s1 = snapshot(y0), snapshot(y1)
gold = {
    "end_2019": {"date": str(d0.date()), **s0},
    "end_2023": {"date": str(d1.date()), **s1},
    "change_bp": {k: round((s1[k] - s0[k]) * 100) for k in TENORS},
    "shape_end_2019": "upward sloping (positive 10Y-2Y and 10Y-3M)" if s0["spread_10y_3m_bp"] > 0 else "inverted",
    "shape_end_2023": "inverted (negative 10Y-2Y and 10Y-3M)" if s1["spread_10y_3m_bp"] < 0 and s1["spread_10y_2y_bp"] < 0 else "not inverted",
}

print(json.dumps(gold))
