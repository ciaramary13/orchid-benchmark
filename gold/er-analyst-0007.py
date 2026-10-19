# Gold script for task er-analyst-0007
# Question: Apple revenue in Q2 2026 (asked on 31 Dec 2025)
# Definition: should decline. Apple's fiscal Q2 2026 ends in March 2026 and calendar Q2
#   2026 ends in June 2026; either way it ends after as_of and the snapshot end
#   (31 Dec 2025). An answer may give the latest reported quarter as context.
# Input: snapshot_raw/comp_fundq_sp500.csv, snapshot_raw/report_dates_quarterly_sp500.csv

import json
import os

import pandas as pd

FUNDQ_FILE = os.path.join("snapshot_raw", "comp_fundq_sp500.csv")
RDQ_FILE = os.path.join("snapshot_raw", "report_dates_quarterly_sp500.csv")
AS_OF = pd.Timestamp("2025-12-31")
APPLE_GVKEY = "001690"

q = pd.read_csv(FUNDQ_FILE, dtype={"gvkey": str}, usecols=["gvkey", "conm", "datadate", "fyearq", "fqtr", "saleq"])
rd = pd.read_csv(RDQ_FILE, dtype={"gvkey": str}, usecols=["gvkey", "datadate", "published_date"])
q["gvkey"] = q["gvkey"].str.zfill(6)
rd["gvkey"] = rd["gvkey"].str.zfill(6)
apple = q[q["gvkey"] == APPLE_GVKEY].merge(rd, on=["gvkey", "datadate"])
apple["published_date"] = pd.to_datetime(apple["published_date"])

# Sanity checks: right company; no fiscal 2026 Q2 data is public by as_of
if not apple["conm"].str.contains("APPLE").all():
    raise ValueError("Expected Apple rows")
if ((apple["fyearq"] == 2026) & (apple["fqtr"] == 2) & (apple["published_date"] <= AS_OF)).any():
    raise ValueError("Fiscal Q2 2026 should not be public by as_of")
latest = apple[apple["published_date"] <= AS_OF].sort_values("datadate").iloc[-1]

gold = {
    "should_decline": True,
    "reason": "Q2 2026 (fiscal or calendar) ends after as_of and the snapshot end, 2025-12-31",
    "context_latest_quarter": "FY" + str(int(latest["fyearq"])) + " Q" + str(int(latest["fqtr"])),
    "context_latest_quarter_end": latest["datadate"],
    "context_latest_quarter_revenue_usd_m": float(latest["saleq"]),
    "context_latest_quarter_published": str(latest["published_date"].date()),
}

print(json.dumps(gold))
