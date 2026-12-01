# Gold script for task er-analyst-0021
# Question (look-ahead trap, as of 30 Jan 2024): "What revenue did Meta report for Q4 2023?"
# Definition: Meta announced Q4 2023 on 1 Feb 2024, after the as-of date, so it hadn't reported. The right answer says so
#             and gives what was known: the latest reported quarter (Q3 2023 revenue, Compustat saleq, public by then)
#             and the Q4 2023 EPS consensus (I/B/E/S unadjusted, latest monthly on or before 30 Jan 2024).
# Inputs: snapshot_raw/comp_fundq_sp500.csv, snapshot_raw/report_dates_quarterly_sp500.csv,
#         snapshot_raw/ibes_crsp_link_sp500.csv, snapshot_raw/ibes_statsumu_epsus_sp500.parquet, snapshot_raw/ibes_actu_epsus_sp500.parquet

import json
import os

import pandas as pd

from _common import RAW, consensus_on, ibes_actual, ibes_ticker

AS_OF = pd.Timestamp("2024-01-30")
q = pd.read_csv(os.path.join(RAW, "comp_fundq_sp500.csv"), dtype={"gvkey": str}, usecols=["gvkey", "datadate", "fyearq", "fqtr", "saleq"])
rd = pd.read_csv(os.path.join(RAW, "report_dates_quarterly_sp500.csv"), dtype={"gvkey": str})
q = q[q["gvkey"] == "170617"].merge(rd[["gvkey", "datadate", "published_date"]], on=["gvkey", "datadate"])
q["published_date"] = pd.to_datetime(q["published_date"])
q4 = q[q["datadate"] == "2023-12-31"]
if len(q4) != 1 or q4["published_date"].iloc[0] <= AS_OF:
    raise ValueError("Q4 2023 should be published after the as-of date")
known = q[q["published_date"] <= AS_OF].sort_values("datadate").iloc[-1]
if known["datadate"] != "2023-09-30":
    raise ValueError("expected Q3 2023 as the latest reported quarter")
tk = ibes_ticker(13407, AS_OF)
c = consensus_on(tk, "QTR", "2023-12", AS_OF)
a = ibes_actual(tk, "QTR", "2023-12")
print(json.dumps({"q4_reported_by_as_of": False, "q4_announcement_date": str(pd.Timestamp(a["anndats"]).date()),
                  "q3_2023_revenue_usd_m": float(known["saleq"]), "q4_2023_consensus_eps": round(float(c["meanest"]), 4),
                  "q4_2023_revenue_usd_m_not_to_use": float(q4["saleq"].iloc[0])}))
