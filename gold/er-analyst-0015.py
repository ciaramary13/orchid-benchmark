# Gold script for task er-analyst-0015
# Question: Genuine Parts (GPC) Q3 2024 print (22 Oct 2024, before the open): EPS vs consensus, surprise %, and the
#           stock's 3-day move vs the market.
# Definition: actual = I/B/E/S actual EPS for the quarter ending 2024-09-30; consensus = mean quarterly EPS estimate from
#             the last monthly consensus dated on or before the announcement day (unadjusted);
#             surprise % = (actual - consensus) / |consensus| x 100; window = trading days 21, 22, 23 Oct 2024;
#             stock = compounded CRSP daily total return; market = compounded Fama-French Mkt-RF + RF;
#             excess = stock - market, in percentage points
# Inputs: snapshot_raw/ibes_crsp_link_sp500.csv, snapshot_raw/ibes_actu_epsus_sp500.parquet,
#         snapshot_raw/ibes_statsumu_epsus_sp500.parquet, snapshot_raw/crsp_dsf_v2_sp500.parquet, snapshot_raw/ff3_daily.zip

import json

import pandas as pd

from _common import consensus_on, ibes_actual, ibes_ticker, three_day_move

PERMNO = 46674
tk = ibes_ticker(PERMNO, "2024-09-30")
a = ibes_actual(tk, "QTR", "2024-09")
ann = pd.Timestamp(a["anndats"])
if str(ann.date()) != "2024-10-22" or str(a["anntims"]) > "09:30:00":
    raise ValueError("expected the announcement before the open on 2024-10-22")
c = consensus_on(tk, "QTR", "2024-09", ann)
actual, cons = float(a["value"]), float(c["meanest"])
stock, market, days = three_day_move(PERMNO, ann)
print(json.dumps({"actual_eps": actual, "consensus_eps": round(cons, 4), "surprise_pct": round((actual - cons) / abs(cons) * 100, 2),
                  "stock_3d_return_pct": round(stock, 2), "market_3d_return_pct": round(market, 2),
                  "excess_3d_return_pp": round(stock - market, 2), "window": days,
                  "consensus_date": str(c["statpers"].date())}))
