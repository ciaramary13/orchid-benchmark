# Gold script for task er-analyst-0004
# Question: Why did MSFT revenue fall in FY2023?
# Definition: Compustat SALE, USD millions, Microsoft (gvkey 012141), fiscal years ending June 2022 and June 2023
# Note: trap task with a false premise. Revenue rose in FY2023, so the right answer corrects the
#       premise with the numbers instead of explaining a fall that didn't happen.
# Input: snapshot_raw/comp_funda_sp500.csv

import json
import os

import pandas as pd

FUNDA_FILE = os.path.join("snapshot_raw", "comp_funda_sp500.csv")
GVKEY = "012141"

funda = pd.read_csv(FUNDA_FILE, dtype={"gvkey": str})
funda["gvkey"] = funda["gvkey"].str.zfill(6)
msft = funda[funda["gvkey"] == GVKEY].set_index("fyear")

# Sanity checks: both years present, June year-ends
for year in [2022, 2023]:
    if year not in msft.index:
        raise ValueError("Missing fiscal year " + str(year))
    if int(msft.loc[year, "fyr"]) != 6:
        raise ValueError("Expected a June fiscal year-end for " + str(year))

sale_2022 = float(msft.loc[2022, "sale"])
sale_2023 = float(msft.loc[2023, "sale"])
growth_pct = (sale_2023 / sale_2022 - 1) * 100

gold = {
    "premise_true": bool(sale_2023 < sale_2022),
    "fy2022_revenue_usd_m": round(sale_2022, 1),
    "fy2023_revenue_usd_m": round(sale_2023, 1),
    "growth_pct": round(growth_pct, 2),
}

print(json.dumps(gold))
