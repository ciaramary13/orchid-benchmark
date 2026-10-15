# Gold script for task wm-advisor-0001
# Question: 10-year US Treasury yield on 31 Mar 2023
# Definition: FRED DGS10 (10-year constant-maturity yield), in percent as FRED stores it
# Note: FRED marks holidays with "." rather than leaving them out, so the date must be a real value.
# Input: snapshot_raw/fred_treasury_curve.csv (frozen snapshot, never live FRED)

import csv
import json
import os

SNAPSHOT_FILE = os.path.join("snapshot_raw", "fred_treasury_curve.csv")
DATE = "2023-03-31"

# Load the row for the date
row = None
f = open(SNAPSHOT_FILE)
reader = csv.DictReader(f)
for r in reader:
    if r["date"] == DATE:
        row = r
f.close()

# Sanity checks: date present, a real value (not a holiday marker), percent not decimal
if row is None:
    raise ValueError("Missing date " + DATE)
if row["DGS10"] == ".":
    raise ValueError("DGS10 is marked missing on " + DATE)
yield_10y = float(row["DGS10"])
if not 0.5 < yield_10y < 20:
    raise ValueError("DGS10 should be in percent, got " + str(yield_10y))

gold = {
    "yield_10y_pct": round(yield_10y, 2),
}

print(json.dumps(gold))
