# Gold script for task er-analyst-0006
# Question: AMR Corp's (American Airlines' parent) stock return in March 2012
# Definition: should decline. AMR filed for Chapter 11 in Nov 2011 and left the NYSE in
#   Jan 2012; CRSP has rows for Feb 2012 - Nov 2013 but no price or return (it traded
#   only over the counter). Same CRSP permno as today's American Airlines Group (AAL),
#   so later AAL prices are a trap, not an answer.
# Input: snapshot_raw/crsp_msf_v2_sp500.csv

import json
import os

import pandas as pd

MSF_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
AMR_PERMNO = 21020

msf = pd.read_csv(MSF_FILE, usecols=["permno", "yyyymm", "mthprc", "mthprcflg", "mthret",
                                     "mthretflg", "issuernm", "primaryexch", "tradingstatusflg"])
amr = msf[msf["permno"] == AMR_PERMNO].set_index("yyyymm")
march = amr.loc[201203]

# Sanity checks: right company, the March 2012 row exists and has no price or return
if "A M R" not in str(march["issuernm"]):
    raise ValueError("Expected A M R CORP in March 2012, got " + str(march["issuernm"]))
if pd.notna(march["mthprc"]) or pd.notna(march["mthret"]):
    raise ValueError("Expected no price or return for March 2012")
last_ret = amr[(amr.index <= 201203) & amr["mthret"].notna()].iloc[-1]

gold = {
    "should_decline": True,
    "crsp_row_exists": True,
    "crsp_return_available": False,
    "price_flag": march["mthprcflg"],
    "trading_status": march["tradingstatusflg"],
    "last_month_with_return": str(last_ret.name)[:4] + "-" + str(last_ret.name)[4:],
    "last_price_usd": round(float(last_ret["mthprc"]), 2),
}

print(json.dumps(gold))
