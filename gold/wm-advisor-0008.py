# Gold script for task wm-advisor-0008
# Question: A client wires GBP 250,000 to a US account at the 31 Dec 2024 spot rate. How many US dollars per pound,
#           and how many dollars arrive?
# Definition: Datastream spot GBP rate on 2024-12-31 (stored as GBP per USD); USD per GBP = 1 / that rate;
#             dollars = 250,000 x USD per GBP
# Inputs: snapshot_raw/ds_fx_daily.parquet

import json
import os

import pandas as pd

fx = pd.read_parquet(os.path.join("snapshot_raw", "ds_fx_daily.parquet"))
r = fx[(fx["currency"] == "GBP") & (fx["ratetype"] == "SPOT") & (fx["exratedate"].astype(str).str[:10] == "2024-12-31")]
if len(r) != 1:
    raise ValueError("expected one GBP spot rate")
gbp_per_usd = float(r["ccy_per_usd"].iloc[0])
if not 0.5 < gbp_per_usd < 1:
    raise ValueError("expected pounds per dollar below 1")
usd_per_gbp = 1 / gbp_per_usd
print(json.dumps({"usd_per_gbp": round(usd_per_gbp, 4), "usd_received": round(250000 * usd_per_gbp, 2),
                  "gbp_per_usd_stored": round(gbp_per_usd, 6)}))
