# Gold script for task pe-assoc-0001
# Question: Median EV/EBITDA FY2024 for CAT, DE, PCAR, CMI, ETN
# Definition: EV = market cap + total debt - cash, at each company's FY2024 fiscal year-end
#             market cap = CRSP monthly mthcap for the fiscal year-end month (USD thousands -> millions)
#             total debt = DLTT + DLC, cash = CHE, EBITDA = OIBDP (Compustat annual, USD millions)
# Note: the two sources use different units (CRSP $ thousands, Compustat $ millions). Deere's fiscal
#       year ends in October/November, so its market cap is taken at 31 Oct 2024, not 31 Dec.
#       Eaton is incorporated in Ireland, so ticker search must not drop foreign-incorporated companies.
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/crsp_msf_v2_sp500.csv,
#         snapshot_raw/universe_sp500_links.csv, snapshot_raw/report_dates_annual_sp500.csv

import json
import os
import statistics

import pandas as pd

FUNDA_FILE = os.path.join("snapshot_raw", "comp_funda_sp500.csv")
MSF_FILE = os.path.join("snapshot_raw", "crsp_msf_v2_sp500.csv")
LINKS_FILE = os.path.join("snapshot_raw", "universe_sp500_links.csv")
DATES_FILE = os.path.join("snapshot_raw", "report_dates_annual_sp500.csv")
AS_OF = "2025-03-31"
FYEAR = 2024
PEERS = {"CAT": "002817", "DE": "003835", "PCAR": "008253", "CMI": "003650", "ETN": "004199"}

funda = pd.read_csv(FUNDA_FILE, dtype={"gvkey": str})
funda["gvkey"] = funda["gvkey"].str.zfill(6)
links = pd.read_csv(LINKS_FILE, dtype=str)
dates = pd.read_csv(DATES_FILE, dtype={"gvkey": str})
msf = pd.read_csv(MSF_FILE, usecols=["permno", "mthcaldt", "ticker", "mthcap"])

multiples = {}
for ticker, gvkey in PEERS.items():
    rows = funda[(funda["gvkey"] == gvkey) & (funda["fyear"] == FYEAR)]
    if len(rows) != 1:
        raise ValueError(ticker + ": expected one FY" + str(FYEAR) + " row, got " + str(len(rows)))
    r = rows.iloc[0]
    if r["tic"] != ticker:
        raise ValueError("gvkey " + gvkey + " is " + str(r["tic"]) + ", not " + ticker)

    # Sanity check: FY2024 results were public by the as-of date
    pub = dates[(dates["gvkey"] == gvkey) & (dates["datadate"] == r["datadate"])]["published_date"].iloc[0]
    if pub > AS_OF:
        raise ValueError(ticker + " FY" + str(FYEAR) + " not yet published on " + AS_OF)

    # Primary share class linked on the fiscal year-end
    lk = links[(links["gvkey"] == gvkey) & (links["linkdt"] <= r["datadate"])
               & (links["linkenddt"].fillna("9999-12-31") >= r["datadate"]) & (links["linkprim"] == "P")]
    permnos = lk["permno"].astype(int).unique()
    if len(permnos) != 1:
        raise ValueError(ticker + ": expected one primary stock, got " + str(permnos))

    month = r["datadate"][:7]
    cap_row = msf[(msf["permno"] == permnos[0]) & (msf["mthcaldt"].str[:7] == month)]
    if len(cap_row) != 1:
        raise ValueError(ticker + ": no CRSP month-end row for " + month)
    mcap_m = float(cap_row["mthcap"].iloc[0]) / 1000          # USD thousands -> USD millions

    for item in ["dltt", "dlc", "che", "oibdp"]:
        if pd.isna(r[item]):
            raise ValueError(ticker + ": missing " + item)
    ev = mcap_m + r["dltt"] + r["dlc"] - r["che"]
    if r["oibdp"] <= 0:
        raise ValueError(ticker + ": EBITDA not positive")
    multiples[ticker] = ev / r["oibdp"]

median = statistics.median(multiples.values())

gold = {
    "median_ev_ebitda": round(median, 2),
    "ev_ebitda": {t: round(m, 2) for t, m in multiples.items()},
}

print(json.dumps(gold))
