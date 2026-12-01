# Gold script for task wm-advisor-0011
# Question: VBTLX in 2022: calendar-year total return and maximum drawdown, from month-end data?
# Definition: monthly net-of-fee total returns (distributions reinvested), Jan-Dec 2022; index = 1 at end-2021;
#             drawdown = index / running peak - 1 (the end-2021 starting point counts as a peak); max drawdown = the lowest
# Inputs: snapshot_raw/crsp_mf_monthly.parquet

import json

from _common import compound, fund_returns

VBTLX = 31244
r = fund_returns(VBTLX, "2022-01", "2022-12")
level, peak, worst, trough = 1.0, 1.0, 0.0, None
for d, x in zip(r["caldt"], r["mret"]):
    level = level * (1 + x)
    peak = max(peak, level)
    if level / peak - 1 < worst:
        worst, trough = level / peak - 1, str(d.date())
print(json.dumps({"return_2022_pct": round(compound(r["mret"]) * 100, 2), "max_drawdown_pct": round(worst * 100, 2),
                  "trough_month_end": trough}))
