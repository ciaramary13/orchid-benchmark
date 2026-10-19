# Gold script for task hf-pm-0008
# Question: what 10-year yield did the Australian 10-year bond future imply on 31 Dec 2025?
# Definition: ASX 10-year Treasury bond futures (XT) are quoted as 100 minus the yield, so
#   implied yield (percent) = 100 - settlement. Contract: March 2026 (AGB0326), the
#   front contract on 31 Dec 2025.
# Note: the trap is treating 95.205 as a bond price (which would imply a yield near 6%+).
#   The June 2026 row shows the same price with zero volume and open interest.
# Input: snapshot_raw/ds_futures_daily.parquet

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "ds_futures_daily.parquet")
DATE = "2025-12-31"

fu = pd.read_parquet(SNAPSHOT_FILE, columns=["root", "exchtickersymb", "dsmnem", "isocurrcode",
                                             "lasttrddate", "date_", "settlement", "openinterest"])
rows = fu[(fu["root"] == "XM") & (fu["date_"] == DATE)].sort_values("lasttrddate")

# Sanity checks: the ASX XT series, the front contract is March 2026 and is the liquid one
if set(rows["exchtickersymb"]) != {"XT"} or set(rows["isocurrcode"]) != {"AUD"}:
    raise ValueError("Expected the ASX XT series in AUD")
front = rows.iloc[0]
if front["dsmnem"] != "AGB0326" or not float(front["openinterest"]) > 0:
    raise ValueError("Expected AGB0326 as the front contract with open interest")
settlement = float(front["settlement"])
if not 90 < settlement < 100:
    raise ValueError("Expected a 100-minus-yield quote, got " + str(settlement))

gold = {
    "contract": "AGB0326",
    "settlement": round(settlement, 3),
    "implied_yield_pct": round(100 - settlement, 3),
}

print(json.dumps(gold))
