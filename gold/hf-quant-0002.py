# Gold script for task hf-quant-0002
# Question: KO beta vs the market, monthly, Jan 2018 - Dec 2022
# Definition: OLS with intercept of KO excess return on the Fama-French market excess
#   return (Mkt-RF), 60 monthly observations. KO excess = CRSP total return (mthret,
#   decimal) x 100 - RF, since the factor file is in percent.
# Input: snapshot_raw/crsp_msf_v2_sp500.csv, snapshot_raw/ff3_monthly.zip

import io
import json
import os
import zipfile

import numpy as np
import pandas as pd

MSF_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
FF_FILE = os.path.join("snapshot_raw", "ff3_monthly.zip")
KO_PERMNO = 11308

# Fama-French monthly block (before the annual block), percent
with zipfile.ZipFile(FF_FILE) as z:
    lines = z.read(z.namelist()[0]).decode("latin1").splitlines()
start = next(i for i, l in enumerate(lines) if l.strip().startswith(","))
end = next(i for i in range(start + 1, len(lines)) if not lines[i].strip())
ff = pd.read_csv(io.StringIO("\n".join(lines[start:end])), skipinitialspace=True)
ff = ff.rename(columns={ff.columns[0]: "yyyymm"})
ff["yyyymm"] = ff["yyyymm"].astype(int)

msf = pd.read_csv(MSF_FILE, usecols=["permno", "yyyymm", "ticker", "mthret"])
ko = msf[(msf["permno"] == KO_PERMNO) & msf["yyyymm"].between(201801, 202212)]

# Sanity checks: right stock, 60 months, no missing returns, factors in percent
if set(ko["ticker"]) != {"KO"} or len(ko) != 60 or ko["mthret"].isna().any():
    raise ValueError("Expected 60 complete monthly KO returns")
merged = ko.merge(ff, on="yyyymm")
if len(merged) != 60 or merged["Mkt-RF"].abs().max() < 1:
    raise ValueError("Factor months missing or not in percent")

y = merged["mthret"] * 100 - merged["RF"]
x = merged["Mkt-RF"]
X = np.column_stack([np.ones(len(x)), x])
alpha, beta = np.linalg.lstsq(X, y, rcond=None)[0]

gold = {
    "beta": round(beta, 3),
    "alpha_monthly_pct": round(alpha, 3),
    "n_months": int(len(merged)),
}

print(json.dumps(gold))
