# Gold script for task wm-advisor-0012
# Question: $1,000,000 put into VFIAX at the start of 2008, with $4,000 withdrawn at every month-end: balance at end-2012?
# Definition: each month: balance x (1 + monthly total return, net of fees, distributions reinvested), then the
#             $4,000 withdrawal; 60 months Jan 2008 - Dec 2012; the Dec 2012 withdrawal is taken
# Inputs: snapshot_raw/crsp_mf_monthly.parquet

import json

from _common import compound, fund_returns

VFIAX = 31461
r = fund_returns(VFIAX, "2008-01", "2012-12")
bal, low, low_month = 1_000_000.0, 1_000_000.0, None
for d, x in zip(r["caldt"], r["mret"]):
    bal = bal * (1 + x) - 4000
    if bal < low:
        low, low_month = bal, str(d.date())
no_withdrawals = 1_000_000 * (1 + compound(r["mret"]))
print(json.dumps({"ending_balance_usd": round(bal, 2), "total_withdrawn_usd": 240000,
                  "lowest_balance_usd": round(low, 2), "lowest_month_end": low_month,
                  "ending_without_withdrawals_usd": round(no_withdrawals, 2)}))
