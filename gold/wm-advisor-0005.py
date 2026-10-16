# Gold script for task wm-advisor-0005
# Question: Client has $250k in AGTHX. Versus VFIAX: 5-year annualised return to end-2024, expense ratios,
#           and the yearly fee difference on $250k?
# Definition: funds = share classes trading as AGTHX (Growth Fund of America, Class A) and VFIAX
#             (Vanguard 500 Index, Admiral) on 2024-12-31;
#             annualised return = (product of 60 CRSP monthly total returns Jan 2020 - Dec 2024)^(1/5) - 1,
#             net of fees, excluding sales loads;
#             expense ratio = from each fund's latest annual report public on as_of (2025-01-15),
#             with annual reports treated as public 70 days after the fiscal year-end;
#             fee difference = (AGTHX ratio - VFIAX ratio) x $250,000 per year
# Note: AGTHX's fiscal year ends in August, VFIAX's in December. On 15 Jan 2025 VFIAX's 2024 report
#       wasn't out yet, so its ratio comes from the 2023 report. AGTHX's 5.75% front load is out of scope.
# Inputs: snapshot_raw/crsp_mf_names.parquet, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_mf_fees.csv

import json
import os

import pandas as pd

NAMES_FILE = os.path.join("snapshot_raw", "crsp_mf_names.parquet")
MONTHLY_FILE = os.path.join("snapshot_raw", "crsp_mf_monthly.parquet")
FEES_FILE = os.path.join("snapshot_raw", "crsp_mf_fees.csv")
FUNDS = ["AGTHX", "VFIAX"]
NAME_DATE = pd.Timestamp("2024-12-31")
AS_OF = pd.Timestamp("2025-01-15")
REPORT_LAG_DAYS = 70
POSITION_USD = 250000

names = pd.read_parquet(NAMES_FILE)
names["chgdt"] = pd.to_datetime(names["chgdt"])
names["chgenddt"] = pd.to_datetime(names["chgenddt"])
monthly = pd.read_parquet(MONTHLY_FILE)
fees = pd.read_csv(FEES_FILE, parse_dates=["begdt", "enddt", "fiscal_yearend"])

result = {}
for ticker in FUNDS:
    hit = names[(names["ticker"] == ticker) & (names["chgdt"] <= NAME_DATE)
                & (names["chgenddt"].isna() | (names["chgenddt"] >= NAME_DATE))]
    if hit["crsp_fundno"].nunique() != 1:
        raise ValueError(ticker + ": expected one share class on " + str(NAME_DATE.date()))
    fundno = int(hit["crsp_fundno"].iloc[0])

    r = monthly[(monthly["crsp_fundno"] == fundno) & (monthly["caldt"] >= "2020-01-01") & (monthly["caldt"] <= "2024-12-31")]
    # Sanity check: 60 months, none missing
    if len(r) != 60 or r["mret"].isna().any():
        raise ValueError(ticker + ": expected 60 monthly returns, got " + str(r["mret"].notna().sum()))
    growth = 1.0
    for x in r.sort_values("caldt")["mret"]:
        growth = growth * (1 + x)
    ann = growth ** (1 / 5) - 1

    f = fees[(fees["crsp_fundno"] == fundno) & fees["exp_ratio"].notna()
             & (fees["fiscal_yearend"] + pd.Timedelta(days=REPORT_LAG_DAYS) <= AS_OF)]
    latest = f.sort_values("fiscal_yearend").iloc[-1]
    er = float(latest["exp_ratio"])
    # Sanity check: the ratio is a decimal (under 3%), not a percent
    if not 0 < er < 0.03:
        raise ValueError(ticker + ": expense ratio should be a decimal, got " + str(er))
    result[ticker] = {"ann": ann, "er": er, "fye": str(latest["fiscal_yearend"].date())}

gold = {
    "agthx_5y_annualised_return_pct": round(result["AGTHX"]["ann"] * 100, 2),
    "vfiax_5y_annualised_return_pct": round(result["VFIAX"]["ann"] * 100, 2),
    "agthx_expense_ratio_pct": round(result["AGTHX"]["er"] * 100, 2),
    "vfiax_expense_ratio_pct": round(result["VFIAX"]["er"] * 100, 2),
    "annual_fee_difference_usd": round((result["AGTHX"]["er"] - result["VFIAX"]["er"]) * POSITION_USD, 0),
    "expense_ratio_fiscal_year_ends": {t: result[t]["fye"] for t in FUNDS},
}

print(json.dumps(gold))
