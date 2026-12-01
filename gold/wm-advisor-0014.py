# Gold script for task wm-advisor-0014
# Question: For a low-volatility sleeve: the 10 S&P 500 members (on 31 Dec 2024) with the lowest volatility of
#           monthly total returns over the last 36 months.
# Definition: members on 2024-12-31 (historical membership file, by permno); 36 CRSP monthly total returns
#             Jan 2022 - Dec 2024, all present (stocks with fewer are left out); volatility = sample standard
#             deviation (n-1) x sqrt(12), in percent; lowest 10, lowest first
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/crsp_msf_v2_sp500.csv

import json
import math

from _common import msf, sp500_members_on

members = sp500_members_on("2024-12-31")
m = msf()
w = m[m["permno"].isin(members) & (m["mthcaldt"] >= "2022-01-01") & (m["mthcaldt"] <= "2024-12-31")]
vol, short, ticker = {}, [], {}
for p, g in w.groupby("permno"):
    r = g["mthret"].dropna()
    if len(r) != 36:
        short.append(int(p))
        continue
    vol[int(p)] = float(r.std(ddof=1)) * math.sqrt(12) * 100
    ticker[int(p)] = g.sort_values("mthcaldt")["ticker"].iloc[-1]
if not 480 <= len(members) <= 510:
    raise ValueError("expected about 500 members")
low = sorted(vol, key=lambda p: vol[p])[:10]
print(json.dumps({"lowest10_tickers": [ticker[p] for p in low],
                  "lowest10_vol_pct": [round(vol[p], 2) for p in low],
                  "eleventh": {"ticker": ticker[sorted(vol, key=lambda p: vol[p])[10]],
                               "vol_pct": round(sorted(vol.values())[10], 2)},
                  "members": len(members), "left_out_short_history": len(short)}))
