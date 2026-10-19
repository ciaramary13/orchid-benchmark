# Gold script for task wm-advisor-0004
# Question: given a client's tax lots, which are tax-loss harvesting candidates on 30 Dec 2022, with substitutes?
# Definition: a lot is a candidate if its value at the CRSP close on 30 Dec 2022 is
#   below its cost basis. Holding period: long-term if held more than one year at
#   30 Dec 2022, else short-term. Wash sale: a loss is disallowed if the same stock
#   was bought within 30 days before (or after) the sale, so selling AAPL lot L01 at a
#   loss is blocked by lot L02 (bought 15 Dec 2022) unless L02 is sold too.
#   Substitutes are graded by rubric: a different company (not substantially identical)
#   with similar exposure. Sectors are not checked here: comp.company holds today's
#   GICS sector, and PayPal moved from IT to Financials in March 2023 (look-ahead).
# Input: tasks/inputs/wm_taxlots_2022-12-30.csv, snapshot_raw/crsp_dsf_v2_sp500.parquet

import json
import os

import pandas as pd

LOTS_FILE = os.path.join("tasks", "inputs", "wm_taxlots_2022-12-30.csv")
DSF_FILE = os.path.join("snapshot_raw", "crsp_dsf_v2_sp500.parquet")
DATE = pd.Timestamp("2022-12-30")
WASH_WINDOW_DAYS = 30

lots = pd.read_csv(LOTS_FILE, dtype={"gvkey": str}, parse_dates=["purchase_date"])
dsf = pd.read_parquet(DSF_FILE, columns=["permno", "dlycaldt", "dlyprc"])
dsf = dsf[(dsf["dlycaldt"] == str(DATE.date())) & dsf["permno"].isin(lots["permno"])]
prices = dsf.set_index("permno")["dlyprc"].astype(float)

# Sanity checks: one client, 13 lots, a price for every stock, cost basis consistent
if len(lots) != 13 or lots["client"].nunique() != 1:
    raise ValueError("Expected 13 lots for one client")
missing = set(lots["permno"]) - set(prices.index)
if missing:
    raise ValueError("No 30 Dec 2022 price for permnos " + str(missing))
if ((lots["shares"] * lots["cost_per_share_usd"] - lots["cost_basis_usd"]).abs() > 0.01).any():
    raise ValueError("cost_basis_usd does not equal shares x cost per share")

lots["price"] = lots["permno"].map(prices)
lots["value"] = lots["shares"] * lots["price"]
lots["gain"] = lots["value"] - lots["cost_basis_usd"]
lots["term"] = ["long" if DATE - d > pd.Timedelta(days=365) else "short" for d in lots["purchase_date"]]

candidates = []
for _, lot in lots[lots["gain"] < 0].iterrows():
    # Other purchases of the same stock within 30 days before the sale date
    recent = lots[(lots["ticker"] == lot["ticker"]) & (lots["lot_id"] != lot["lot_id"])
                  & (lots["purchase_date"] > DATE - pd.Timedelta(days=WASH_WINDOW_DAYS))]
    candidates.append({
        "lot_id": lot["lot_id"],
        "ticker": lot["ticker"],
        "unrealized_loss_usd": round(lot["gain"], 2),
        "term": lot["term"],
        "wash_sale_risk_from_lots": list(recent["lot_id"]),
    })

gold = {
    "prices_2022_12_30": {t: round(float(p), 2) for t, p in lots.drop_duplicates("ticker").set_index("ticker")["price"].items()},
    "loss_lots": [c["lot_id"] for c in candidates],
    "gain_lots": list(lots.loc[lots["gain"] >= 0, "lot_id"]),
    "total_harvestable_loss_usd": round(sum(c["unrealized_loss_usd"] for c in candidates), 2),
    "candidates": candidates,
    "wash_sale_flag": {"lot": "L01", "blocked_by": "L02", "purchase_date": "2022-12-15",
                       "fix": "sell L02 as well, or wait until 31 days after the L02 purchase; "
                              "do not buy AAPL back within 30 days after the sale"},
}

print(json.dumps(gold))
