# Gold script for task hf-quant-0004
# Question: Top 10 S&P 500 stocks by 12-1 momentum as of 31 Dec 2019
# Definition: universe = S&P 500 members on 2019-12-31 (universe_sp500_spells.csv), one entry per stock (permno);
#             12-1 momentum = compounded CRSP monthly total return Jan-Nov 2019 (11 months; Dec 2019 skipped);
#             stocks missing any of the 11 returns are excluded; rank highest first
# Note: membership must be taken on the date (no later additions, no survivorship), and no data after
#       the formation date may be used. Both Alphabet share classes are members and count separately.
# Inputs: snapshot_raw/universe_sp500_spells.csv, snapshot_raw/crsp_msf_v2_sp500.csv

import json
import os

import pandas as pd

SPELLS_FILE = os.path.join("snapshot_raw", "universe_sp500_spells.csv")
MSF_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
DATE = "2019-12-31"
FIRST_MONTH = "2019-01-01"
LAST_MONTH = "2019-11-30"

spells = pd.read_csv(SPELLS_FILE, dtype=str)
members = spells[(spells["mbrstartdt"] <= DATE) & (spells["mbrenddt"].fillna("9999-12-31") >= DATE)]
member_permnos = set(members["permno"].astype(int))

# Sanity check: the index had about 500 securities
if not 495 <= len(member_permnos) <= 510:
    raise ValueError("Expected about 500 members on " + DATE + ", got " + str(len(member_permnos)))

msf = pd.read_csv(MSF_FILE, usecols=["permno", "mthcaldt", "ticker", "mthret"])
window = msf[msf["permno"].isin(member_permnos) & (msf["mthcaldt"] >= FIRST_MONTH) & (msf["mthcaldt"] <= LAST_MONTH)]

scores = []
for permno, g in window.groupby("permno"):
    if len(g) != 11 or g["mthret"].isna().any():
        continue
    growth = 1.0
    for r in g.sort_values("mthcaldt")["mthret"]:
        growth = growth * (1 + r)
    ticker = g.sort_values("mthcaldt")["ticker"].iloc[-1]
    scores.append((growth - 1, int(permno), ticker))

# Highest momentum first; permno breaks exact ties so the order is fixed
scores.sort(key=lambda s: (-s[0], s[1]))
top = scores[:10]

gold = {
    "top10_tickers": [t for _, _, t in top],
    "top10_permnos": [p for _, p, _ in top],
    "momentum_pct": [round(m * 100, 2) for m, _, _ in top],
    "n_ranked": len(scores),
}

print(json.dumps(gold))
