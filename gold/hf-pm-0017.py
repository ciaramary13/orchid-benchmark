# Gold script for task hf-pm-0017
# Question: P&L attribution for the attached $100m long/short book over July 2023, holding the 30 Jun 2023
#           positions unchanged: total P&L in $ and % of capital, the top two contributors and the bottom two.
# Definition: market value on 30 Jun 2023 = shares x CRSP close (negative for shorts); position P&L =
#             MV x CRSP July 2023 monthly total return (so a short loses when the stock rises, dividends
#             included); total = sum; % of $100m capital
# Inputs: tasks/inputs/hf_book_2023-06-30.csv, snapshot_raw/crsp_msf_v2_sp500.csv

import json

import pandas as pd

from _common import stock_month

book = pd.read_csv("tasks/inputs/hf_book_2023-06-30.csv", dtype={"gvkey": str})
rows = []
for _, p in book.iterrows():
    jun, jul = stock_month(int(p["permno"]), "2023-06"), stock_month(int(p["permno"]), "2023-07")
    mv = float(p["shares"]) * abs(float(jun["mthprc"]))
    rows.append({"ticker": p["ticker"], "mv": mv, "ret": float(jul["mthret"]), "pnl": mv * float(jul["mthret"])})
r = pd.DataFrame(rows).sort_values("pnl", ascending=False)
if (book["shares"] < 0).sum() == 0:
    raise ValueError("expected short positions")
total = r["pnl"].sum()
print(json.dumps({"total_pnl_usd": round(total), "total_pnl_pct_capital": round(total / 1e8 * 100, 3),
                  "top2": r["ticker"].head(2).tolist(), "bottom2": r["ticker"].tail(2).tolist()[::-1],
                  "pnl_by_ticker_usd": {t: round(v) for t, v in zip(r["ticker"], r["pnl"])}}))
