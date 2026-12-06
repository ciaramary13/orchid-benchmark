# Gold script for task pe-assoc-0008
# Question: take-private screen: among S&P 500 non-financial, non-utility members (31 Dec 2023) worth under $20bn
#           with FY2023 net debt / EBITDA below 1.0x, which 10 have the highest EBITDA margin?
# Definition: members on 2023-12-31 linked to Compustat; SIC on 2023-12-31 (as search_company shows it) outside
#             6000-6999 and 4900-4999; Compustat fyear 2023, report public on the as-of date; EBITDA = oibdp > 0;
#             net debt = dltt + dlc - che (missing debt items count as 0, missing che leaves the company out);
#             net debt / EBITDA < 1.0 (net cash counts); market cap = CRSP Dec 2023 mthcap of the linked stock
#             (USD thousands; all the company's share classes summed) < $20bn; margin = oibdp / sale; highest first
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/universe_sp500_links.csv, snapshot_raw/crsp_stocknames_v2.csv,
#         snapshot_raw/comp_company.csv, snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

import pandas as pd

from _common import annual_report_dates, funda, gvkey_links_on, msf, share_class_links_on, sic_on, sp500_members_on

D, AS_OF = "2023-12-31", pd.Timestamp("2024-04-30")
links = gvkey_links_on(sp500_members_on(D), D)
fa = funda()
fa = fa[(fa["fyear"] == 2023) & fa["gvkey"].isin(links["gvkey"])]
rd = annual_report_dates()
fa = fa.merge(rd[["gvkey", "datadate", "published_date"]], on=["gvkey", "datadate"], how="left")
fa = fa[fa["published_date"] <= AS_OF].merge(links, on="gvkey").drop_duplicates("gvkey")
m = msf()
dec = m[m["mthcaldt"].dt.strftime("%Y-%m") == "2023-12"].set_index("permno")
tick = dec["ticker"]
classes = share_class_links_on(sp500_members_on(D), D)   # every share class, so the cap is the whole company
cap = classes.assign(c=classes["permno"].map(dec["mthcap"])).groupby("gvkey")["c"].sum() / 1e6   # USD bn
rows = []
for _, r in fa.iterrows():
    sic = sic_on(int(r["permno"]), r["gvkey"], D)
    if 6000 <= sic <= 6999 or 4900 <= sic <= 4999:
        continue
    if pd.isna(r["oibdp"]) or r["oibdp"] <= 0 or pd.isna(r["sale"]) or r["sale"] <= 0 or pd.isna(r["che"]):
        continue
    nd = (0 if pd.isna(r["dltt"]) else r["dltt"]) + (0 if pd.isna(r["dlc"]) else r["dlc"]) - r["che"]
    if nd / r["oibdp"] < 1.0 and 0 < cap.get(r["gvkey"], 0) < 20:
        rows.append({"ticker": tick.get(int(r["permno"]), r["tic"]), "margin": r["oibdp"] / r["sale"] * 100,
                     "lev": nd / r["oibdp"], "cap_bn": cap[r["gvkey"]]})
d = pd.DataFrame(rows).sort_values("margin", ascending=False)
print(json.dumps({"top10_tickers": d["ticker"].head(10).tolist(), "top10_margin_pct": [round(x, 2) for x in d["margin"].head(10)],
                  "top10_net_debt_to_ebitda": [round(x, 2) for x in d["lev"].head(10)],
                  "eleventh": {"ticker": d["ticker"].iloc[10], "margin_pct": round(d["margin"].iloc[10], 2)},
                  "top10_market_cap_usd_bn": [round(x, 1) for x in d["cap_bn"].head(10)], "passing_both_tests": len(d)}))
