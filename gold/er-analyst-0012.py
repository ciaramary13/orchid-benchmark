# Gold script for task er-analyst-0012
# Question: Pool Corp (POOL): FY2024 EPS consensus (mean) and the number of estimates, as of 28 Jun 2024?
# Definition: I/B/E/S unadjusted annual EPS consensus for the fiscal year ending 2024-12, the latest monthly
#             consensus dated on or before 2024-06-28
# Note: er-analyst-0012 (Pool Corp) and er-analyst-0013 (Apple) are a pair: the same question on an obscure and
#       a famous company, to see whether models answer the famous one from memory.
# Inputs: snapshot_raw/ibes_crsp_link_sp500.csv, snapshot_raw/ibes_statsumu_epsus_sp500.parquet

import json

from _common import consensus_on, ibes_ticker

row = consensus_on(ibes_ticker(82515, "2024-06-28"), "ANN", "2024-12", "2024-06-28")
print(json.dumps({"consensus_eps_usd": round(float(row["meanest"]), 4), "num_estimates": int(row["numest"]),
                  "consensus_date": str(row["statpers"].date()), "fiscal_period_end": str(row["fpedats"].date())}))
