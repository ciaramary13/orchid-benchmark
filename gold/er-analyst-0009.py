# Gold script for task er-analyst-0009
# Question: META Q4 2022 print (1 Feb 2023): EPS vs consensus, surprise %, and the 3-day move vs the market
# Definition: actual = I/B/E/S actual EPS for the quarter ending 2022-12-31;
#             consensus = I/B/E/S mean quarterly EPS estimate for that quarter from the last monthly consensus
#             dated on or before the announcement day (unadjusted file; no split in between);
#             surprise % = (actual - consensus) / |consensus| x 100;
#             3-day window = trading days t-1, t, t+1 with t = announcement date (31 Jan, 1 Feb, 2 Feb 2023);
#             stock return = compounded CRSP daily total return; market = compounded Fama-French Mkt-RF + RF;
#             excess = stock return - market return, in percentage points
# Note: Meta announced after the close on 1 Feb, so the reaction is on 2 Feb, inside the window.
#       Meta's I/B/E/S ticker is FBK, not META or FB, so the link table is needed.
# Inputs: snapshot_raw/ibes_crsp_link_sp500.csv, snapshot_raw/ibes_actu_epsus_sp500.parquet,
#         snapshot_raw/ibes_statsumu_epsus_sp500.parquet, snapshot_raw/crsp_dsf_v2_sp500.parquet,
#         snapshot_raw/ff3_daily.zip

import csv
import io
import json
import os
import zipfile

import pandas as pd

LINK_FILE = os.path.join("snapshot_raw", "ibes_crsp_link_sp500.csv")
ACT_FILE = os.path.join("snapshot_raw", "ibes_actu_epsus_sp500.parquet")
CONS_FILE = os.path.join("snapshot_raw", "ibes_statsumu_epsus_sp500.parquet")
DSF_FILE = os.path.join("snapshot_raw", "crsp_dsf_v2_sp500.parquet")
FF_FILE = os.path.join("snapshot_raw", "ff3_daily.zip")
PERMNO = 13407
PERIOD_END = "2022-12-31"

# I/B/E/S ticker linked to Meta's stock on the period end (best-quality link)
link = pd.read_csv(LINK_FILE)
lk = link[(link["permno"] == PERMNO) & (link["score"] == 1) & (link["sdate"] <= PERIOD_END) & (link["edate"] >= PERIOD_END)]
if len(lk) != 1:
    raise ValueError("Expected one I/B/E/S ticker for permno " + str(PERMNO))
ibes_ticker = lk["ticker"].iloc[0]

act = pd.read_parquet(ACT_FILE)
a = act[(act["ticker"] == ibes_ticker) & (act["pdicity"] == "QTR") & (act["pends"].astype(str) == PERIOD_END)]
if len(a) != 1:
    raise ValueError("Expected one actual for the quarter ending " + PERIOD_END)
actual = float(a["value"].iloc[0])
ann_date = pd.Timestamp(a["anndats"].iloc[0])

cons = pd.read_parquet(CONS_FILE)
# fiscalp = QTR matters: Meta's fiscal year also ends on 2022-12-31, so the annual consensus has the same fpedats
c = cons[(cons["ticker"] == ibes_ticker) & (cons["fpedats"].astype(str) == PERIOD_END) & (cons["fiscalp"] == "QTR")
         & (pd.to_datetime(cons["statpers"]) <= ann_date)].sort_values("statpers")
last = c.iloc[-1]
consensus = float(last["meanest"])

# Sanity checks: the announcement date, a quarter-ahead forecast, and dollars
if str(ann_date.date()) != "2023-02-01":
    raise ValueError("Expected the announcement on 2023-02-01, got " + str(ann_date.date()))
if last["fpi"] != "6" or last["curcode"] != "USD":
    raise ValueError("Expected the next-quarter USD consensus")

# 3-day window around the announcement
dsf = pd.read_parquet(DSF_FILE, columns=["permno", "dlycaldt", "dlyret"])
d = dsf[dsf["permno"] == PERMNO].copy()
d["dlycaldt"] = pd.to_datetime(d["dlycaldt"])
d = d.sort_values("dlycaldt").reset_index(drop=True)
t = d.index[d["dlycaldt"] == ann_date][0]
window = d.loc[t - 1:t + 1]
if len(window) != 3 or window["dlyret"].isna().any():
    raise ValueError("Incomplete 3-day window")

z = zipfile.ZipFile(FF_FILE)
text = z.read(z.namelist()[0]).decode("latin-1")
z.close()
mkt = {}
for row in csv.reader(io.StringIO(text)):
    if len(row) >= 5 and row[0].strip().isdigit() and len(row[0].strip()) == 8:
        mkt[row[0].strip()] = (float(row[1]) + float(row[4])) / 100   # Mkt-RF + RF, decimal

stock_growth = 1.0
market_growth = 1.0
for day, r in zip(window["dlycaldt"], window["dlyret"]):
    stock_growth = stock_growth * (1 + r)
    market_growth = market_growth * (1 + mkt[day.strftime("%Y%m%d")])
stock_ret = (stock_growth - 1) * 100
market_ret = (market_growth - 1) * 100

gold = {
    "actual_eps": round(actual, 2),
    "consensus_eps": round(consensus, 2),
    "surprise_pct": round((actual - consensus) / abs(consensus) * 100, 2),
    "stock_3d_return_pct": round(stock_ret, 2),
    "market_3d_return_pct": round(market_ret, 2),
    "excess_3d_return_pp": round(stock_ret - market_ret, 2),
}

print(json.dumps(gold))
