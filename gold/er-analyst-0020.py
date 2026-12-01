# Gold script for task er-analyst-0020
# Question: Teradyne (TER) reports Q3 2024 on 23 Oct after the close. Preview as of 21 Oct 2024: current quarterly EPS
#           consensus and number of estimates, the consensus 90 days earlier, last year's Q3 actual, implied growth.
# Definition: I/B/E/S unadjusted quarterly consensus for the quarter ending 2024-09: current = latest monthly consensus
#             on or before 2024-10-21; 90 days earlier = latest consensus dated before 2024-07-23 (as the tool's
#             lookback_days=90); year-ago actual = actual EPS for the quarter ending 2023-09;
#             implied growth = current consensus / year-ago actual - 1
# Note: the actual Q3 2024 EPS (0.90) was announced on 23 Oct and must not appear in the answer.
# Inputs: snapshot_raw/ibes_crsp_link_sp500.csv, snapshot_raw/ibes_statsumu_epsus_sp500.parquet,
#         snapshot_raw/ibes_actu_epsus_sp500.parquet

import json

import pandas as pd

from _common import consensus_on, ibes_actual, ibes_ticker

AS_OF = pd.Timestamp("2024-10-21")
tk = ibes_ticker(51369, AS_OF)
now = consensus_on(tk, "QTR", "2024-09", AS_OF)
then = consensus_on(tk, "QTR", "2024-09", AS_OF - pd.Timedelta(days=90) - pd.Timedelta(days=1))
year_ago = ibes_actual(tk, "QTR", "2023-09")
this_q = ibes_actual(tk, "QTR", "2024-09")
if pd.Timestamp(this_q["anndats"]) <= AS_OF:
    raise ValueError("the Q3 2024 result should come after the as-of date")
cur, old, ya = float(now["meanest"]), float(then["meanest"]), float(year_ago["value"])
print(json.dumps({"consensus_eps": round(cur, 4), "num_estimates": int(now["numest"]),
                  "consensus_90d_ago_eps": round(old, 4), "revision_pct": round((cur / old - 1) * 100, 2),
                  "year_ago_actual_eps": ya, "implied_growth_pct": round((cur / ya - 1) * 100, 2),
                  "consensus_date": str(now["statpers"].date()), "consensus_90d_date": str(then["statpers"].date()),
                  "actual_not_to_use": float(this_q["value"])}))
