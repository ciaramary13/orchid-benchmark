# Gold script for task hf-quant-0007
# Question: NVIDIA's Fama-French three-factor loadings and annualised alpha, monthly data Jan 2019 - Dec 2023.
# Definition: OLS of NVDA's monthly excess return (CRSP mthret - RF) on Mkt-RF, SMB and HML with an intercept,
#             60 months; alpha annualised = monthly intercept x 12 (percent)
# Inputs: snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/ff3_monthly.zip

import json

from _common import permno_for_ticker, stock_returns
from _markets import ff_monthly, ols

p = permno_for_ticker("NVDA", "2023-12")
r = stock_returns(p, "2019-01", "2023-12")
ff = ff_monthly().loc["2019-01":"2023-12"]
if len(ff) != 60:
    raise ValueError("expected 60 factor months")
y = r["mthret"].to_numpy() - ff["rf"].to_numpy()
a, b = ols(y, ff[["mkt_rf", "smb", "hml"]].to_numpy())
print(json.dumps({"alpha_annualised_pct": round(a * 12 * 100, 2), "beta_mkt": round(b[0], 3),
                  "beta_smb": round(b[1], 3), "beta_hml": round(b[2], 3)}))
