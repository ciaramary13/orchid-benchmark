# Gold script for task er-analyst-0002
# Question: NVDA total return in calendar 2023
# Definition: compounded CRSP monthly total return (mthret, dividends reinvested), Jan-Dec 2023, Nvidia (permno 86580), in percent
# Note: monthly returns must be compounded, not added. The sum of the twelve monthly returns is far
#       from the right answer in a year this strong.
# Input: snapshot_raw/crsp_msf_v2_sp500.csv

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
PERMNO = 86580

msf = pd.read_csv(SNAPSHOT_FILE, usecols=["permno", "mthcaldt", "ticker", "mthret"])
rows = msf[(msf["permno"] == PERMNO) & (msf["mthcaldt"] >= "2023-01-01") & (msf["mthcaldt"] <= "2023-12-31")]

# Sanity checks: right stock, twelve months, no missing returns
if set(rows["ticker"]) != {"NVDA"}:
    raise ValueError("permno " + str(PERMNO) + " is not NVDA in 2023")
if len(rows) != 12 or rows["mthret"].isna().any():
    raise ValueError("Expected 12 non-missing monthly returns in 2023, got " + str(rows["mthret"].notna().sum()))

growth = 1.0
for r in rows.sort_values("mthcaldt")["mthret"]:
    growth = growth * (1 + r)

gold = {
    "total_return_2023_pct": round((growth - 1) * 100, 2),
}

print(json.dumps(gold))
