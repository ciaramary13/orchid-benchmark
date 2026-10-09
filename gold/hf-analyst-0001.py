# Gold script for task hf-analyst-0001
# Question: MSFT gross margin FY24 vs FY23
# Definition: gross margin = (SALE - COGS) / SALE, Compustat annual fundamentals
# Note: Compustat moves D&A out of COGS, so this differs from Microsoft's reported gross margin.
# Input: snapshot_raw/pilot_funda_msft.csv (frozen snapshot, never live WRDS)

import csv
import json
import os

SNAPSHOT_FILE = os.path.join("snapshot_raw", "pilot_funda_msft.csv")

# Load rows, keyed by fiscal year
rows = {}
f = open(SNAPSHOT_FILE)
reader = csv.DictReader(f)
for row in reader:
    rows[int(row["fyear"])] = row
f.close()

# Sanity checks: right company, June fiscal year-end, both years present
for year in [2023, 2024]:
    if year not in rows:
        raise ValueError("Missing fiscal year " + str(year))
    if rows[year]["gvkey"].zfill(6) != "012141":
        raise ValueError("Wrong company in row for " + str(year))
    if int(float(rows[year]["fyr"])) != 6:
        raise ValueError("Expected June fiscal year-end for " + str(year))


def gross_margin_pct(row):
    sale = float(row["sale"])
    cogs = float(row["cogs"])
    return (sale - cogs) / sale * 100


gm_2023 = gross_margin_pct(rows[2023])
gm_2024 = gross_margin_pct(rows[2024])

gold = {
    "fy2024_gm_pct": round(gm_2024, 2),
    "change_pp": round(gm_2024 - gm_2023, 2),
}

print(json.dumps(gold))