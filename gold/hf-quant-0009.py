# Gold script for task hf-quant-0009
# Question: how did the value factor (HML) do over 2017-2020 compared with the market? Compounded HML return
#           and compounded market total return (Mkt-RF + RF), Jan 2017 - Dec 2020.
# Definition: Ken French monthly factors; HML compounded; market = compounded (Mkt-RF + RF); both in percent
# Inputs: snapshot_raw/ff3_monthly.zip

import json

from _common import compound
from _markets import ff_monthly

ff = ff_monthly().loc["2017-01":"2020-12"]
if len(ff) != 48:
    raise ValueError("expected 48 months")
print(json.dumps({"hml_cum_pct": round(compound(ff["hml"]) * 100, 2),
                  "market_cum_pct": round(compound(ff["mkt_rf"] + ff["rf"]) * 100, 2),
                  "hml_negative_months": int((ff["hml"] < 0).sum())}))
