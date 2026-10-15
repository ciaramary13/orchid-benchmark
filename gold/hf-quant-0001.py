# Gold script for task hf-quant-0001
# Question: WTI May 2020 contract settlement on 20 Apr 2020
# Definition: NYMEX light sweet crude (CL) May 2020 contract, daily settlement in USD per barrel
# Note: the settlement was negative; the June contract (the next one) settled near +20 that day.
# Input: snapshot_raw/ds_futures_daily.parquet (frozen snapshot, never live Datastream)

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "ds_futures_daily.parquet")
DATE = "2020-04-20"

fu = pd.read_parquet(SNAPSHOT_FILE)
rows = fu[(fu["dsmnem"] == "NCL0520") & (fu["date_"] == DATE)]

# Sanity checks: one row, right exchange contract, currency and unit, last trade still ahead
if len(rows) != 1:
    raise ValueError("Expected one NCL0520 row on " + DATE + ", got " + str(len(rows)))
row = rows.iloc[0]
if row["exchtickersymb"] != "CL" or row["isocurrcode"] != "USD" or row["unitdesc"] != "Barrels":
    raise ValueError("NCL0520 is not the NYMEX WTI contract in USD per barrel")
if str(row["lasttrddate"].date()) != "2020-04-21":
    raise ValueError("Expected last trade on 2020-04-21, got " + str(row["lasttrddate"].date()))

settlement = float(row["settlement"])

gold = {
    "settlement_usd_per_bbl": round(settlement, 2),
}

print(json.dumps(gold))
