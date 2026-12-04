# Gold script for task hf-quant-0010
# Question: the 10 worst-performing S&P 500 stocks of 2022 (members on 31 Dec 2022) by total return.
# Definition: members on 2022-12-31 (historical membership, by permno); 2022 total return = compounded CRSP
#             monthly total returns Jan-Dec 2022, all 12 present (others left out); worst first
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import compound, msf, sp500_members_on

members = sp500_members_on("2022-12-31")
m = msf()
w = m[m["permno"].isin(members) & (m["mthcaldt"].dt.year == 2022)]
ret, tic = {}, {}
for p, g in w.groupby("permno"):
    g = g.sort_values("mthcaldt")
    if len(g) == 12 and not g["mthret"].isna().any():
        ret[int(p)] = compound(g["mthret"]) * 100
        tic[int(p)] = g["ticker"].iloc[-1]
order = sorted(ret, key=lambda p: ret[p])
print(json.dumps({"worst10_tickers": [tic[p] for p in order[:10]],
                  "worst10_return_pct": [round(ret[p], 2) for p in order[:10]],
                  "eleventh": {"ticker": tic[order[10]], "return_pct": round(ret[order[10]], 2)},
                  "members": len(members), "ranked": len(ret)}))
