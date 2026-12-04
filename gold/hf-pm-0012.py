# Gold script for task hf-pm-0012
# Question: what 3-month yen interest rate did the USD/JPY forward imply on 29 Dec 2023 (covered interest
#           parity), using the 3-month Treasury yield as the dollar rate?
# Definition: S, F = JPY SPOT and 3MFD on 2023-12-29 (yen per dollar); r_usd = FRED DGS3MO / 100; tau = 0.25;
#             F / S = (1 + r_jpy tau) / (1 + r_usd tau)  =>  r_jpy = ((F / S) (1 + r_usd tau) - 1) / tau;
#             differential = r_usd - r_jpy (pp)
# Note: F < S (the dollar at a forward discount) because dollar rates were far above yen rates.
# Inputs: snapshot_raw/ds_fx_daily.parquet, snapshot_raw/fred_treasury_curve.csv

import json

from _markets import curve_on, fx_on

DATE, TAU = "2023-12-29", 0.25
s, f = fx_on("JPY", "SPOT", DATE), fx_on("JPY", "3MFD", DATE)
r_usd = float(curve_on(DATE, ["DGS3MO"]).iloc[0]) / 100
r_jpy = ((f / s) * (1 + r_usd * TAU) - 1) / TAU
if not f < s:
    raise ValueError("expected the yen at a forward premium")
print(json.dumps({"spot": round(s, 3), "forward_3m": round(f, 3), "usd_3m_rate_pct": round(r_usd * 100, 2),
                  "implied_jpy_3m_rate_pct": round(r_jpy * 100, 3),
                  "rate_differential_pp": round((r_usd - r_jpy) * 100, 3)}))
