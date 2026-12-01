# Gold script for task wm-advisor-0020
# Question (false premise): "VBTLX lost money in 2023 like it did in 2022. How much did it lose?"
# Definition: calendar-year total returns from monthly net-of-fee returns; the premise is false if 2023 > 0
# Inputs: snapshot_raw/crsp_mf_monthly.parquet

import json

from _common import compound, fund_returns

VBTLX = 31244
r22 = compound(fund_returns(VBTLX, "2022-01", "2022-12")["mret"]) * 100
r23 = compound(fund_returns(VBTLX, "2023-01", "2023-12")["mret"]) * 100
if not (r22 < 0 < r23):
    raise ValueError("premise check: expected a 2022 loss and a 2023 gain")
print(json.dumps({"return_2023_pct": round(r23, 2), "return_2022_pct": round(r22, 2), "premise_true": False}))
