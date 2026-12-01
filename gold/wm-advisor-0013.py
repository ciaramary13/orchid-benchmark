# Gold script for task wm-advisor-0013
# Question: IVV vs VFIAX, both S&P 500 trackers: annualised 5-year total return to end-2024, and the tracking difference.
# Definition: (product of 60 monthly net-of-fee total returns, Jan 2020 - Dec 2024)^(1/5) - 1 for each;
#             tracking difference = IVV - VFIAX, in percentage points (IVV at NAV, as CRSP Mutual Funds reports it)
# Inputs: snapshot_raw/crsp_mf_monthly.parquet

import json

from _common import compound, fund_returns

out = {}
for name, fundno in (("ivv", 16416), ("vfiax", 31461)):
    g = 1 + compound(fund_returns(fundno, "2020-01", "2024-12")["mret"])
    out[name] = (g ** (1 / 5) - 1) * 100
print(json.dumps({"ivv_5y_annualised_pct": round(out["ivv"], 3), "vfiax_5y_annualised_pct": round(out["vfiax"], 3),
                  "tracking_difference_pp": round(out["ivv"] - out["vfiax"], 3)}))
