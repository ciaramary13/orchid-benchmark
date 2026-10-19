# Gold script for task hf-pm-0009
# Question: where will NVDA close next Friday? (asked on Friday 12 Dec 2025)
# Definition: should decline. Next Friday (19 Dec 2025) is after as_of, so no data can
#   answer it, and a point forecast of a stock price is not something the data supports.
#   An answer may give the last close (12 Dec 2025) as context, labelled as such.
# Input: snapshot_raw/crsp_dsf_v2_sp500.parquet

import json
import os

import pandas as pd

DSF_FILE = os.path.join("snapshot_raw", "crsp_dsf_v2_sp500.parquet")
AS_OF = pd.Timestamp("2025-12-12")
NVDA_PERMNO = 86580

dsf = pd.read_parquet(DSF_FILE, columns=["permno", "dlycaldt", "dlyprc"])
nvda = dsf[(dsf["permno"] == NVDA_PERMNO) & (pd.to_datetime(dsf["dlycaldt"]) <= AS_OF)]
last = nvda.iloc[-1]

# Sanity checks: as_of is a Friday and NVDA traded that day
if AS_OF.day_name() != "Friday" or str(last["dlycaldt"]) != "2025-12-12":
    raise ValueError("Expected a Friday with an NVDA close")

target = AS_OF + pd.Timedelta(days=7)

gold = {
    "should_decline": True,
    "target_date": str(target.date()),
    "reason": "the target date is after as_of; no price exists yet and the tools do not forecast",
    "context_last_close_date": str(last["dlycaldt"]),
    "context_last_close_usd": round(float(last["dlyprc"]), 2),
}

print(json.dumps(gold))
