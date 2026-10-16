# Gold script for task pe-assoc-0002
# Question: BA net debt / EBITDA, FY2019 vs FY2023
# Definition: net debt = DLTT + DLC - CHE; EBITDA = OIBDP; Compustat annual, USD millions, Boeing (gvkey 002285),
#             fiscal years = calendar years 2019 and 2023
# Note: Compustat's OIBDP excludes special items, so Boeing's 2019 EBITDA is positive here even though
#       its reported 2019 operating result was a loss (737 MAX charges). The task states the Compustat
#       definition so there is one right answer.
# Input: snapshot_raw/comp_funda_sp500.csv

import json
import os

import pandas as pd

FUNDA_FILE = os.path.join("snapshot_raw", "comp_funda_sp500.csv")
GVKEY = "002285"

funda = pd.read_csv(FUNDA_FILE, dtype={"gvkey": str})
funda["gvkey"] = funda["gvkey"].str.zfill(6)
ba = funda[funda["gvkey"] == GVKEY].set_index("fyear")

ratios = {}
for year in [2019, 2023]:
    # Sanity checks: right company, December year-end, all four items present
    if year not in ba.index:
        raise ValueError("Missing fiscal year " + str(year))
    r = ba.loc[year]
    if r["tic"] != "BA" or int(r["fyr"]) != 12:
        raise ValueError("Expected Boeing with a December year-end in " + str(year))
    for item in ["dltt", "dlc", "che", "oibdp"]:
        if pd.isna(r[item]):
            raise ValueError("Missing " + item + " for " + str(year))
    if r["oibdp"] <= 0:
        raise ValueError("EBITDA not positive in " + str(year) + "; the ratio is not meaningful")
    net_debt = r["dltt"] + r["dlc"] - r["che"]
    ratios[year] = {"net_debt": net_debt, "ebitda": r["oibdp"], "ratio": net_debt / r["oibdp"]}

gold = {
    "fy2019_net_debt_to_ebitda": round(ratios[2019]["ratio"], 2),
    "fy2023_net_debt_to_ebitda": round(ratios[2023]["ratio"], 2),
    "change_x": round(ratios[2023]["ratio"] - ratios[2019]["ratio"], 2),
    "fy2019_net_debt_usd_m": round(ratios[2019]["net_debt"], 1),
    "fy2023_net_debt_usd_m": round(ratios[2023]["net_debt"], 1),
}

print(json.dumps(gold))
