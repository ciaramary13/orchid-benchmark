# Gold script for task wm-advisor-0006
# Question: VTIAX's expense ratio from its latest annual report public on 15 Jan 2025, and that report's fiscal year-end?
# Definition: share class trading as VTIAX on 2024-12-31; expense ratio from the latest fiscal year whose annual
#             report was public on 2025-01-15 (fiscal year-end + 70 days, as the tool)
# Note: VTIAX's fiscal year ends 31 October. The FY2024 report became public on 9 Jan 2025, six days before
#       the as-of date, so it (not FY2023's) is the one to use.
# Inputs: snapshot_raw/crsp_mf_fees.csv

import json

from _common import fund_expense_ratio

VTIAX = 51084   # crsp_fundno, checked in tasks/inputs/wm_household_2024-12-31.csv
er, fye = fund_expense_ratio(VTIAX, "2025-01-15")
prev_er, prev_fye = fund_expense_ratio(VTIAX, "2025-01-08")
if fye != "2024-10-31" or prev_fye != "2023-10-31":
    raise ValueError("expected the FY2024 report to have become public between 8 and 15 Jan 2025")
print(json.dumps({"expense_ratio_pct": round(er * 100, 4), "fiscal_year_end": fye,
                  "previous_report_ratio_pct": round(prev_er * 100, 4)}))
