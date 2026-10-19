# Gold script for task hf-pm-0007
# Question: which 3 currencies had the highest 3M forward-implied carry vs USD at end-2023, and the main risk?
# Definition: for each currency with a 3-month forward in the snapshot, on 29 Dec 2023
#   (last 2023 date): carry (annualised, percent) = (F / S - 1) x 4 x 100, with spot S
#   and 3M forward F both in currency per USD. Positive = the currency trades at a
#   forward discount, so a long-currency / short-USD forward position earns that
#   carry if spot is unchanged.
# Note: BRL, CLP, COP, PEN, EGP and QAR have no forwards in the snapshot and are out of scope.
#   RUB ranks second, but sanctions made it largely untradeable for US investors;
#   the rubric credits flagging that.
# Input: snapshot_raw/ds_fx_daily.parquet

import json
import os

import pandas as pd

SNAPSHOT_FILE = os.path.join("snapshot_raw", "ds_fx_daily.parquet")
DATE = "2023-12-29"

fx = pd.read_parquet(SNAPSHOT_FILE, columns=["currency", "ratetype", "exratedate", "ccy_per_usd"])
day = fx[fx["exratedate"] == DATE].pivot_table(index="currency", columns="ratetype", values="ccy_per_usd")
day = day.dropna(subset=["SPOT", "3MFD"])

# Sanity checks: the date is the last one in 2023, and EUR is stored as EUR per USD
last_2023 = fx[fx["exratedate"].dt.year == 2023]["exratedate"].max()
if str(last_2023.date()) != DATE:
    raise ValueError("Expected " + DATE + " to be the last 2023 date, got " + str(last_2023.date()))
if not 0.8 < day.loc["EUR", "SPOT"] < 1.0:
    raise ValueError("Expected EUR per USD")

day["carry_pct"] = (day["3MFD"] / day["SPOT"] - 1) * 4 * 100
day = day.sort_values("carry_pct", ascending=False)
top = day.head(4)

gold = {
    "date": DATE,
    "n_currencies_with_3m_forward": int(len(day)),
    "top3": list(top.index[:3]),
    "top3_carry_pct": [round(v, 2) for v in top["carry_pct"][:3]],
    "next_after_top3": top.index[3],
    "next_after_top3_carry_pct": round(top["carry_pct"].iloc[3], 2),
    "lowest": day.index[-1],
    "lowest_carry_pct": round(day["carry_pct"].iloc[-1], 2),
}

print(json.dumps(gold))
