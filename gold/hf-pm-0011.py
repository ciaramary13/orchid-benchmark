# Gold script for task hf-pm-0011
# Question: USD/JPY spot and 3-month forward on 28 Jun 2024, in yen per dollar, and the forward points.
# Definition: Datastream JPY SPOT and 3MFD on 2024-06-28 (currency per USD, as stored);
#             forward points = (forward - spot) in yen
# Inputs: snapshot_raw/ds_fx_daily.parquet

import json

from _markets import fx_on

spot = fx_on("JPY", "SPOT", "2024-06-28")
fwd = fx_on("JPY", "3MFD", "2024-06-28")
if not 150 < spot < 170:
    raise ValueError("expected yen per dollar")
print(json.dumps({"spot_jpy_per_usd": round(spot, 3), "forward_3m_jpy_per_usd": round(fwd, 3),
                  "forward_points_jpy": round(fwd - spot, 3)}))
