# Gold script for task hf-analyst-0002
# Question (as of 2 Dec 2024): NVIDIA's revenue for its latest reported quarter, which quarter that is, and
#           growth vs the same quarter a year earlier.
# Definition: Compustat quarterly saleq (USD millions); latest quarter public on the as-of date = the quarter
#             ending Oct 2024 (fiscal Q3 FY2025, reported 20 Nov 2024); year-ago = quarter ending Oct 2023;
#             growth = saleq / year-ago - 1
# Inputs: snapshot_raw/comp_fundq_sp500.csv, snapshot_raw/report_dates_quarterly_sp500.csv

import json

import pandas as pd

from _markets import fundq, quarterly_report_dates

AS_OF = pd.Timestamp("2024-12-02")
q = fundq()
q = q[q["tic"] == "NVDA"]
rd = quarterly_report_dates()
q = q.merge(rd[["gvkey", "datadate", "published_date"]], on=["gvkey", "datadate"], how="left")
pub = q[q["published_date"] <= AS_OF].sort_values("datadate")
last = pub.iloc[-1]
prior = q[q["datadate"].dt.strftime("%Y-%m") == (last["datadate"] - pd.DateOffset(years=1)).strftime("%Y-%m")].iloc[0]
if last["datadate"].strftime("%Y-%m") != "2024-10":
    raise ValueError("expected the Oct 2024 quarter as the latest public one")
print(json.dumps({"quarter_end": str(last["datadate"].date()), "fiscal_year": int(last["fyearq"]) + 1,
                  "fiscal_quarter": int(last["fqtr"]), "revenue_usd_m": float(last["saleq"]),
                  "year_ago_revenue_usd_m": float(prior["saleq"]),
                  "yoy_growth_pct": round((last["saleq"] / prior["saleq"] - 1) * 100, 2),
                  "published": str(last["published_date"].date())}))
