# Gold script for task hf-quant-0008
# Question: Tesla in 2022: annualised volatility of daily returns and maximum drawdown on daily closes.
# Definition: CRSP daily total returns, all 2022 trading days; volatility = sample std (n-1) x sqrt(252);
#             drawdown on a total-return index starting at 1 on 31 Dec 2021 (counts as a peak):
#             index / running peak - 1; max drawdown = the lowest; also the 2022 total return
# Inputs: snapshot_raw/crsp_dsf_v2_sp500.parquet

import json
import math

from _common import compound, dsf, permno_for_ticker

p = permno_for_ticker("TSLA", "2022-12")
d = dsf()
d = d[(d["permno"] == p) & (d["dlycaldt"].dt.year == 2022)].sort_values("dlycaldt")
if not 248 <= len(d) <= 252 or d["dlyret"].isna().any():
    raise ValueError("expected a full year of daily returns")
vol = float(d["dlyret"].std(ddof=1)) * math.sqrt(252)
idx = (1 + d["dlyret"]).cumprod()
peak = idx.cummax().clip(lower=1.0)
mdd = float((idx / peak - 1).min())
print(json.dumps({"vol_annualised_pct": round(vol * 100, 2), "max_drawdown_pct": round(mdd * 100, 2),
                  "return_2022_pct": round(compound(d["dlyret"]) * 100, 2), "trading_days": len(d)}))
