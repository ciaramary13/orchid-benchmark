# Gold script for task er-analyst-0018
# Question: The S&P 500's semiconductor companies (SIC 3674) on 31 Dec 2024, ranked by FY2024 net margin, using
#           reports public by 31 Mar 2025.
# Definition: members on 2024-12-31 whose SIC code on the as-of date is 3674 (CRSP name history, else Compustat;
#             the rule search_company uses);
#             net margin = ni / sale, Compustat fiscal year 2024, report public on 2025-03-31;
#             a company without a public FY2024 report is listed separately, not ranked
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/universe_sp500_links.csv,
#         snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

import pandas as pd

from _common import annual_report_dates, funda, gvkey_links_on, msf, sic_on, sp500_members_on

ON, AS_OF = "2024-12-31", pd.Timestamp("2025-03-31")
members = sp500_members_on(ON)
m = msf()
links = gvkey_links_on(members, ON)
gv = links[[sic_on(p, g, AS_OF) == 3674 for p, g in zip(links["permno"], links["gvkey"])]]
semis = sorted(gv["permno"])
fa = funda()
rd = annual_report_dates()[["gvkey", "datadate", "published_date"]]
fa = fa[fa["gvkey"].isin(gv["gvkey"]) & (fa["fyear"] == 2024)].merge(rd, on=["gvkey", "datadate"], how="left")
public = fa[fa["published_date"] <= AS_OF].drop_duplicates("gvkey").copy()
public["margin"] = public["ni"] / public["sale"] * 100
public = public.sort_values("margin", ascending=False)
tickers = dict(zip(m[m["mthcaldt"].dt.strftime("%Y-%m") == "2024-12"]["permno"], m[m["mthcaldt"].dt.strftime("%Y-%m") == "2024-12"]["ticker"]))
not_public = sorted(tickers[p] for p, g in zip(gv["permno"], gv["gvkey"]) if g not in set(public["gvkey"]))
print(json.dumps({"ranked_tickers": public["tic"].tolist(), "net_margin_pct": [round(x, 2) for x in public["margin"]],
                  "top_ticker": public["tic"].iloc[0], "bottom_ticker": public["tic"].iloc[-1],
                  "sic3674_members": sorted(tickers[p] for p in semis), "no_public_fy2024": not_public}))
