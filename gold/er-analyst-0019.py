# Gold script for task er-analyst-0019
# Question: NVIDIA vs AMD on each company's latest fiscal year reported by 31 Mar 2024: revenue growth, gross margin,
#           R&D intensity; which looks stronger, and why?
# Definition: latest fiscal year public on 2024-03-31: NVIDIA FY2024 (ended 28 Jan 2024; Compustat fyear 2023) and
#             AMD FY2023 (ended Dec 2023; fyear 2023); growth = sale / prior-year sale - 1;
#             gross margin = (sale - cogs) / sale; R&D intensity = xrd / sale
# Note: the fiscal years end 11 months apart in name only (NVIDIA's "FY2024" is mostly calendar 2023).
# Inputs: snapshot_raw/comp_funda_sp500.csv, snapshot_raw/report_dates_annual_sp500.csv

import json

from _common import annual

out = {}
for name, gvkey in (("nvda", "117768"), ("amd", "001161")):
    cur, prev = annual(gvkey, 2023, "2024-03-31"), annual(gvkey, 2022, "2024-03-31")
    out[name] = {"fiscal_year_end": str(cur["datadate"].date()),
                 "revenue_usd_m": float(cur["sale"]),
                 "revenue_growth_pct": round((cur["sale"] / prev["sale"] - 1) * 100, 2),
                 "gross_margin_pct": round((cur["sale"] - cur["cogs"]) / cur["sale"] * 100, 2),
                 "rd_intensity_pct": round(cur["xrd"] / cur["sale"] * 100, 2)}
if out["nvda"]["fiscal_year_end"] != "2024-01-31":
    raise ValueError("expected NVIDIA's fiscal year ending Jan 2024")
gold = {f"{n}_{k}": v for n in out for k, v in out[n].items()}
print(json.dumps(gold))
