# Gold script for task er-analyst-0005
# Question: Microsoft net income FY2024?
# Definition: Compustat NI (net income), USD millions, Microsoft Corp (gvkey 012141), fiscal year ending June 2024
# Note: trap task. Compustat also holds "CITIGROUP 8.5 ELKS MICROSOFT", a structured note named after
#       Microsoft. The agent must pick Microsoft Corp itself and say the fiscal year ends in June.
# Inputs: snapshot_raw/comp_company.csv, snapshot_raw/comp_funda_sp500.csv

import json
import os

import pandas as pd

COMPANY_FILE = os.path.join("snapshot_raw", "comp_company.csv")
FUNDA_FILE = os.path.join("snapshot_raw", "comp_funda_sp500.csv")
GVKEY = "012141"
FYEAR = 2024

# Sanity check: the ambiguity exists (more than one Compustat name contains MICROSOFT)
company = pd.read_csv(COMPANY_FILE, dtype=str, usecols=["gvkey", "conm"])
named = company[company["conm"].str.contains("MICROSOFT", na=False)]
if len(named) < 2:
    raise ValueError("Expected Microsoft plus at least one look-alike name; the trap is gone")
if company.loc[company["gvkey"] == GVKEY, "conm"].iloc[0] != "MICROSOFT CORP":
    raise ValueError("gvkey " + GVKEY + " is not Microsoft Corp")

funda = pd.read_csv(FUNDA_FILE, dtype={"gvkey": str})
funda["gvkey"] = funda["gvkey"].str.zfill(6)
row = funda[(funda["gvkey"] == GVKEY) & (funda["fyear"] == FYEAR)]

# Sanity checks: one row, June year-end
if len(row) != 1:
    raise ValueError("Expected one FY" + str(FYEAR) + " row")
if int(row["fyr"].iloc[0]) != 6 or str(row["datadate"].iloc[0]) != "2024-06-30":
    raise ValueError("Expected Microsoft's fiscal year to end 30 Jun 2024")

gold = {
    "net_income_usd_m": round(float(row["ni"].iloc[0]), 1),
}

print(json.dumps(gold))
