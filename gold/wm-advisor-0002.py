# Gold script for task wm-advisor-0002
# Question: AAPL annualised Sharpe ratio, monthly, Jan 2015 - Dec 2019
# Definition: monthly excess return = CRSP total return (mthret, decimal) - TB3MS / 100 / 12
#   (FRED 3-month T-bill, monthly average, annual percent -> monthly decimal);
#   Sharpe = mean(excess) / sample stdev(excess) x sqrt(12), 60 months
# Input: snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/fred_TB3MS.csv

import json
import math
import os

import pandas as pd

MSF_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
TBILL_FILE = os.path.join("snapshot_raw", "fred_TB3MS.csv")
AAPL_PERMNO = 14593

msf = pd.read_csv(MSF_FILE, usecols=["permno", "yyyymm", "ticker", "mthret"])
aapl = msf[(msf["permno"] == AAPL_PERMNO) & msf["yyyymm"].between(201501, 201912)].copy()

tb = pd.read_csv(TBILL_FILE, na_values=".", parse_dates=["date"])
tb["yyyymm"] = tb["date"].dt.year * 100 + tb["date"].dt.month

# Sanity checks: right stock, 60 complete months, T-bill in annual percent
if set(aapl["ticker"]) != {"AAPL"} or len(aapl) != 60 or aapl["mthret"].isna().any():
    raise ValueError("Expected 60 complete monthly AAPL returns")
merged = aapl.merge(tb[["yyyymm", "value"]], on="yyyymm")
if len(merged) != 60 or merged["value"].isna().any() or merged["value"].max() > 20:
    raise ValueError("T-bill months missing or not in percent")

excess = merged["mthret"] - merged["value"] / 100 / 12
sharpe = excess.mean() / excess.std(ddof=1) * math.sqrt(12)

gold = {
    "sharpe_annualised": round(sharpe, 3),
    "mean_monthly_excess_pct": round(excess.mean() * 100, 3),
    "stdev_monthly_excess_pct": round(excess.std(ddof=1) * 100, 3),
}

print(json.dumps(gold))
