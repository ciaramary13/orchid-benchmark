# Gold script for task wm-advisor-0015
# Question: The 10 highest dividend yields among S&P 500 members (on 31 Dec 2024), using FY2024 annual reports
#           public by 31 Mar 2025.
# Definition: members on 2024-12-31, linked to Compustat (primary link on that date); FY2024 = Compustat fyear 2024;
#             only reports published on or before 2025-03-31 (report-date file, as the tool);
#             dividend yield = total dividends (dvt) / (shares outstanding csho x fiscal-year-end price prcc_f) x 100;
#             companies with missing or zero dvt, csho or prcc_f are left out; highest 10, highest first
# Note: dvc (common dividends) is not in the snapshot; dvt (total dividends) is.
# Inputs: snapshot_raw/sp500_members.csv, snapshot_raw/universe_sp500_links.csv, snapshot_raw/comp_funda_sp500.csv,
#         snapshot_raw/report_dates_annual_sp500.csv

import json
import os

import pandas as pd

from _common import RAW, annual_report_dates, funda, sp500_members_on

ON = pd.Timestamp("2024-12-31")
AS_OF = pd.Timestamp("2025-03-31")
members = sp500_members_on(ON)
links = pd.read_csv(os.path.join(RAW, "universe_sp500_links.csv"), dtype={"gvkey": str},
                    parse_dates=["linkdt"])
links["linkenddt"] = pd.to_datetime(links["linkenddt"].replace("9999-12-31", "2262-01-01"))
lk = links[links["permno"].isin(members) & (links["linkdt"] <= ON) & (links["linkenddt"] >= ON)
           & links["linkprim"].isin(["P", "C"])]
gv = lk.drop_duplicates("permno")[["permno", "gvkey"]]

fa = funda()
fa = fa[(fa["fyear"] == 2024) & fa["gvkey"].isin(gv["gvkey"])]
rd = annual_report_dates()
rd = rd[rd["fyear"] == 2024][["gvkey", "datadate", "published_date"]]
fa = fa.merge(rd, on=["gvkey", "datadate"], how="left")
fa = fa[fa["published_date"] <= AS_OF]
fa = fa.drop_duplicates("gvkey")
fa = fa[(fa["dvt"] > 0) & (fa["csho"] > 0) & (fa["prcc_f"] > 0)]
fa["yield"] = fa["dvt"] / (fa["csho"] * fa["prcc_f"]) * 100
fa = fa.sort_values("yield", ascending=False)
top = fa.head(10)
print(json.dumps({"top10_tickers": top["tic"].tolist(), "top10_yield_pct": [round(x, 2) for x in top["yield"]],
                  "eleventh": {"ticker": fa["tic"].iloc[10], "yield_pct": round(float(fa["yield"].iloc[10]), 2)},
                  "companies_ranked": int(len(fa)), "linked_members": int(gv["gvkey"].nunique())}))
