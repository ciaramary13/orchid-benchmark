# Gold script for task hf-pm-0003
# Question: change in the US 2s10s spread over calendar 2022, in basis points
# Definition: spread = DGS10 - DGS2 (FRED constant maturity, percent) on the last
#   trading day of each year with a published value; change = end-2022 minus end-2021, x 100 for bp
# Note: FRED marks holidays with "."; 31 Dec 2021 and 30 Dec 2022 are the last trading days.
# Input: snapshot_raw/fred_treasury_curve.csv (frozen snapshot, never live FRED)

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "fred_treasury_curve.csv")

curve = pd.read_csv(SNAPSHOT_FILE, na_values=".", parse_dates=["date"]).set_index("date")
curve = curve[["DGS2", "DGS10"]].dropna()


def last_spread(year):
    rows = curve[curve.index.year == year]
    day = rows.index.max()
    return day, (rows.loc[day, "DGS10"] - rows.loc[day, "DGS2"]) * 100


start_day, start_bp = last_spread(2021)
end_day, end_bp = last_spread(2022)

# Sanity checks: the expected year-end dates, yields in percent
if str(start_day.date()) != "2021-12-31" or str(end_day.date()) != "2022-12-30":
    raise ValueError("Unexpected year-end dates " + str(start_day.date()) + ", " + str(end_day.date()))
if not (0 < curve.loc[end_day, "DGS10"] < 20):
    raise ValueError("Yields should be in percent")

gold = {
    "spread_end_2021_bp": round(start_bp, 1),
    "spread_end_2022_bp": round(end_bp, 1),
    "change_bp": round(end_bp - start_bp, 1),
}

print(json.dumps(gold))
