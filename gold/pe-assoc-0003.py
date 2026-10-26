# Gold script for task pe-assoc-0003
# Question: 10 most levered S&P 500 non-financials by net debt / EBITDA at FY2022
# Definition: universe = companies (gvkey) with a stock in the S&P 500 on 2022-12-31;
#             non-financial = CRSP SIC code on 2022-12-31 outside 6000-6999 (banks, insurers, REITs excluded);
#             net debt = DLTT + DLC - CHE, EBITDA = OIBDP, Compustat annual fiscal year 2022 (USD millions);
#             companies missing any of the four items, or with EBITDA <= 0, are excluded; rank highest first
# Tickers: CRSP ticker on 2022-12-31, not Compustat's current one.
# Note: banks have no meaningful EBITDA, which is why financials are excluded by a stated rule. SIC is
#       taken as of the date because GICS sectors were reclassified in 2023 (e.g. Visa, Mastercard).
# Inputs: snapshot_raw/universe_sp500_spells.csv, snapshot_raw/universe_sp500_links.csv,
#         snapshot_raw/crsp_stocknames_v2.csv, snapshot_raw/comp_funda_sp500.csv,
#         snapshot_raw/report_dates_annual_sp500.csv

import json
import os

import pandas as pd

SPELLS_FILE = os.path.join("snapshot_raw", "universe_sp500_spells.csv")
LINKS_FILE = os.path.join("snapshot_raw", "universe_sp500_links.csv")
NAMES_FILE = os.path.join("snapshot_raw", "crsp_stocknames_v2.csv")
FUNDA_FILE = os.path.join("snapshot_raw", "comp_funda_sp500.csv")
DATES_FILE = os.path.join("snapshot_raw", "report_dates_annual_sp500.csv")
DATE = "2022-12-31"
AS_OF = "2023-12-31"
FYEAR = 2022

spells = pd.read_csv(SPELLS_FILE, dtype=str)
members = spells[(spells["mbrstartdt"] <= DATE) & (spells["mbrenddt"].fillna("9999-12-31") >= DATE)]

# SIC code of each member stock on the date
names = pd.read_csv(NAMES_FILE, dtype=str, usecols=["permno", "namedt", "nameenddt", "siccd", "ticker"])
sic = names[names["permno"].isin(members["permno"]) & (names["namedt"] <= DATE) & (names["nameenddt"] >= DATE)]
sic = sic.drop_duplicates("permno").set_index("permno")
ticker_on_date = sic["ticker"]
sic = sic["siccd"].astype(int)
if len(sic) != len(members):
    raise ValueError("Missing SIC code for some members on " + DATE)
non_fin = [p for p in members["permno"] if not 6000 <= sic[p] <= 6999]

# Member stocks -> companies (links valid on the date)
links = pd.read_csv(LINKS_FILE, dtype=str)
lk = links[links["permno"].isin(non_fin) & (links["linkdt"] <= DATE) & (links["linkenddt"].fillna("9999-12-31") >= DATE)]
gvkeys = sorted(lk["gvkey"].unique())

funda = pd.read_csv(FUNDA_FILE, dtype={"gvkey": str})
funda["gvkey"] = funda["gvkey"].str.zfill(6)
dates = pd.read_csv(DATES_FILE, dtype={"gvkey": str})
fy = funda[funda["gvkey"].isin(gvkeys) & (funda["fyear"] == FYEAR)].copy()
fy = fy.merge(dates[["gvkey", "datadate", "published_date"]], on=["gvkey", "datadate"])

# Sanity checks: one row per company, and every FY2022 result public by the as-of date
if fy["gvkey"].duplicated().any():
    raise ValueError("More than one FY" + str(FYEAR) + " row for a company")
if (fy["published_date"] > AS_OF).any():
    raise ValueError("Some FY" + str(FYEAR) + " results were not public by " + AS_OF)

complete = fy.dropna(subset=["dltt", "dlc", "che", "oibdp"])
complete = complete[complete["oibdp"] > 0].copy()
complete["net_debt"] = complete["dltt"] + complete["dlc"] - complete["che"]
complete["ratio"] = complete["net_debt"] / complete["oibdp"]
ranked = complete.sort_values(["ratio", "gvkey"], ascending=[False, True])
top = ranked.head(10).copy()

# Tickers as they were on the date (Compustat `tic` is today's: Ceridian was CDAY, now DAY)
first_permno = lk.sort_values("permno").drop_duplicates("gvkey").set_index("gvkey")["permno"]
top["ticker"] = top["gvkey"].map(first_permno).map(ticker_on_date)

gold = {
    "top10_tickers": list(top["ticker"]),
    "top10_gvkeys": list(top["gvkey"]),
    "net_debt_to_ebitda": [round(x, 2) for x in top["ratio"]],
    "n_ranked": len(ranked),
    "n_non_financial_companies": len(gvkeys),
}

print(json.dumps(gold))
