# Gold script for task hf-quant-0003
# Question: COMEX gold front-month return over calendar 2024, rolling 5 trading days before last trade
# Definition: front month = the nearest active gold contract (Feb, Apr, Jun, Aug, Oct, Dec)
#   that has not yet reached its roll day; roll day = 5 trading days before the
#   contract's last trade date; roll at that day's settlement. Daily returns are the
#   held contract's settlement-to-settlement change, chained from the last 2023
#   settlement (29 Dec 2023) to the last 2024 settlement (31 Dec 2024).
# Note: the odd months (Jan, Mar, May, ...) are thin and are not front months under this rule.
# Input: snapshot_raw/ds_futures_daily.parquet

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "ds_futures_daily.parquet")
ROOT = "GC"
ACTIVE_MONTHS = {2, 4, 6, 8, 10, 12}
ROLL_DAYS_BEFORE_LAST_TRADE = 5

fu = pd.read_parquet(SNAPSHOT_FILE, columns=["root", "exchtickersymb", "dsmnem", "contrdate",
                                             "lasttrddate", "date_", "settlement"])
fu = fu[fu["root"] == ROOT].copy()
fu["settlement"] = fu["settlement"].astype(float)

# Sanity checks: the COMEX gold series in USD per ounce
if set(fu["exchtickersymb"]) != {"GC"}:
    raise ValueError("Expected the COMEX GC series")

calendar = sorted(fu["date_"].unique())
prices = fu.pivot_table(index="date_", columns="dsmnem", values="settlement")
contracts = fu.drop_duplicates("dsmnem")[["dsmnem", "contrdate", "lasttrddate"]].copy()
contracts["month"] = contracts["contrdate"].str.zfill(4).str[:2].astype(int)
contracts = contracts[contracts["month"].isin(ACTIVE_MONTHS)].sort_values("lasttrddate")


def roll_day(last_trade):
    """The trading day ROLL_DAYS_BEFORE_LAST_TRADE days before the last trade date."""
    i = max(j for j, d in enumerate(calendar) if d <= last_trade)
    return calendar[i - ROLL_DAYS_BEFORE_LAST_TRADE]


contracts["roll_day"] = contracts["lasttrddate"].map(roll_day)


def held_after_close(day):
    """The contract held at the close of `day`: the first one whose roll day is later."""
    return contracts[contracts["roll_day"] > day].iloc[0]["dsmnem"]


days = [d for d in calendar if pd.Timestamp("2023-12-29") <= d <= pd.Timestamp("2024-12-31")]
if str(pd.Timestamp(days[0]).date()) != "2023-12-29" or str(pd.Timestamp(days[-1]).date()) != "2024-12-31":
    raise ValueError("Expected the window 2023-12-29 to 2024-12-31")

growth = 1.0
held_contracts = []
for d0, d1 in zip(days[:-1], days[1:]):
    c = held_after_close(d0)
    p0, p1 = prices.loc[d0, c], prices.loc[d1, c]
    if pd.isna(p0) or pd.isna(p1):
        raise ValueError("Missing settlement for " + c + " on " + str(d0) + " or " + str(d1))
    growth *= p1 / p0
    if not held_contracts or held_contracts[-1] != c:
        held_contracts.append(c)

gold = {
    "return_2024_pct": round((growth - 1) * 100, 2),
    "contracts_held": held_contracts,
}

print(json.dumps(gold))
