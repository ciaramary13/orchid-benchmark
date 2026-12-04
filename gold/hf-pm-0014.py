# Gold script for task hf-pm-0014
# Question: P&L in US dollars of a long 5 December 2022 corn futures position bought at the 3 Jan 2022
#           settlement and sold at the 30 Jun 2022 settlement.
# Definition: CBOT corn CCF1222, quoted in US cents per bushel; 5,000 bushels per contract;
#             P&L = 5 x 5,000 x (exit - entry) / 100 USD; price change in cents per bushel too
# Note: the trap is reading the quote as dollars per bushel (a P&L 100 times too big).
# Inputs: snapshot_raw/ds_futures_daily.parquet, snapshot_raw/ds_futures_terms.csv

import json

from _markets import contract_settle, contract_size

entry, exit_ = contract_settle("CCF1222", "2022-01-03"), contract_settle("CCF1222", "2022-06-30")
size, unit = contract_size("CCF1222")
if unit != "Bushels" or size != 5000 or not 300 < entry < 900:
    raise ValueError("expected cents per bushel and 5,000 bushels")
print(json.dumps({"entry_cents_per_bu": entry, "exit_cents_per_bu": exit_,
                  "change_cents_per_bu": round(exit_ - entry, 2),
                  "pnl_usd": round(5 * size * (exit_ - entry) / 100, 2)}))
