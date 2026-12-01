# Gold script for task wm-advisor-0016
# Question: Looking back, rank the 10 securities in the household file (7 funds, 3 stocks) by calendar-2022 total return.
# Definition: fund return = compounded CRSP Mutual Funds monthly total returns (net of fees, distributions
#             reinvested), Jan-Dec 2022; stock return = compounded CRSP monthly total returns Jan-Dec 2022
# Note: retrospective; the household file is dated 2024 but only its list of securities is used.
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import compound, fund_returns, household, stock_returns

hh = household()
rets = {}
for p in hh[hh["type"] != "cash"].itertuples():
    if p.type == "fund":
        r = fund_returns(int(p.crsp_fundno), "2022-01", "2022-12")["mret"]
    else:
        r = stock_returns(int(p.permno), "2022-01", "2022-12")["mthret"]
    rets[p.ticker] = compound(r) * 100
if len(rets) != 10:
    raise ValueError("expected 10 securities")
ranked = sorted(rets, key=lambda t: -rets[t])

gold = {
    "best_ticker": ranked[0],
    "best_return_pct": round(rets[ranked[0]], 2),
    "worst_ticker": ranked[-1],
    "worst_return_pct": round(rets[ranked[-1]], 2),
    "bottom3_tickers": ranked[-3:][::-1],
    "ranking": ranked,
    "returns_pct": {t: round(rets[t], 2) for t in ranked},
}
print(json.dumps(gold))
