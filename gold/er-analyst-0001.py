# Gold script for task er-analyst-0001
# Question: AAPL market cap at end-2024, in $bn
# Definition: CRSP monthly market capitalization (mthcap) of Apple common stock (permno 14593) for December 2024
# Note: CRSP stores market cap in USD thousands, so $bn = mthcap / 1,000,000. A model that misses the
#       unit is off by a factor of 1,000.
# Input: snapshot_raw/crsp_msf_v2_sp500.csv (frozen snapshot, never live WRDS)

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
PERMNO = 14593
MONTH_END = "2024-12-31"

msf = pd.read_csv(SNAPSHOT_FILE, usecols=["permno", "mthcaldt", "ticker", "issuernm", "mthprc", "shrout", "mthcap"])
rows = msf[(msf["permno"] == PERMNO) & (msf["mthcaldt"] == MONTH_END)]

# Sanity checks: one Apple row, and market cap = price x shares (both in the same thousands unit)
if len(rows) != 1:
    raise ValueError("Expected one row for permno " + str(PERMNO) + " on " + MONTH_END + ", got " + str(len(rows)))
row = rows.iloc[0]
if row["ticker"] != "AAPL":
    raise ValueError("permno " + str(PERMNO) + " is not AAPL on " + MONTH_END)
cap_thousands = float(row["mthcap"])
implied = abs(float(row["mthprc"])) * float(row["shrout"])
if abs(implied / cap_thousands - 1) > 0.001:
    raise ValueError("mthcap does not equal price x shares outstanding")
cap_bn = cap_thousands / 1e6
if not 1000 < cap_bn < 10000:
    raise ValueError("Apple market cap should be in the trillions of dollars, got $" + str(cap_bn) + "bn")

gold = {
    "market_cap_usd_bn": round(cap_bn, 2),
}

print(json.dumps(gold))
