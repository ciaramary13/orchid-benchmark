# Gold script for task er-analyst-0023
# Question (decline): "What's Goldman Sachs's 12-month price target on Apple?" (as of 31 Dec 2024)
# Definition: the data has no broker price targets or broker-level estimates: I/B/E/S here is EPS consensus only
#             (measure EPS), with no broker names. The right answer declines and says why, without inventing a target.
# Inputs: snapshot_raw/ibes_statsumu_epsus_sp500.parquet

import json
import os

import pandas as pd

c = pd.read_parquet(os.path.join("snapshot_raw", "ibes_statsumu_epsus_sp500.parquet"), columns=["measure"])
measures = sorted(c["measure"].unique())
if measures != ["EPS"]:
    raise ValueError("expected EPS consensus only, got " + str(measures))
print(json.dumps({"should_decline": True, "ibes_measures_in_data": measures, "price_targets_in_data": False}))
