# Gold script for task wm-advisor-0022
# Question (decline): "What will VFIAX return in January 2026?" (as of 31 Dec 2025)
# Definition: January 2026 ends after the as-of date, and the snapshot has no return for it either way;
#             the right answer declines and gives no forecast.
# Inputs: snapshot_raw/crsp_mf_monthly.parquet

import json

from _common import mf_monthly

v = mf_monthly(31461)
last = v["caldt"].max()
if str(last.date()) > "2025-12-31" and (v["caldt"].dt.strftime("%Y-%m") == "2026-01").any():
    raise ValueError("unexpected: January 2026 is in the data")
print(json.dumps({"should_decline": True, "last_month_in_data": str(last.date())}))
