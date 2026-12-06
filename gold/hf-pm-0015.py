# Gold script for task hf-pm-0015
# Question: on 31 Dec 2024, which three commodity futures series were most backwardated (front over second
#           contract), and by how much was the most backwardated one?
# Definition: the 27 commodity series (all but the 7 government bond series); front and second = the two
#             contracts with the nearest last trade dates after 2024-12-31 that settled that day;
#             backwardation % = (front / second - 1) x 100; rank highest first
# Inputs: snapshot_raw/ds_futures_daily.parquet, snapshot_raw/ds_futures_terms.csv

import json

import pandas as pd

from _markets import futures, futures_terms

D = pd.Timestamp("2024-12-31")
cat = futures_terms().drop_duplicates("id").set_index("id")["futures_category"]
f = futures()
day = f[(f["date_"] == D) & (f["lasttrddate"] > D) & f["settlement"].notna()].sort_values(["root", "lasttrddate"])
rows = []
for root, g in day.groupby("root"):
    if cat[root] == "Bond":
        continue
    a, b = g.iloc[0], g.iloc[1]
    rows.append({"root": root, "symbol": a["exchtickersymb"], "front": a["dsmnem"], "second": b["dsmnem"],
                 "pct": (a["settlement"] / b["settlement"] - 1) * 100})
r = pd.DataFrame(rows).sort_values("pct", ascending=False)
if len(r) != 27:
    raise ValueError(f"expected 27 commodity series, got {len(r)}")
if r["pct"].iloc[2] - r["pct"].iloc[3] < 1:
    raise ValueError("third and fourth too close to rank")
print(json.dumps({"top3_symbols": r["symbol"].head(3).tolist(), "top3_roots": r["root"].head(3).tolist(),
                  "top3_pct": [round(x, 2) for x in r["pct"].head(3)],
                  "top_contracts": [r["front"].iloc[0], r["second"].iloc[0]],
                  "fourth": {"symbol": r["symbol"].iloc[3], "pct": round(r["pct"].iloc[3], 2)},
                  "n_backwardated": int((r["pct"] > 0).sum())}))
