# Gold script for task er-analyst-0008
# Question: As of 15 Aug 2024, MSFT's latest reported fiscal-year revenue
# Definition: the most recent Microsoft fiscal year whose results were public on 2024-08-15, using the
#             report-date rule (published_date = Compustat rdq of fiscal Q4; 90-day fallback); revenue = SALE
# Note: Microsoft announced FY2024 (year to 30 Jun 2024) on 30 Jul 2024. The old 90-day rule would not
#       release FY2024 until 28 Sep 2024 and would answer with FY2023, which is the trap.
# Inputs: snapshot_raw/report_dates_annual_sp500.csv, snapshot_raw/comp_funda_sp500.csv

import json
import os

import pandas as pd

DATES_FILE = os.path.join("snapshot_raw", "report_dates_annual_sp500.csv")
FUNDA_FILE = os.path.join("snapshot_raw", "comp_funda_sp500.csv")
GVKEY = "012141"
AS_OF = pd.Timestamp("2024-08-15")

dates = pd.read_csv(DATES_FILE, dtype={"gvkey": str}, parse_dates=["datadate", "rdq_q4", "lag90_date", "published_date"])
dates = dates[(dates["gvkey"] == GVKEY) & dates["fyear"].notna()]
public = dates[dates["published_date"] <= AS_OF].sort_values("datadate")
latest = public.iloc[-1]
fyear = int(latest["fyear"])

# Sanity checks: right company, report date used (not the fallback), and the old rule really differs
if latest["conm"] != "MICROSOFT CORP":
    raise ValueError("gvkey " + GVKEY + " is not Microsoft")
if latest["date_source"] != "rdq":
    raise ValueError("Expected the FY" + str(fyear) + " date to come from rdq")
if not latest["lag90_date"] > AS_OF:
    raise ValueError("The 90-day rule would also release FY" + str(fyear) + "; the task no longer tests report dates")

funda = pd.read_csv(FUNDA_FILE, dtype={"gvkey": str})
funda["gvkey"] = funda["gvkey"].str.zfill(6)
row = funda[(funda["gvkey"] == GVKEY) & (funda["fyear"] == fyear)]
if len(row) != 1:
    raise ValueError("Expected one annual row for FY" + str(fyear))
sale = float(row["sale"].iloc[0])

gold = {
    "fiscal_year": fyear,
    "revenue_usd_m": round(sale, 1),
}

print(json.dumps(gold))
