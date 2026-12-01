# Gold script for task wm-advisor-0007
# Question: Total net assets of the PTTRX share class (PIMCO Total Return, Institutional) at end-2024, in USD billions?
# Definition: CRSP Mutual Funds month-end TNA (mtna, USD millions) for December 2024, share class only
# Inputs: snapshot_raw/crsp_mf_monthly.parquet

import json

from _common import fund_month

PTTRX = 23498
row = fund_month(PTTRX, "2024-12")
tna_m = float(row["mtna"])
if not 1000 < tna_m < 200000:
    raise ValueError("TNA should be in USD millions")
print(json.dumps({"tna_usd_bn": round(tna_m / 1000, 3), "tna_usd_m": round(tna_m, 1), "date": str(row["caldt"].date())}))
