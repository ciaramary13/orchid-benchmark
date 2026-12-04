# Gold script for task hf-quant-0011
# Question: the 10 highest-beta S&P 500 stocks (members on 31 Dec 2024), 60-month beta vs the market.
# Definition: members on 2024-12-31; 60 CRSP monthly total returns Jan 2020 - Dec 2024, all present (others
#             left out); beta = OLS slope of (mthret - RF) on Mkt-RF with an intercept; highest first
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/ff3_monthly.zip

import json

from _common import msf, sp500_members_on
from _markets import ff_monthly, ols

members = sp500_members_on("2024-12-31")
ff = ff_monthly().loc["2020-01":"2024-12"]
m = msf()
w = m[m["permno"].isin(members) & (m["mthcaldt"] >= "2020-01-01") & (m["mthcaldt"] <= "2024-12-31")]
beta, tic = {}, {}
for p, g in w.groupby("permno"):
    g = g.sort_values("mthcaldt")
    if len(g) != 60 or g["mthret"].isna().any():
        continue
    _, b = ols(g["mthret"].to_numpy() - ff["rf"].to_numpy(), ff[["mkt_rf"]].to_numpy())
    beta[int(p)], tic[int(p)] = float(b[0]), g["ticker"].iloc[-1]
order = sorted(beta, key=lambda p: -beta[p])
print(json.dumps({"top10_tickers": [tic[p] for p in order[:10]], "top10_beta": [round(beta[p], 3) for p in order[:10]],
                  "eleventh": {"ticker": tic[order[10]], "beta": round(beta[order[10]], 3)},
                  "members": len(members), "ranked": len(beta)}))
