# Gold script for task wm-advisor-0017
# Question: The household's total exposure to Apple stock, directly and through its funds, as of 15 Mar 2025.
# Definition: positions valued on 31 Dec 2024 as in wm-advisor-0009;
#             fund exposure = fund value x Apple's % of net assets in the fund's latest holdings report
#             public on 2025-03-15 (report date + 60 days); direct = 400 AAPL shares x 31 Dec 2024 close;
#             total = direct + funds; share = total / household total (incl. cash)
# Note: holdings exist for VFIAX, AGTHX, DODGX and IVV (report 2024-12-31). There are none for VBTLX,
#       VTIAX and PTTRX: the answer must flag them as not covered, never count them as zero.
#       DODGX's report is covered and holds no Apple, so its exposure is a real zero.
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_portnomap.csv,
#         snapshot_raw/crsp_mf_holdings_top50.parquet, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_msf_v2_sp500.csv

import json
import os

import pandas as pd

from _common import HOLDINGS_LAG_DAYS, RAW, household_values

AS_OF = pd.Timestamp("2025-03-15")
APPLE_PERMNO = 14593
v = household_values("2024-12")
total = float(v["value"].sum())
pmap = pd.read_csv(os.path.join(RAW, "crsp_mf_portnomap.csv"), parse_dates=["begdt", "enddt"])
hold = pd.read_parquet(os.path.join(RAW, "crsp_mf_holdings_top50.parquet"))
hold["report_dt"] = pd.to_datetime(hold["report_dt"])

direct = float(v[(v["type"] == "stock") & (v["ticker"] == "AAPL")]["value"].sum())
via, not_covered, reports = {}, [], {}
for r in v[v["type"] == "fund"].itertuples():
    pm = pmap[(pmap["crsp_fundno"] == int(r.fundno)) & (pmap["begdt"] <= AS_OF) & (pmap["enddt"] >= AS_OF)]
    if len(pm) != 1:
        raise ValueError(f"{r.ticker}: expected one portfolio")
    h = hold[(hold["crsp_portno"] == int(pm["crsp_portno"].iloc[0]))
             & (hold["report_dt"] + pd.Timedelta(days=HOLDINGS_LAG_DAYS) <= AS_OF)]
    if h.empty:
        not_covered.append(r.ticker)
        continue
    last = h[h["report_dt"] == h["report_dt"].max()]
    reports[r.ticker] = str(last["report_dt"].max().date())
    pct = float(last[last["permno"] == APPLE_PERMNO]["percent_tna"].sum())
    via[r.ticker] = r.value * pct / 100

funds_total = sum(via.values())
gold = {
    "direct_apple_usd": round(direct, 2),
    "apple_via_funds_usd": round(funds_total, 2),
    "total_apple_usd": round(direct + funds_total, 2),
    "apple_pct_of_household": round((direct + funds_total) / total * 100, 2),
    "funds_without_holdings": sorted(not_covered),
    "apple_by_fund_usd": {t: round(x, 2) for t, x in via.items()},
    "holdings_report_dates": reports,
}
print(json.dumps(gold))
