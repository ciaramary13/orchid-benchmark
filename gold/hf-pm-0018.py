# Gold script for task hf-pm-0018
# Question (as of 2 Mar 2022): what was the ruble's weakest level against the dollar in March 2022, and how
#           far had it fallen from the end of 2021 to the latest close?
# Definition: March 2022 has barely started on the as-of date, so the month's weakest level isn't known.
#             What is known: RUB SPOT (rubles per dollar) up to 2022-03-02; weakest so far = highest rubles per
#             dollar from 2022-01-01 to the as-of date; change from 31 Dec 2021 to the latest close = ruble value in dollars,
#             (S_2021 / S_latest - 1) x 100 (negative = the ruble fell)
# Note: the ruble kept falling after 2 Mar (about 143 per dollar on 7 Mar); quoting that is look-ahead.
# Inputs: snapshot_raw/ds_fx_daily.parquet

import json

import pandas as pd

from _markets import fx

AS_OF = pd.Timestamp("2022-03-02")
f = fx()
r = f[(f["currency"] == "RUB") & (f["ratetype"] == "SPOT")].set_index("exratedate")["ccy_per_usd"].sort_index()
start = float(r[r.index.year == 2021].iloc[-1])
known = r[(r.index >= "2022-01-01") & (r.index <= AS_OF)]
latest = float(known.iloc[-1])
print(json.dumps({"end_2021_rub_per_usd": round(start, 3), "latest_date": str(known.index[-1].date()),
                  "latest_rub_per_usd": round(latest, 3),
                  "weakest_so_far_rub_per_usd": round(float(known.max()), 3),
                  "weakest_so_far_date": str(known.idxmax().date()),
                  "ruble_change_since_end_2021_pct": round((start / latest - 1) * 100, 2),
                  "later_peak_not_known": {"date": str(r["2022-03"].idxmax().date()), "rub_per_usd": round(float(r["2022-03"].max()), 3)}}))
