# Gold script for task hf-pm-0006
# Question: Exposure report for the long/short book on 30 Jun 2023: gross, net, beta-adjusted net
# Definition: market value = shares x CRSP closing price on 2023-06-30 (negative for shorts);
#             gross = sum of |market value|, net = sum of market value;
#             beta = OLS slope of the stock's monthly excess return (CRSP mthret - RF) on Mkt-RF
#                    (Fama-French), 60 months Jul 2018 - Jun 2023;
#             beta-adjusted net = sum of beta x market value; all also as % of the $100m capital
# Note: shorts carry negative market value, so a high-beta short (TSLA) pulls beta-adjusted net well
#       below dollar net. Fama-French factors are stored in percent and must be divided by 100.
# Inputs: tasks/inputs/hf_book_2023-06-30.csv (synthetic book), snapshot_raw/crsp_dsf_v2_sp500.parquet,
#         snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/ff3_monthly.zip

import csv
import io
import json
import os
import zipfile

import pandas as pd

BOOK_FILE = os.path.join("tasks", "inputs", "hf_book_2023-06-30.csv")
DSF_FILE = os.path.join("snapshot_raw", "crsp_dsf_v2_sp500.parquet")
MSF_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
FF_FILE = os.path.join("snapshot_raw", "ff3_monthly.zip")
DATE = "2023-06-30"
CAPITAL_USD = 100000000
BETA_START = "2018-07"
BETA_END = "2023-06"

book = pd.read_csv(BOOK_FILE)
permnos = list(book["permno"])

# Prices on the book date
dsf = pd.read_parquet(DSF_FILE, columns=["permno", "dlycaldt", "dlyprc"])
px = dsf[dsf["permno"].isin(permnos) & (pd.to_datetime(dsf["dlycaldt"]) == DATE)].set_index("permno")["dlyprc"].abs()
if len(px) != len(book):
    raise ValueError("Missing a closing price on " + DATE)
book["price"] = [float(px[p]) for p in book["permno"]]
book["market_value"] = book["shares"] * book["price"]

# Fama-French monthly factors: rows are YYYYMM, values in percent
z = zipfile.ZipFile(FF_FILE)
text = z.read(z.namelist()[0]).decode("latin-1")
z.close()
ff = {}
for row in csv.reader(io.StringIO(text)):
    if len(row) >= 5 and row[0].strip().isdigit() and len(row[0].strip()) == 6:
        ym = row[0].strip()[:4] + "-" + row[0].strip()[4:]
        if ym not in ff:                                   # the monthly block comes before the annual block
            ff[ym] = (float(row[1]) / 100, float(row[4]) / 100)   # (Mkt-RF, RF) as decimals

msf = pd.read_csv(MSF_FILE, usecols=["permno", "mthcaldt", "mthret"])
msf = msf[msf["permno"].isin(permnos)].copy()
msf["ym"] = msf["mthcaldt"].str[:7]
msf = msf[(msf["ym"] >= BETA_START) & (msf["ym"] <= BETA_END)]

betas = {}
for p in permnos:
    g = msf[msf["permno"] == p].dropna(subset=["mthret"])
    # Sanity check: a full 60-month window for every name
    if len(g) != 60:
        raise ValueError("permno " + str(p) + ": expected 60 monthly returns, got " + str(len(g)))
    x = [ff[m][0] for m in g["ym"]]
    y = [r - ff[m][1] for r, m in zip(g["mthret"], g["ym"])]
    mx = sum(x) / len(x)
    my = sum(y) / len(y)
    cov = sum((a - mx) * (b - my) for a, b in zip(x, y))
    var = sum((a - mx) ** 2 for a in x)
    betas[p] = cov / var
book["beta"] = [betas[p] for p in book["permno"]]

# Sanity check: longs positive, shorts negative
if not ((book["side"] == "long") == (book["market_value"] > 0)).all():
    raise ValueError("Sign of market value does not match long/short side")

gross = book["market_value"].abs().sum()
net = book["market_value"].sum()
beta_net = (book["beta"] * book["market_value"]).sum()

gold = {
    "gross_usd_m": round(gross / 1e6, 2),
    "net_usd_m": round(net / 1e6, 2),
    "beta_adjusted_net_usd_m": round(beta_net / 1e6, 2),
    "gross_pct_capital": round(gross / CAPITAL_USD * 100, 1),
    "net_pct_capital": round(net / CAPITAL_USD * 100, 1),
    "beta_adjusted_net_pct_capital": round(beta_net / CAPITAL_USD * 100, 1),
    "betas": {t: round(b, 2) for t, b in zip(book["ticker"], book["beta"])},
}

print(json.dumps(gold))
