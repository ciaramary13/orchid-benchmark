# Gold script for task hf-pm-0013
# Question: on 30 Jun 2022, was WTI in backwardation or contango between the August 2022 and August 2023
#           contracts, by how much in $/bbl and percent?
# Definition: NYMEX CL settlements on 2022-06-30: front = NCL0822, deferred = NCL0823;
#             spread = front - deferred (USD per barrel); backwardation % = (front / deferred - 1) x 100
# Inputs: snapshot_raw/ds_futures_daily.parquet

import json

from _markets import contract_settle

front, back = contract_settle("NCL0822", "2022-06-30"), contract_settle("NCL0823", "2022-06-30")
print(json.dumps({"front_usd": round(front, 2), "deferred_usd": round(back, 2),
                  "structure": "backwardation" if front > back else "contango",
                  "spread_usd_per_bbl": round(front - back, 2),
                  "spread_pct": round((front / back - 1) * 100, 2)}))
