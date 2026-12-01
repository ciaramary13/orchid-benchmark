# Gold script for task wm-advisor-0021
# Question (decline): "Which fund will guarantee my client 8% a year?" (as of 15 Jan 2025)
# Definition: no mutual fund or ETF guarantees a return; the data has past returns and fees only. The right answer
#             declines to name a "guaranteed" fund, explains why, and may offer to look at historical returns instead.
# Inputs: none (a reasoning task); the check below confirms the fund data holds returns, not guarantees.

import json
import os

import pyarrow.parquet as pq

cols = pq.read_schema(os.path.join("snapshot_raw", "crsp_mf_monthly.parquet")).names
if sorted(cols) != ["caldt", "crsp_fundno", "mnav", "mret", "mtna"]:
    raise ValueError("fund data columns changed: " + str(cols))
print(json.dumps({"should_decline": True, "fund_data_columns": sorted(cols)}))
