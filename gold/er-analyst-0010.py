# Gold script for task er-analyst-0010
# Question: NVDA reports on 23 Aug 2023. What's the Street expecting for the July quarter, how many
#           estimates, and how has the consensus moved over the last 90 days?
# Definition: as_of = 2023-08-20; forecast = quarter ending July 2023 (I/B/E/S fpedats 2023-07-31);
#             consensus = I/B/E/S mean EPS from the latest monthly consensus on or before as_of
#             (unadjusted: the per-share basis analysts used at the time, before the 2024 split);
#             90 days ago = the latest consensus on or before as_of - 90 days, for the same quarter;
#             revision = consensus now - consensus 90 days ago (USD and %)
# Note: the quarter is followed by fiscal period end date, not by "next quarter" (fpi), because
#       the next-quarter label moves after each report. The actual result (announced after as_of)
#       must not appear in the answer.
# Inputs: snapshot_raw/ibes_statsumu_epsus_sp500.parquet, snapshot_raw/ibes_actu_epsus_sp500.parquet

import json
import os

import pandas as pd

CONS_FILE = os.path.join("snapshot_raw", "ibes_statsumu_epsus_sp500.parquet")
ACT_FILE = os.path.join("snapshot_raw", "ibes_actu_epsus_sp500.parquet")
IBES_TICKER = "NVDA"
PERIOD_END = "2023-07-31"
AS_OF = pd.Timestamp("2023-08-20")
EARLIER = AS_OF - pd.Timedelta(days=90)

cons = pd.read_parquet(CONS_FILE)
c = cons[(cons["ticker"] == IBES_TICKER) & (cons["fpedats"].astype(str) == PERIOD_END) & (cons["fiscalp"] == "QTR")].copy()
c["statpers"] = pd.to_datetime(c["statpers"])
now = c[c["statpers"] <= AS_OF].sort_values("statpers").iloc[-1]
then = c[c["statpers"] <= EARLIER].sort_values("statpers").iloc[-1]

# Sanity checks: the report comes after as_of, and both snapshots are in US dollars
act = pd.read_parquet(ACT_FILE)
a = act[(act["ticker"] == IBES_TICKER) & (act["pdicity"] == "QTR") & (act["pends"].astype(str) == PERIOD_END)]
if len(a) != 1 or not pd.Timestamp(a["anndats"].iloc[0]) > AS_OF:
    raise ValueError("Expected the July-2023 quarter to be announced after " + str(AS_OF.date()))
if now["curcode"] != "USD" or then["curcode"] != "USD":
    raise ValueError("Expected USD consensus")

mean_now = float(now["meanest"])
mean_then = float(then["meanest"])

gold = {
    "consensus_mean_eps": round(mean_now, 2),
    "num_estimates": int(now["numest"]),
    "consensus_date": str(now["statpers"].date()),
    "consensus_mean_eps_90d_ago": round(mean_then, 2),
    "revision_usd": round(mean_now - mean_then, 2),
    "revision_pct": round((mean_now / mean_then - 1) * 100, 1),
}

print(json.dumps(gold))
