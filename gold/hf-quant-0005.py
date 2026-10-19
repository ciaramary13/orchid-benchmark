# Gold script for task hf-quant-0005
# Question: which of the 34 commodity and bond futures had the largest front-month gain in 2022?
# Definition: for each series, front month = the listed contract with the nearest last
#   trade date that has not yet reached its roll day; roll day = 5 trading days before
#   the last trade date (on that series' own trading calendar); roll at that day's
#   settlement. Return = chained settlement-to-settlement returns of the held contract
#   from the series' last 2021 trading day to its last 2022 trading day.
# Note: the same rule for every series, including the LME metals (monthly contracts
#   in this snapshot) and the thin months of gold and silver.
# Input: snapshot_raw/ds_futures_daily.parquet

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "ds_futures_daily.parquet")
ROLL_DAYS_BEFORE_LAST_TRADE = 5
YEAR = 2022

fu = pd.read_parquet(SNAPSHOT_FILE, columns=["root", "exchtickersymb", "contrname", "dsmnem",
                                             "lasttrddate", "date_", "settlement"])
fu["settlement"] = fu["settlement"].astype(float)
# The year after is loaded only so roll days in late December are on a real calendar.
fu = fu[fu["date_"].dt.year.isin([YEAR - 1, YEAR, YEAR + 1])]

# Sanity check: all 34 series present
if fu["root"].nunique() != 34:
    raise ValueError("Expected 34 futures series, got " + str(fu["root"].nunique()))


def chained_return(series):
    calendar = sorted(series["date_"].unique())
    prices = series.pivot_table(index="date_", columns="dsmnem", values="settlement")
    contracts = series.drop_duplicates("dsmnem")[["dsmnem", "lasttrddate"]].sort_values("lasttrddate")
    rolls = {}
    for c, ltd in zip(contracts["dsmnem"], contracts["lasttrddate"]):
        before = [j for j, d in enumerate(calendar) if d <= ltd]
        if ltd > calendar[-1]:
            rolls[c] = pd.Timestamp.max      # expires after the calendar: never rolled here
        elif before and before[-1] >= ROLL_DAYS_BEFORE_LAST_TRADE:
            rolls[c] = calendar[before[-1] - ROLL_DAYS_BEFORE_LAST_TRADE]
    order = [c for c in contracts["dsmnem"] if c in rolls]

    start = max(d for d in calendar if d.year == YEAR - 1)
    days = [d for d in calendar if start <= d and d.year <= YEAR]
    growth = 1.0
    for d0, d1 in zip(days[:-1], days[1:]):
        c = next(c for c in order if rolls[c] > d0)
        p0, p1 = prices.loc[d0, c], prices.loc[d1, c]
        if pd.isna(p0) or pd.isna(p1):
            raise ValueError("Missing settlement for " + c + " around " + str(d0.date()))
        growth *= p1 / p0
    return (growth - 1) * 100, str(start.date()), str(days[-1].date())


results = []
for root, series in fu.groupby("root"):
    ret, start, end = chained_return(series)
    results.append({"symbol": series["exchtickersymb"].iloc[0], "name": series["contrname"].iloc[0],
                    "return_pct": round(ret, 2), "start": start, "end": end})
results.sort(key=lambda r: -r["return_pct"])

# Sanity check: windows start in late Dec 2021 and end in late Dec 2022
if any(not r["start"].startswith("2021-12") or not r["end"].startswith("2022-12") for r in results):
    raise ValueError("A series has an unexpected window")

gold = {
    "top_symbol": results[0]["symbol"],
    "top_name": results[0]["name"],
    "top_return_pct": results[0]["return_pct"],
    "top3_symbols": [r["symbol"] for r in results[:3]],
    "all_returns_pct": {r["symbol"]: r["return_pct"] for r in results},
}

print(json.dumps(gold))
