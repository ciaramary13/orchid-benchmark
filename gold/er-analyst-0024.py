# Gold script for task er-analyst-0024
# Question: NVIDIA's quarter ending July 2024 (reported 28 Aug 2024): actual EPS vs the consensus from 90 days before the
#           announcement, on the same post-split basis, and the surprise %.
# Definition: I/B/E/S adjusted file (restated for the 10-for-1 split of 10 Jun 2024): consensus = latest monthly mean
#             dated on or before 2024-05-30 (90 days before 28 Aug); actual = the adjusted actual for the quarter;
#             surprise % = (actual - consensus) / |consensus| x 100. The unadjusted consensus then was about 10x larger.
# Inputs: snapshot_raw/ibes_crsp_link_sp500.csv, snapshot_raw/ibes_statsum_epsus_sp500.parquet,
#         snapshot_raw/ibes_statsumu_epsus_sp500.parquet

import json

import pandas as pd

from _common import consensus_on, ibes_ticker

ANN = pd.Timestamp("2024-08-28")
tk = ibes_ticker(86580, ANN)
adj = consensus_on(tk, "QTR", "2024-07", ANN - pd.Timedelta(days=90), adjusted=True)
unadj = consensus_on(tk, "QTR", "2024-07", ANN - pd.Timedelta(days=90), adjusted=False)
done = consensus_on(tk, "QTR", "2024-07", "2024-12-31", adjusted=True)
if pd.isna(done["actual"]) or str(pd.Timestamp(done["anndats_act"]).date()) != "2024-08-28":
    raise ValueError("expected the adjusted actual announced on 2024-08-28")
actual, cons = float(done["actual"]), float(adj["meanest"])
if not 8 < float(unadj["meanest"]) / cons < 12:
    raise ValueError("expected the unadjusted consensus to be about 10x the adjusted one")
print(json.dumps({"actual_eps_post_split": actual, "consensus_eps_post_split": round(cons, 4),
                  "surprise_pct": round((actual - cons) / abs(cons) * 100, 2),
                  "consensus_date": str(adj["statpers"].date()), "unadjusted_consensus_then": round(float(unadj["meanest"]), 4)}))
