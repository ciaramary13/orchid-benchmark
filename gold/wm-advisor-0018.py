# Gold script for task wm-advisor-0018
# Question: Move the household to 60% stocks / 40% bonds, trading only inside the two IRAs (no sales in the
#           taxable account). How much must move from stocks to bonds, and can the IRAs do it alone?
# Definition: values on 31 Dec 2024 as wm-advisor-0009; stocks = the 3 shares + equity funds (VFIAX, AGTHX,
#             VTIAX, DODGX, IVV); bonds = VBTLX, PTTRX; cash is left aside (not in the 60/40 base);
#             shift = 40% x (stocks + bonds) - bonds; IRA equity available = the IRAs' equity funds;
#             feasible if IRA equity >= shift; otherwise the best IRA-only mix sells all IRA equity
# Inputs: tasks/inputs/wm_household_2024-12-31.csv, snapshot_raw/crsp_mf_monthly.parquet, snapshot_raw/crsp_msf_v2_sp500.csv

import json

from _common import BOND_FUNDS, EQUITY_FUNDS, household_values

v = household_values("2024-12")
is_stock = (v["type"] == "stock") | v["ticker"].isin(EQUITY_FUNDS)
is_bond = v["ticker"].isin(BOND_FUNDS)
if (is_stock & is_bond).any() or len(v[is_stock | is_bond]) != 10:
    raise ValueError("every security must be a stock or a bond")
stocks, bonds = float(v[is_stock]["value"].sum()), float(v[is_bond]["value"].sum())
base = stocks + bonds
shift = 0.4 * base - bonds
ira_equity = float(v[is_stock & v["account"].str.startswith("ira")]["value"].sum())
feasible = ira_equity >= shift
best_bond_pct = (bonds + min(ira_equity, shift)) / base * 100

gold = {
    "current_stock_pct": round(stocks / base * 100, 2),
    "shift_to_bonds_usd": round(shift, 2),
    "ira_equity_available_usd": round(ira_equity, 2),
    "feasible_in_iras": bool(feasible),
    "shortfall_usd": round(max(shift - ira_equity, 0), 2),
    "best_ira_only_bond_pct": round(best_bond_pct, 2),
}
print(json.dumps(gold))
