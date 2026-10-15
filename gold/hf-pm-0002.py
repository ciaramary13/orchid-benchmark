# Gold script for task hf-pm-0002
# Question: EUR/USD spot on 30 Dec 2022
# Definition: EUR/USD = USD per 1 EUR = 1 / (EUR per USD), Datastream spot mid rate
# Note: the file stores EUR per USD (ccy_per_usd), so the quote must be inverted.
# Input: snapshot_raw/ds_fx_daily.parquet (frozen snapshot, never live Datastream)

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "ds_fx_daily.parquet")
DATE = "2022-12-30"

fx = pd.read_parquet(SNAPSHOT_FILE)
rows = fx[(fx["currency"] == "EUR") & (fx["ratetype"] == "SPOT") & (fx["exratedate"] == DATE)]

# Sanity checks: one EUR spot row from the expected series, stored as EUR per USD
if len(rows) != 1:
    raise ValueError("Expected one EUR spot row on " + DATE + ", got " + str(len(rows)))
row = rows.iloc[0]
if row["exratecode"] != "Y10011":
    raise ValueError("Unexpected EUR spot series " + row["exratecode"])
eur_per_usd = float(row["ccy_per_usd"])
if not 0.6 < eur_per_usd < 1.2:
    raise ValueError("Expected EUR per USD, got " + str(eur_per_usd))

eurusd = 1 / eur_per_usd

gold = {
    "eurusd": round(eurusd, 4),
}

print(json.dumps(gold))
