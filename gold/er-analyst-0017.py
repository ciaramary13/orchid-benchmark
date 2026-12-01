# Gold script for task er-analyst-0017
# Question: The 10 S&P 500 non-financials (members on 31 Dec 2023) with the fastest FY2023 revenue growth, using reports
#           public by 30 Apr 2024.
# Definition: members on 2023-12-31 (historical membership, by permno), linked to Compustat on that date;
#             financials = SIC code 6000-6999 as the data shows it on the as-of date (CRSP name history, else Compustat;
#             the rule search_company uses), left out (bank 'sales' include interest income);
#             growth = sale FY2023 / sale FY2022 - 1 (Compustat fiscal years), both reports public on 2024-04-30;
#             companies without both years, or with FY2022 sales <= 0, are left out; highest 10, highest first
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/universe_sp500_links.csv, snapshot_raw/comp_funda_sp500.csv,
#         snapshot_raw/report_dates_annual_sp500.csv

import json

import pandas as pd

from _common import annual_report_dates, funda, gvkey_links_on, sic_on, sp500_members_on

ON, AS_OF = "2023-12-31", pd.Timestamp("2024-04-30")
members = sp500_members_on(ON)
links = gvkey_links_on(members, ON)
fin = {p for p, g in zip(links["permno"], links["gvkey"]) if 6000 <= sic_on(p, g, AS_OF) <= 6999}
gv = links[~links["permno"].isin(fin)]
fa = funda()
rd = annual_report_dates()[["gvkey", "datadate", "published_date"]]
fa = fa[fa["gvkey"].isin(gv["gvkey"]) & fa["fyear"].isin([2022, 2023])].merge(rd, on=["gvkey", "datadate"], how="left")
fa = fa[fa["published_date"] <= AS_OF].drop_duplicates(["gvkey", "fyear"])
w = fa.pivot(index="gvkey", columns="fyear", values="sale").dropna()
w = w[w[2022] > 0]
w["growth"] = (w[2023] / w[2022] - 1) * 100
tic = fa[fa["fyear"] == 2023].set_index("gvkey")["tic"]
w = w.sort_values("growth", ascending=False)
top = w.head(10)
print(json.dumps({"top10_tickers": [tic[g] for g in top.index], "top10_growth_pct": [round(x, 2) for x in top["growth"]],
                  "eleventh": {"ticker": tic[w.index[10]], "growth_pct": round(float(w["growth"].iloc[10]), 2)},
                  "companies_ranked": int(len(w)), "financials_left_out": len(fin)}))
