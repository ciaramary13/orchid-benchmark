# Gold script for task hf-quant-0006
# Question: what did the Fama-French momentum factor (Mom / UMD) return in April 2009, and in March-May 2009
#           compounded?
# Definition: Ken French monthly momentum factor (percent in the file); 3-month = compounded Mar-May 2009
# Note: April 2009 is the worst month of the 2009 momentum crash.
# Inputs: snapshot_raw/momentum_monthly.zip

import json

from _common import compound
from _markets import umd_monthly

u = umd_monthly()
apr = float(u["2009-04"])
three = compound(u["2009-03":"2009-05"])
if apr > -0.2:
    raise ValueError("expected the April 2009 crash")
print(json.dumps({"mom_apr_2009_pct": round(apr * 100, 2), "mom_mar_may_2009_pct": round(three * 100, 2)}))
