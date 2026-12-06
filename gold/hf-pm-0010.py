# Gold script for task hf-pm-0010
# Question: where did COMEX copper (July 2024 contract) settle on 20 May 2024, in US dollars per pound,
#           and what is one contract worth at that price?
# Definition: settlement of NHG0724 on 2024-05-20 (quoted in USD per pound); contract value = settlement x
#             25,000 lb (contract size from the futures terms)
# Note: 20 May 2024 was copper's record close; the trap is quoting cents or per tonne.
# Inputs: snapshot_raw/ds_futures_daily.parquet, snapshot_raw/ds_futures_terms.csv

import json

from _markets import contract_settle, contract_size

px = contract_settle("NHG0724", "2024-05-20")
size, unit = contract_size("NHG0724")
if not 3 < px < 6 or unit != "Pounds" or size != 25000:
    raise ValueError("expected USD per pound and a 25,000 lb contract")
print(json.dumps({"contract": "NHG0724", "settlement_usd_per_lb": round(px, 4),
                  "contract_value_usd": round(px * size, 2)}))
