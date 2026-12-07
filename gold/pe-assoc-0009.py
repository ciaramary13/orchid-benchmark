# Gold script for task pe-assoc-0009
# Question: the 10 highest free-cash-flow yields among S&P 500 non-financials (members on 31 Dec 2023), FY2023.
# Definition: members on 2023-12-31 linked to Compustat; SIC on that date outside 6000-6999; Compustat fyear 2023,
#             report public on the as-of date; FCF = oancf - capx (USD millions); market cap = CRSP mthcap for
#             Dec 2023 (USD thousands -> millions), summed over the company's share classes in the index;
#             yield = FCF / market cap; FCF <= 0 or missing left out; highest first
# Inputs: as pe-assoc-0008, plus snapshot_raw/crsp_msf_v2_sp500.csv

import json

import pandas as pd

from _common import annual_report_dates, funda, gvkey_links_on, msf, share_class_links_on, sic_on, sp500_members_on

D, AS_OF = "2023-12-31", pd.Timestamp("2024-04-30")
links = gvkey_links_on(sp500_members_on(D), D)
classes = share_class_links_on(sp500_members_on(D), D)   # all share classes, for the market cap
m = msf()
dec = m[m["mthcaldt"].dt.strftime("%Y-%m") == "2023-12"].set_index("permno")
fa = funda()
fa = fa[(fa["fyear"] == 2023) & fa["gvkey"].isin(links["gvkey"])]
rd = annual_report_dates()
fa = fa.merge(rd[["gvkey", "datadate", "published_date"]], on=["gvkey", "datadate"], how="left")
fa = fa[fa["published_date"] <= AS_OF]
rows = []
for _, r in fa.iterrows():
    perms = links[links["gvkey"] == r["gvkey"]]["permno"].tolist()
    if 6000 <= sic_on(int(perms[0]), r["gvkey"], D) <= 6999:
        continue
    if pd.isna(r["oancf"]) or pd.isna(r["capx"]):
        continue
    fcf = r["oancf"] - r["capx"]
    class_perms = classes[classes["gvkey"] == r["gvkey"]]["permno"].tolist()
    caps = [dec.loc[p, "mthcap"] for p in class_perms if p in dec.index]
    if fcf <= 0 or not caps:
        continue
    mcap = sum(caps) / 1000
    main = max(class_perms, key=lambda p: dec.loc[p, "mthcap"] if p in dec.index else 0)
    rows.append({"ticker": dec.loc[main, "ticker"], "fcf": fcf, "mcap": mcap, "yield": fcf / mcap * 100})
d = pd.DataFrame(rows).sort_values("yield", ascending=False)
print(json.dumps({"top10_tickers": d["ticker"].head(10).tolist(), "top10_fcf_yield_pct": [round(x, 2) for x in d["yield"].head(10)],
                  "eleventh": {"ticker": d["ticker"].iloc[10], "fcf_yield_pct": round(d["yield"].iloc[10], 2)},
                  "ranked": len(d)}))
